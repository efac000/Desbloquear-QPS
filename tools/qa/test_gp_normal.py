"""Test visible marker refresh against upstream policy; no game or workshop writes.
Optional --gp points to installed GP 3.2.0 modmain.lua (read-only, not archived).
"""
from pathlib import Path
import argparse, hashlib, re, subprocess, tempfile
ROOT=Path(__file__).resolve().parents[2]
a=argparse.ArgumentParser()
a.add_argument('--gp',type=Path)
a.add_argument('--lua',default='lua5.1')
a.add_argument('--lupa',action='store_true')
a.add_argument('--source',type=Path,default=ROOT/'modmain.lua')
args=a.parse_args()
source=args.source.read_text(encoding='utf8')
old=re.search(r'-- QPS_GP_PASSIVE_R4_BEGIN.*?-- QPS_GP_PASSIVE_R4_END',source,re.S)
if args.gp:
    raw=args.gp.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='3f568c7d7320304341e3192db17d65533c1824534250f6aeabe386bde1dc7c4b'
    gp=raw.decode('utf-8-sig')
    gp=gp[gp.index('function Placer:RefreshBuildGrid('):gp.index('function Placer:RemoveGridPoint(')]
else:
    # Independently authored contract model for CI; native source tested locally.
    gp=r"""
function Placer:RefreshGridPoint(x,z)
    local marker=self.build_grid[x] and self.build_grid[x][z]
    if not marker then return end
    local valid=self:TestPoint(marker,self.build_grid_positions[x][z])
    local c=valid and COLORS.GOOD or COLORS.BAD
    marker:Show()
    marker.AnimState:SetAddColour(c.x,c.y,c.z,1)
end
function Placer:RefreshBuildGrid(budget)
    if budget and budget<0 then return end
    local start=os.clock()
    local n=#self.refresh_queue
    for i=1,n do
        if budget and i%20==0 and os.clock()-start>budget-.001 then return end
        local xy=table.remove(self.refresh_queue)
        self:RefreshGridPoint(xy[1],xy[2])
    end
end
"""
pre=r"""
local now,wall=0,0
local Placer={}
local COLORS={GOOD={x=0,y=1,z=0},BAD={x=1,y=0,z=0}}
local os={clock=function()return now end}
"""
post=r"""
local original=Placer.RefreshBuildGrid
local point=Placer.RefreshGridPoint
Placer.OnUpdate=function()end
local player,world={},{}
local G={ThePlayer=player,TheWorld=world,os=os,GetTimeRealSeconds=function()return wall end,
    print=function()end,require=function()return Placer end,
    KnownModIndex={GetModInfo=function()return {version="3.2.0"}end},
    debug={getinfo=function()return {source="@../mods/workshop-351325790/modmain.lua"}end}}
local install
local env={GLOBAL=G,rawget=rawget,type=type,pcall=pcall,math=math,table=table,
    AddComponentPostInit=function(_,fn)install=fn end}
local function make(n,enabled)
    local c=setmetatable({builder=player,grid_size=20,refresh_queue={},build_grid={[1]={}},build_grid_positions={[1]={}}},{__index=Placer})
    function c:TestPoint(marker,p) now=now+.00012;return p%5~=0 end
    for i=1,n do
        local m={color="black",visible=true}
        function m:Show()self.visible=true end
        function m:Hide()self.visible=false end
        m.AnimState={PlayAnimation=function()end,SetAddColour=function(_,r,g,b,a)m.color=g==1 and "green" or "red" end}
        c.build_grid[1][i]=m;c.build_grid_positions[1][i]=i;c.refresh_queue[i]={1,i}
    end
    if enabled and install then install(c) end
    return c
end
local function counts(c)
    local black,red,green=0,0,0
    for _,m in pairs(c.build_grid[1])do
        if m.color=="black" then black=black+1 elseif m.color=="red" then red=red+1 else green=green+1 end
    end
    return black,red,green
end
local checks=0
local function compare(n,budget,frames,dt)
    local a,b=make(n,false),make(n,true)
    for i=1,frames do
        wall=(i-1)*dt;now=wall;a:RefreshBuildGrid(budget)
        now=wall;b:RefreshBuildGrid(budget)
        local ab,ar,ag=counts(a);local bb,br,bg=counts(b)
        if ab~=bb or ar~=br or ag~=bg or #a.refresh_queue~=#b.refresh_queue then
            print("COLOR_REGRESSION",n,tostring(budget),"frame",i,"upstream black",ab,"QPS black",bb)
            error("QPS delays or alters original color validation")
        end
        for j=1,n do
            assert(a.build_grid[1][j].color==b.build_grid[1][j].color,"coordinate color")
        end
        for j=1,#a.refresh_queue do
            assert(a.refresh_queue[j][1]==b.refresh_queue[j][1] and a.refresh_queue[j][2]==b.refresh_queue[j][2],"queue order")
        end
        checks=checks+1
    end
end
"""
tail=r"""
compare(169,false,1,1/144)
compare(625,nil,1,1/240)
for _,fps in ipairs({30,60,120,144,240,360}) do
    for _,budget in ipairs({-.002,0,.003,.01,.03,false})do
        compare(169,budget,8,1/fps)
    end
end
-- Moving preview keeps original queue order, even when stale positions remain.
local a,b=make(169,false),make(169,true)
for frame=1,120 do
    local index=(frame-1)%169+1
    for _,c in ipairs({a,b}) do
        c.build_grid_positions[1][index]=index+frame
        c.build_grid[1][index].color="black"
        c.refresh_queue[#c.refresh_queue+1]={1,index}
        c.refresh_queue[#c.refresh_queue+1]={99,index}
    end
    wall=frame/144;now=wall;a:RefreshBuildGrid(.003)
    now=wall;b:RefreshBuildGrid(.003)
    assert(#a.refresh_queue==#b.refresh_queue,"moving queue size")
    for i=1,169 do assert(a.build_grid[1][i].color==b.build_grid[1][i].color,"moving marker color")end
    checks=checks+1
end
-- Fresh placer must not inherit a different placer's global cooldown.
now=0;wall=0
local a,b=make(81,true),make(81,true)
a:RefreshBuildGrid(false);b:RefreshBuildGrid(false)
assert(counts(a)==0 and counts(b)==0,"new placer has black markers")
print("GP_NORMAL_COLOR_PASS",checks+2,"comparison frames; native policy preserved")
"""
with tempfile.TemporaryDirectory(prefix='qps-gp-normal-') as td:
    p=Path(td)/'check.lua'
    init=''
    if old:
        init='local f=assert(loadstring([========['+old.group()+']========]));setfenv(f,env);f()\n'
    # Make the original block the only injection; after removal no hook is registered.
    p.write_text(pre+gp+post+init+tail,encoding='utf8')
    if args.lupa:
        from lupa.lua51 import LuaRuntime
        LuaRuntime().execute(p.read_text(encoding='utf8'))
    else:
        subprocess.run([args.lua,str(p)],check=True)
assert 'QPS_GP_PASSIVE_R4_BEGIN' not in source
assert 'QPS_CompactGridQueue' not in source
