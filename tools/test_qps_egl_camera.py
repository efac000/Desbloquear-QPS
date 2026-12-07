"""Exercise actual QPS source guards with mocked engine calls, not rendered gameplay."""
from pathlib import Path
import argparse
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
arg=argparse.ArgumentParser()
arg.add_argument("--lua", default="lua")
arg.add_argument("--cxx", default="g++")
args=arg.parse_args()
cpp=(ROOT/"native_plugin/dinput8.cpp").read_text(encoding="utf-8")
lua=(ROOT/"modmain.lua").read_text(encoding="utf-8")
assert "FastInterpGetFrameUI" not in cpp
def cut(src, start, end):
    a=src.index(start)
    return src[a:src.index(end,a)]
ep='\n#include <atomic>\n#include <cstdint>\n#include <cassert>\n#include <cstdio>\n#define WINAPI\nstatic std::atomic<int> g_requestedEglSwapInterval{1};\nstatic std::atomic<uint32_t> g_eglIntervalGeneration{1};\nstatic std::atomic<bool> g_forceUnsyncedPresentation{true},g_traceEglSwap{false};\nstatic std::atomic<int64_t> g_peakEglSwapTicks{0};\nstatic int intervalCalls=0, swapCalls=0, desired=-999, intervalOK=1;\nstatic void* ctx=(void*)3;\nstatic int fakeInterval(void*, int v){++intervalCalls; desired=v; return intervalOK;}\nstatic int fakeSwap(void*,void*){++swapCalls; return 7;}\nstatic void* getCtx(){return ctx;}\nstatic std::atomic<decltype(&fakeInterval)> g_origEglSwapInterval{&fakeInterval};\nstatic std::atomic<decltype(&fakeSwap)> g_origEglSwapBuffers{&fakeSwap};\nstatic auto g_hsEglGetCurrentContext=&getCtx;\nstatic void* actualDisplay=(void*)1; static void* actualSurface=(void*)2;\nstatic void* getDisplay(){return actualDisplay;}\nstatic void* getSurface(int mode){assert(mode==0x3059);return actualSurface;}\nstatic auto g_qpsEglCurrentDisplay=&getDisplay;\nstatic auto g_qpsEglCurrentSurface=&getSurface;\nstatic int64_t NowQpc(){return 0;}\ntemplate<class... T> void LogMsg(T...){}\n'
es='int main(){\n void* d=(void*)1; void* s=(void*)2;\n assert(HookHsEglSwapBuffers(d,s)==7 && intervalCalls==1 && desired==0);\n assert(HookHsEglSwapBuffers(d,s)==7 && intervalCalls==1);\n ctx=(void*)4; HookHsEglSwapBuffers(d,s); assert(intervalCalls==2);\n ctx=nullptr; HookHsEglSwapBuffers(d,s); assert(intervalCalls==2);\n ctx=(void*)4; HookHsEglSwapBuffers(d,s); assert(intervalCalls==3);\n g_eglIntervalGeneration.fetch_add(1); HookHsEglSwapBuffers(d,s); assert(intervalCalls==4);\n g_forceUnsyncedPresentation=false; HookHsEglSwapBuffers(d,s); assert(intervalCalls==5 && desired==1);\n HookHsEglSwapInterval(d,2); assert(intervalCalls==6 && desired==2);\n HookHsEglSwapBuffers(d,s); assert(intervalCalls==7 && desired==2);\n intervalOK=0; g_eglIntervalGeneration.fetch_add(1); HookHsEglSwapBuffers(d,s); assert(intervalCalls==8);\n intervalOK=1; HookHsEglSwapBuffers(d,s); assert(intervalCalls==9);\n HookHsEglSwapBuffers(d,nullptr); assert(intervalCalls==9);\n assert(swapCalls==11);\n actualSurface=(void*)5; HookHsEglSwapBuffers(d,s); assert(intervalCalls==9);\n actualSurface=s; actualDisplay=(void*)6; HookHsEglSwapBuffers(d,s); assert(intervalCalls==9);\n actualDisplay=d; HookHsEglSwapBuffers(d,s); assert(intervalCalls==10);\n assert(swapCalls==14);\n puts("PASS EGL policy: 14 swaps, context/generation/restore/retry/null/current-display/current-surface");\n}\n'
pp='#include <initializer_list>\n\n#include <atomic>\n#include <cstdint>\n#include <cassert>\n#include <cstdio>\nenum class AnimChannel { Main, Overlay };\nstruct ThreadLocalAnimState {};\nstatic uintptr_t g_tlsLastParentKey=0;\nstatic std::atomic<int> g_skeletalTweenEnabled{1};\nstatic int calls=0, mode=-1;\nstatic float pos=-1;\nstatic const void* realFrame=(void*)17;\nstatic const void* sample(void*,int m,float t); \nstatic const void* fake(const void*,int m,float t){++calls;mode=m;pos=t;return realFrame;}\nstatic auto g_origAnimGetFrame=&fake;\n'
ps='    return (void*)99; // signifies entering interpolation, not an engine mock.\n}\nint main(){\n    for(auto c:{AnimChannel::Main,AnimChannel::Overlay}){\n        for(int i=100;i>=0;--i){\n            float pct=i/100.0f;\n            if(InterpGetFrameCore((void*)1,2,pct,123,c)!=realFrame || mode!=2 || pos!=pct) return 21;\n        }\n    }\n    assert(calls==202);\n    assert(g_tlsLastParentKey==123);\n    assert(InterpGetFrameCore((void*)1,0,.2f,123,AnimChannel::Main)==(void*)99);\n    assert(InterpGetFrameCore((void*)1,1,.2f,123,AnimChannel::Main)==(void*)99);\n    g_skeletalTweenEnabled=0;\n    assert(InterpGetFrameCore((void*)1,1,.2f,123,AnimChannel::Main)==realFrame);\n    puts("PASS: 202 discrete percentage samples plus normal animation and disabled controls");\n}\n'
cp='local GLOBAL=_G\nlocal SMOOTH_CAMERA=true\nlocal wrapped\nfunction AddClassPostConstruct(path, fn) wrapped=fn end\n'
cs='local function newcam(f)\n local c={pangain=10,headinggain=10,distancegain=10,continuousdistancegain=10,Update=f}\n wrapped(c)\n return c\nend\nlocal c=newcam(function(self) assert(self.pangain~=10); return "ok" end)\nassert(c:Update(1/240)=="ok")\nassert(c.pangain==10 and c.headinggain==10 and c.distancegain==10 and c.continuousdistancegain==10)\nlocal d=newcam(function(self) assert(self.pangain~=10); error("test error") end)\nlocal ok,err=pcall(d.Update,d,1/240)\nassert(not ok and string.find(err,"test error",1,true))\nassert(d.pangain==10 and d.headinggain==10 and d.distancegain==10 and d.continuousdistancegain==10)\nlocal z=newcam(function(self) assert(self.pangain==10); return "vanilla" end)\nassert(z:Update(0/0)=="vanilla" and z:Update("invalid")=="vanilla")\nprint("PASS camera: restore on normal and exception")\n'

with tempfile.TemporaryDirectory() as td:
    d=Path(td)
    for name,source in (
        ("egl",ep+cut(cpp,"static int WINAPI HookHsEglSwapInterval(","static void InstallGlIatHooks()")+es),
        ("percent",pp+cut(cpp,"static const void* InterpGetFrameCore(","    const auto* anim = static_cast<const Animation*>(animPtr);")+ps),
    ):
        file=d/(name+".cpp")
        file.write_text(source,encoding="utf-8")
        exe=d/(name+".exe")
        subprocess.run([args.cxx,"-std=c++20",str(file),"-o",str(exe)],check=True)
        subprocess.run([str(exe)],check=True)
    cam=d/"camera.lua"
    cam.write_text(cp+cut(lua,"if SMOOTH_CAMERA then","-- 6. High-Refresh-Rate")+cs,encoding="utf-8")
    subprocess.run([args.lua,str(cam)],check=True)
