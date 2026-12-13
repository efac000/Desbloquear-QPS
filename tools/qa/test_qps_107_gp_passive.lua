-- Controlled regression for the actual R3 block and locally extracted GP 3.2.0
-- refresh function. No third-party code in this repository.
local path=assert(arg[1]);local gp_path=assert(arg[2])
local file=assert(io.open(path,"rb"));local source=file:read("*a");file:close()
local block=assert(source:match("(%-%- QPS_GP_PASSIVE_R3_BEGIN.-%-%- QPS_GP_PASSIVE_R3_END)"))
local now,cost,checks=0,.00012,0
local wall=nil
local inspections=0
local function ck(v,msg) assert(v,msg);checks=checks+1 end
local class={}
local baseenv={Placer=class,os={clock=function()return now end},table=table,unpack=unpack}
local fn=assert(loadfile(gp_path));setfenv(fn,baseenv);fn()
local original=assert(class.RefreshBuildGrid)
class.OnUpdate=function()end
local processed={}
class.RefreshGridPoint=function(self,x,z)
 processed[#processed+1]={x,z};now=now+cost
end
local player,world={},{}
local gp_version="3.2.0"
local known={ [original]=true,[class.OnUpdate]=true,[class.RefreshGridPoint]=true }
local G={rawget=rawget,debug={getinfo=function(f) inspections=inspections+1; return {source=known[f] and "@../mods/workshop-351325790/modmain.lua" or "@other.lua"} end},
 os={clock=function()return now end},GetTimeRealSeconds=function()return wall or now end,require=function()return class end,
 KnownModIndex={GetModInfo=function()return {version=gp_version}end},ThePlayer=player,TheWorld=world,print=function()end}
local install
local env={GLOBAL=G,rawget=rawget,type=type,pcall=pcall,math=math,table=table,AddComponentPostInit=function(n,f)ck(n=="placer");install=f end}
local init=assert(loadstring(block));setfenv(init,env);init()
local function make(n,enable)
 local c=setmetatable({builder=player,refresh_queue={},build_grid={},build_grid_positions={}}, {__index=class})
 for i=1,n do c.refresh_queue[i]={i,i+1} end
 if enable then install(c) end
 return c
end
local function simulate(fps,enable)
 now=0;G.TheWorld={};processed={}
 local c=make(20000,enable)
 for i=0,fps-1 do
  now=math.max(now,i/fps)
  c:RefreshBuildGrid(.1/30)
 end
 return #processed, #c.refresh_queue
end
local old60=simulate(60,false)
local old240=simulate(240,false)
local new60,left60=simulate(60,true)
local new240,left240=simulate(240,true)
ck(old240>old60*3,"RED: upstream wall refresh work scales with frame rate")
ck(new240<=60*32 and new240<old240/3,"bounded work at 240")
ck(new240<=new60*1.1,"independent of frame rate")
ck(new60+left60==20000 and new240+left240==20000,"queue conservation")
print("GP_MODEL_COUNTS",old60,old240,new60,new240)
for _,fps in ipairs({30,60,120,144,240,360,1000}) do
 local count,left=simulate(fps,true)
 ck(count<=60*32 and count+left==20000,"rate and conservation "..fps)
end
now=0;G.TheWorld={};processed={}
local c=make(100,true);local d=make(100,true)
c:RefreshBuildGrid(nil);local count=#processed
ck(count>0 and count<=32,"unlimited budget bounded")
d:RefreshBuildGrid(nil);ck(#processed==count,"shared rate across recreated previews")
now=.04;d:RefreshBuildGrid(-1);ck(#processed==count,"negative budget preserved")
d:RefreshBuildGrid(nil);ck(#processed>count,"next slice")
now=.08;local before=#processed;c:RefreshBuildGrid(.00001);ck(#processed==before+1,"tiny budget makes progress")
now=.12;cost=.2;before=#processed;c:RefreshBuildGrid(nil);ck(#processed==before+1,"one costly callback cannot amplify burst");cost=.00012
now=0;G.TheWorld={};processed={};c=make(10,true);c:RefreshBuildGrid(nil)
for i,v in ipairs(processed)do ck(v[1]==11-i and v[2]==12-i,"LIFO coordinate identity")end
ck(#processed+#c.refresh_queue==10,"exact queue conservation")
now=.1;c=make(100,true);c.snap_to_tile=true;before=#processed;c:RefreshBuildGrid(nil);ck(#processed==before+100,"tile path unchanged")
c=make(100,true);c.builder={};before=#processed;c:RefreshBuildGrid(nil);ck(#processed==before+100,"foreign builder unchanged")
gp_version="other";c=make(10,true);ck(c.RefreshBuildGrid==original,"unknown version fallback")
gp_version="3.2.0";local prior=class.RefreshGridPoint;class.RefreshGridPoint=function()end;c=make(10,true);ck(c.RefreshBuildGrid==original,"unknown callback fallback");class.RefreshGridPoint=prior
-- Separate wall and cost clocks: expensive callbacks do not accelerate cadence.
now=0;wall=0;G.TheWorld={};processed={};c=make(100,true)
local initial_inspections=inspections
c:RefreshBuildGrid(nil);before=#processed
now=1;c:RefreshBuildGrid(nil);ck(#processed==before,"work clock does not advance pacing")
wall=1/60;c:RefreshBuildGrid(nil);ck(#processed>before,"wall clock releases slice")
ck(inspections==initial_inspections,"no per-frame debug source inspection")
-- Unknown world, new update chain and absent class method fail closed.
wall=nil;now=.1;G.TheWorld={};c=make(100,true)
local update=class.OnUpdate;class.OnUpdate=function()end
before=#processed;c:RefreshBuildGrid(nil);ck(#processed==before+100,"changed update chain delegates")
class.OnUpdate=update;c=make(100,true);class.RefreshBuildGrid=nil
before=#processed;c:RefreshBuildGrid(nil);ck(#processed==before+100,"missing class method delegates safely")
class.RefreshBuildGrid=original
now=10;G.TheWorld={};processed={};c=make(100,true)
c:RefreshBuildGrid(nil);before=#processed;now=1;c:RefreshBuildGrid(nil)
ck(#processed>before,"clock restart releases stale deadline")
now=0;G.TheWorld={};processed={};c=make(100,true)
c:RefreshBuildGrid(nil);before=#processed;G.TheWorld={};c:RefreshBuildGrid(nil)
ck(#processed>before,"world transition releases stale deadline")
print("QPS_GP_R3_PASS",checks)
