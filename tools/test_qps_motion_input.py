"""RED/GREEN against actual render-position and Lua input source, not engine QA."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser()
ap.add_argument("--lua",default="lua")
ap.add_argument("--cxx",default="g++")
ap.add_argument("--baseline",action="store_true")
a=ap.parse_args()
def source(path):
    if a.baseline:
        return subprocess.check_output(["git","show","e3722e815ae809dfbe5c4c9b37a0ce22032abd7f:"+path],cwd=ROOT).decode()
    return (ROOT/path).read_text(encoding="utf-8")
def cut(s,start,end):
    i=s.index(start)
    return s[i:s.index(end,i)]
c=source("native_plugin/dinput8.cpp")
l=source("modmain.lua")
prefix="""
#include <vector>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cassert>
#include <cstring>
"""
pre=prefix+cut(c,"struct EntityPosTrack {","enum class AnimChannel")+"""
struct ThreadLocalAnimState {
    std::vector<EntityPosTrack> posTracks=std::vector<EntityPosTrack>(kTrackSlots);
    int batchPosInterp=0,batchPosBypass=0;
};
static std::atomic<int> g_worldPosInterpEnabled{1},g_skeletalTweenEnabled{1},g_clientSimTickRate{30};
static std::atomic<uint32_t> g_clientSimTickGen{1};
static constexpr double g_qpcInvFreq=1e-6;
static constexpr int64_t g_qpcFreq=1000000;
"""
post="""
int main(){
  alignas(16) uint8_t cmd[128]{};
  ThreadLocalAnimState tls;
  auto step=[&](float x,int64_t t){
      *reinterpret_cast<float*>(cmd+0x24)=x;
      InterpolateAnimCmdWorldPos(cmd,0x1234,tls,t);
      return *reinterpret_cast<float*>(cmd+0x24);
  };
  assert(step(0,1000000)==0);
  const float v=step(.2f,1033333);
  assert(v>=0 && v<=.2f);
  g_clientSimTickRate=60; g_clientSimTickGen=2;
  if(step(.3f,1040000)!=.3f) return 21;
  step(.4f,1056667);
  if(step(.5f,1040000)!=.5f) return 22;
  assert(step(100,1070000)==100);
  g_worldPosInterpEnabled=0; assert(step(100.25f,1080000)==100.25f);
  g_worldPosInterpEnabled=1;
  *reinterpret_cast<uint32_t*>(cmd+0x60)=8; assert(step(101,1100000)==101);
  puts("PASS position reset, rewind, teleport, disabled and HUD controls");
}
"""
lua_start="""
local GLOBAL={}
local calls=0
local base=function(inp) calls=calls+1 end
local TheInput={OnUpdate=base,mouse_enabled=true,entitiesundermouse={}}
local TheSim={GetPosition=function() return 10,20 end}
local now=1
local screen={name="HUD"}
local cam={currentpos={Get=function() return 1,2,3 end},heading=0,distance=10}
GLOBAL.TheFrontEnd={GetActiveScreen=function() return screen end}
GLOBAL.TheWorld={}
GLOBAL.TheCamera=cam
GLOBAL.GetTick=function() return 123 end
GLOBAL.GetTimeRealSeconds=function() return now end
local src="@scripts/input.lua"
local _dbg_getinfo_df=function() return {source=src} end
local function install()
"""
start="    -- Never bypass third-party input callbacks." if not a.baseline else "    if TheInput and TheInput.OnUpdate then"
part=cut(l,start,"\nend\n\n--------------------------------------------------------------------------------\n-- 8.")
lua_end="""
end
install()
TheInput:OnUpdate(); TheInput:OnUpdate(); assert(calls==1)
GLOBAL.TheWorld={}; TheInput:OnUpdate(); assert(calls==2,"world replacement")
screen={name="HUD"}; TheInput:OnUpdate(); assert(calls==3,"screen replacement")
now=0.9; TheInput:OnUpdate(); assert(calls==4,"clock rewind")
TheInput.mouse_enabled=false; TheInput:OnUpdate(); assert(calls==5)
TheInput.mouse_enabled=true; TheInput:OnUpdate(); assert(calls==6,"mouse reenabled")
src="@mods/other/modmain.lua"; TheInput.OnUpdate=base; install()
assert(TheInput.OnUpdate==base,"third-party hook replaced")
src="@mods/other/scripts/input.lua"; install()
assert(TheInput.OnUpdate==base,"foreign file with vanilla filename replaced")
print("PASS input cache identity, clock, reenable, foreign hook")
"""
with tempfile.TemporaryDirectory() as td:
    d=Path(td); f=d/"motion.cpp"; f.write_text(pre+cut(c,"static void InterpolateAnimCmdWorldPos(","static const void* InterpGetFrameCore(")+post,encoding="utf-8")
    exe=d/"motion.exe"; subprocess.run([a.cxx,"-std=c++20",str(f),"-o",str(exe)],check=True)
    m=subprocess.run([str(exe)])
    lu=d/"input.lua"; lu.write_text(lua_start+part+lua_end,encoding="utf-8")
    i=subprocess.run([a.lua,str(lu)])
    if a.baseline:
        assert m.returncode==21 and i.returncode!=0,(m.returncode,i.returncode)
        print("RED: baseline reproduces stale position generation and input cache")
    else:
        assert m.returncode==0 and i.returncode==0,(m.returncode,i.returncode)
