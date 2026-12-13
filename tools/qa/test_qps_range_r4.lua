local checks=0
local function ck(v,msg) checks=checks+1;assert(v,msg) end
local now,cpu,tick=0,0,1
local cfgver="1.1"
local scans=0
local px,pz=0,0
local members={}
local G={debug=debug,os={clock=function() cpu=cpu+.00001;return cpu end},
    GetTimeRealSeconds=function()return now end,GetTick=function()return tick end,
    TheWorld={},ThePlayer={},setmetatable=setmetatable,print=print,
    TUNING={SHADE_CANOPY_RANGE=28,SHADE_CANOPY_RANGE_SMALL=22}}
G.Input={GetWorldPosition=function()return {x=px,y=0,z=pz}end}
G.TheSim={FindEntities=function(_,x,y,z,r)
    scans=scans+1;local out={}
    for _,e in ipairs(members)do if math.abs(e.x-x)<=r then out[#out+1]=e end end
    return out
end}
G.KnownModIndex={GetModInfo=function(_,id)
    return {version=id=="workshop-351325790" and "3.2.0" or cfgver}
end}
local function restricted(path,env)
    local f=assert(loadfile(path));setfenv(f,env);return f()
end
local env={GLOBAL=G,rawget=rawget,type=type,pcall=pcall,pairs=pairs,ipairs=ipairs,math=math,table=table,unpack=unpack,os=G.os}
local gp=restricted(arg[2],env)
local ocean=restricted(arg[3],env)
local looper={}
function looper:AddOnUpdateFn(fn) self.fns[#self.fns+1]=fn end
function looper:RemoveOnUpdateFn(fn)self.removed=fn end
G.require=function(name)if name=="components/placer" then return gp elseif name=="components/updatelooper" then return looper end error(name)end
local init={}
env.AddComponentPostInit=function(name,fn)init[name]=fn end
restricted(arg[1],env)
ck(init.placer==nil and type(init.updatelooper)=="function","GP refresh untouched; Ocean hook retained")
-- Actual Ocean Tree callbacks from installation, not a rewritten model.
local function obj(x)
    return {x=x,IsValid=function()return true end}
end
local function newlooper()
    local l=setmetatable({fns={}}, {__index=looper});init.updatelooper(l);return l
end
local function helper(o,l)
    return {parent=o,Ocean_Tree_Range_Indicator_Refresh_Rate=0,
        placerinst={IsValid=function()return true end,GetCurrentPlatform=function()return nil end},
        components={updatelooper=l},AnimState={SetAddColour=function(self,r,g,b,a)self.color={r,g,b,a}end}}
end
local a,b=obj(5),obj(26)
members={a,b}
local l0=newlooper();l0:AddOnUpdateFn(ocean[1])
for i=1,10 do ocean[1](helper(a,l0))end
ck(scans==10,"wrong version unchanged")
cfgver="1.0"
local l1=newlooper()
for _,fn in ipairs(ocean)do l1:AddOnUpdateFn(fn)end
ck(l1.fns[1]==ocean[1] and l1.fns[2]==ocean[2] and l1.fns[3]==ocean[3],"callback identity")
scans=0
for i=1,100 do
    local ha,hb,hc=helper(a,l1),helper(b,l1),helper(b,l1)
    ocean[1](ha);ocean[2](hb);ocean[3](hc)
    ck(a.highlited==true and b.highlited==nil,"membership and colors")
    ck(ha.AnimState.color[1]==7 and hb.AnimState.color[1]==1 and hc.AnimState.color[1]==4)
end
ck(scans==2,"one scan per radius for 300 actual callbacks")
tick=tick+1;ocean[1](helper(a,l1));ck(scans==3,"new tick")
px=50;ocean[1](helper(a,l1));ck(scans==4 and a.highlited==nil,"new cursor")
px=0;G.TheWorld={};ocean[1](helper(a,l1));ck(scans==5 and a.highlited==true,"new world")
local invalid=helper(a,l1);invalid.placerinst.IsValid=function()return false end
ocean[1](invalid);ck(l1.removed==ocean[1],"self removal preserves original identity")
local foreign=function()end;l1:AddOnUpdateFn(foreign);ck(l1.fns[#l1.fns]==foreign,"foreign callback unchanged")
print("QPS_RANGE_R4_CONTROLLED_PASS",checks,"ASSERTIONS; actual Ocean callbacks")
a.Transform={GetWorldPosition=function()return a.x,0,0 end}
tick=tick+1;ocean[1](helper(a,l1));ck(a.highlited,"present")
a.x=100;ocean[1](helper(a,l1));ck(a.highlited==nil,"left during tick")
a.x=5;ocean[1](helper(a,l1));ck(a.highlited,"returned during tick")
local fresh=obj(4);fresh.Transform={GetWorldPosition=function()return 4,0,0 end}
members[3]=fresh;ocean[1](helper(fresh,l1));ck(fresh.highlited,"spawn during tick")
print("QPS_R5_PASS",checks)

local prev=l1.AddOnUpdateFn
init.updatelooper(l1)
ck(l1.AddOnUpdateFn==prev,"no double wrap")
local oldSim=G.TheSim
G.TheSim={FindEntities=oldSim.FindEntities}
local count=scans
ocean[1](helper(a,l1));ck(scans==count+1,"sim identity")
local weak=setmetatable({},{__mode="v"})
for i=1,200 do
    local tree=obj(6)
    members={tree}
    tick=tick+1
    ocean[1](helper(tree,l1))
    weak[i]=tree
end
members={}
collectgarbage("collect")
collectgarbage("collect")
ck(next(weak)==nil,"cache must release removed entities")
print("QPS_R5_LIFECYCLE_PASS",checks)
