"""Check the actual IAT patch helper with Windows API test doubles."""
from pathlib import Path
import tempfile, subprocess, argparse
p=Path(__file__).resolve().parents[1]
a=argparse.ArgumentParser()
a.add_argument("--cxx",default="g++")
opt=a.parse_args()
s=(p/"native_plugin/dinput8.cpp").read_text(encoding="utf-8")
start=s.index("template<class Fn>\nstatic bool PatchExeIatEntry")
end=s.index("\n// Optional EGL",start)
pre="""
#include <atomic>
#include <cstdint>
#include <cstddef>
#include <cassert>
#include <cstdio>
using DWORD=unsigned long;
using PVOID=void*;
constexpr DWORD PAGE_READWRITE=4;
static void original(){}
static void replacement(){}
static void foreign(){}
using Fn=void(*)();
std::atomic<Fn> saved{nullptr};
void* slot=reinterpret_cast<void*>(&original);
bool slotExists=true, allowProtect=true, changeConcurrently=false;
int protectCalls=0, exchangeCalls=0;
void** FindExeIatSlot(const char*,uint16_t,const char*){return slotExists?&slot:nullptr;}
bool VirtualProtect(void*,size_t,DWORD,DWORD* old){
  ++protectCalls; *old=32; return allowProtect;
}
void* InterlockedCompareExchangePointer(void* volatile* target,void* repl,void* expected){
  ++exchangeCalls;
  assert(saved.load(std::memory_order_acquire)==reinterpret_cast<Fn>(expected));
  if(changeConcurrently)*target=reinterpret_cast<void*>(&foreign);
  void* observed=*target;
  if(observed==expected)*target=repl;
  return observed;
}
"""
post="""
int main(){
 auto install=[](){return PatchExeIatEntry("fake",1,"fake",&replacement,saved);};
 assert(install()); assert(saved.load()==&original);
 assert(slot==reinterpret_cast<void*>(&replacement));
 assert(protectCalls==2 && exchangeCalls==1);
 assert(!install()); assert(saved.load()==&original && exchangeCalls==1);
 slot=reinterpret_cast<void*>(&original); saved=nullptr; allowProtect=false;
 assert(!install()); assert(saved.load()==nullptr && exchangeCalls==1);
 allowProtect=true; slotExists=false; assert(!install()); assert(exchangeCalls==1);
 slotExists=true; changeConcurrently=true; assert(!install());
 assert(slot==reinterpret_cast<void*>(&foreign)); assert(saved.load()==&original);
 assert(protectCalls==5 && exchangeCalls==2);
 puts("PASS IAT: original published before hook; duplicate, protection failure, absent slot, concurrent owner");
}
"""
with tempfile.TemporaryDirectory() as t:
    d=Path(t); f=d/"iat.cpp"; f.write_text(pre+s[start:end]+post,encoding="utf-8")
    exe=d/"iat.exe"; subprocess.run([opt.cxx,"-std=c++20",str(f),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
assert "g_hd2dIatHooked.load(std::memory_order_acquire) &&" in s
print("PASS partial shader hooks fail closed")
