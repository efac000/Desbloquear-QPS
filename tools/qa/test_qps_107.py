"""Offline RED/GREEN tests extracted from exact candidate source, no DST installation writes."""
import argparse
import pathlib
import re
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
p = argparse.ArgumentParser()
p.add_argument("--baseline", action="store_true", help="verify old defect rather than test candidate")
args = p.parse_args()
cpp = (ROOT / "native_plugin/dinput8.cpp").read_text(encoding="utf-8-sig")
lua = (ROOT / "modmain.lua").read_text(encoding="utf-8-sig")

if args.baseline:
    assert re.search(r"constexpr uint32_t kMaxAnimElements = 512;", cpp)
    assert re.search(r"uint64_t usedF1\[4\]", cpp)
    assert "HyperSmooth_SetPlacementGuard" not in cpp
    print("RED: 1.0.6 bitset covers 256/512 indices; no independent placement guard")
    raise SystemExit(0)

def func(source, prefix):
    start = source.index(prefix)
    opening = source.index("{", start)
    depth = 1
    i = opening + 1
    while depth:
        if source[i] == "{":
            depth += 1
        elif source[i] == "}":
            depth -= 1
        i += 1
    return source[start:i]

def run(cmd):
    subprocess.run(cmd, check=True)

with tempfile.TemporaryDirectory(prefix="qps107-unit-") as d:
    d = pathlib.Path(d)
    native = r'''
#include <algorithm>
#include <atomic>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>
using LONG = long;
std::atomic<LONG> g_skeletalTweenEnabled{1};
std::atomic<uint64_t> g_placementGuardUntilMs{0};
std::atomic<LONG> g_pressureGuardEnabled{1},g_pressureGuardActive{0};
uint64_t nowMs=1000;
uint64_t GetTickCount64(){return nowMs;}
double g_qpcToUs=0.1;
struct Track { int valid=1; };
struct ThreadLocalAnimState { std::vector<Track> tracks{3},posTracks{3}; int64_t frameHookAccumQpc=0; };
thread_local bool g_tlsAnimResumePending=false;
int result=0;
int input=0;
int tobool(void*,int){return input;}
void pushbool(void*,int v){result=v;}
auto g_luaToBoolean=&tobool;
auto g_luaPushBoolean=&pushbool;
''' + func(cpp, "struct AnimPressureState") + ";\n" + "\n".join(func(cpp, x) for x in [
        "static bool SkipOptionalAnimWork()", "static void ResetAnimAfterBypass(",
        "static bool AnimWorkBudgetExhausted(", "int LuaHyperSmoothSetPlacementGuard(",
        "int LuaHyperSmoothGetPlacementGuard("]) + "\n" + re.search(
        r"constexpr uint32_t kMaxAnimElements = \d+;", cpp).group() + "\n" + r'''
int main(){
    ThreadLocalAnimState t;
    AnimPressureState ps;
    assert(!ps.Update(55000,0,true)); assert(ps.Update(55000,0,true));
    for(int i=0;i<11;++i) assert(ps.Update(12000,0,true));
    assert(!ps.Update(12000,0,true));
    for(int i=0;i<20;++i) assert(!ps.Update(34000,30,true));
    assert(!ps.Update(150000,0,true)); assert(ps.Update(150000,0,true));
    assert(!ps.Update(150000,0,false));
    assert(!SkipOptionalAnimWork());
    g_pressureGuardActive=1; assert(SkipOptionalAnimWork());
    g_pressureGuardEnabled=0; assert(!SkipOptionalAnimWork());
    g_pressureGuardActive=0; g_pressureGuardEnabled=1;
    input=1; assert(LuaHyperSmoothSetPlacementGuard(nullptr)==1 && result==1);
    assert(SkipOptionalAnimWork());
    assert(g_skeletalTweenEnabled.load()==1);
    nowMs=1499; assert(SkipOptionalAnimWork());
    nowMs=1500; assert(!SkipOptionalAnimWork());
    LuaHyperSmoothGetPlacementGuard(nullptr); assert(result==0);
    ResetAnimAfterBypass(t);
    for(auto tr:t.tracks) assert(!tr.valid);
    for(auto tr:t.posTracks) assert(!tr.valid);
    t.tracks[0].valid=1; ResetAnimAfterBypass(t); assert(t.tracks[0].valid);
    input=1; LuaHyperSmoothSetPlacementGuard(nullptr);
    input=0; LuaHyperSmoothSetPlacementGuard(nullptr); assert(!SkipOptionalAnimWork());
    g_skeletalTweenEnabled=0; input=1; LuaHyperSmoothSetPlacementGuard(nullptr);
    assert(SkipOptionalAnimWork()); input=0; LuaHyperSmoothSetPlacementGuard(nullptr);
    assert(SkipOptionalAnimWork() && g_skeletalTweenEnabled.load()==0);
    t.frameHookAccumQpc=14999; assert(!AnimWorkBudgetExhausted(t));
    t.frameHookAccumQpc=15000; assert(AnimWorkBudgetExhausted(t));
''' + "\n" + re.search(r"uint64_t usedF1\[[^\n]+\n[^\n]*static_assert[^\n]+", cpp).group() + "\n" + r'''
    for(uint32_t j=0;j<kMaxAnimElements;++j) {
        usedF1[j>>6]|=(1ULL<<(j&63));
        assert((usedF1[j>>6]>>(j&63))&1ULL);
    }
    for(auto word:usedF1) assert(word==~0ULL);
    std::puts("PASS NATIVE_LEASE_EXPIRY_MANUAL_OFF_RESET_BUDGET_BITSET_512");
}
'''
    f=d/"native.cpp"
    f.write_text(native, encoding="utf-8")
    exe=d/("native.exe" if __import__("os").name=="nt" else "native")
    run(["g++","-std=c++20","-Wall","-Wextra","-O2",str(f),"-o",str(exe)])
    run([str(exe)])
    begin=lua.index("    local set_guard = rawget(GLOBAL, \"HyperSmooth_SetPlacementGuard\")")
    end=lua.index("        if dt and dt > 0 and dt < 1.0 then",begin)
    actual=lua[begin:end] + "\n    end\n"
    harness=r'''
local GLOBAL = {}
local calls, prior = {}, 0
local self={}
local function old_OnUpdate() prior=prior+1 end
local function make()
''' + actual + r'''
end
local function eq(a,b) assert(a==b,tostring(a).." != "..tostring(b)) end
local good={IsValid=function() return true end}
local bad={IsValid=function() return false end}
GLOBAL.HyperSmooth_SetPlacementGuard=function(v) calls[#calls+1]=v; return true end
GLOBAL.ThePlayer={components={playercontroller={}}}
local pc=GLOBAL.ThePlayer.components.playercontroller
make()
self:OnUpdate(0.01); eq(#calls,0)
pc.placer=good; self:OnUpdate(0.01); eq(calls[1],true)
for i=1,5 do self:OnUpdate(0.01) end
eq(#calls,1)
self:OnUpdate(0.06); eq(calls[2],true)
pc.placer=nil; pc.deployplacer=good; self:OnUpdate(0.01); eq(#calls,2)
pc.deployplacer=bad; self:OnUpdate(0.01); eq(calls[3],false)
pc.terraformer=good; self:OnUpdate(0.01); eq(calls[4],true)
GLOBAL.ThePlayer=nil; self:OnUpdate(0.01); eq(calls[5],false)
eq(prior,12)
GLOBAL.ThePlayer={components={playercontroller={placer={},deployplacer={IsValid=function() error("retired") end}}}}
self:OnUpdate(0.01); eq(prior,13); eq(#calls,5)
GLOBAL.HyperSmooth_SetPlacementGuard=nil
make(); self:OnUpdate(0.01); eq(#calls,5)
print("PASS LUA_ENTER_REFRESH_SWITCH_EXIT_INVALID_WORLD_OLD_DLL_CALLBACK")
'''
    f=d/"guard.lua"; f.write_text(harness,encoding="utf-8")
    run(["lua",str(f)])

assert "frameHookAccumQpc = 0;" in cpp
assert "if (spanUs > 10000.0)" not in cpp
assert "n1 > kMaxAnimElements) return &f0;" in cpp
assert "for (int16_t k = head0LS[h]; k >= 0; k = next0LS[k])" in cpp
assert "HyperSmooth_SetPlacementGuard" in lua
print("PASS STATIC_BUDGET_AND_BUCKET_GUARDS")
