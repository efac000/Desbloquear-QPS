"""Test exact production freeze/apply code with deterministic Win32 API doubles.
No game process, memory patch, or native DLL loading. Run on Windows with g++.
"""
from pathlib import Path
import subprocess
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[2]
PRELUDE = r"""
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <tlhelp32.h>
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstdarg>
#include <cstring>
#include <string>
#include <vector>
static DWORD errorCode=0;
static int mode=0, cursor=0, active=0, opened=0, writes=0, bad=0, freed=0, attempts=0;
static bool retryWrite=false;
static constexpr DWORD selfPid=100, selfTid=10;
static int siblings=2;
static int state[1100]{};
static HANDLE handle(int i) {return reinterpret_cast<HANDLE>(static_cast<uintptr_t>(i+1));}
static int idx(HANDLE h) {return static_cast<int>(reinterpret_cast<uintptr_t>(h))-1;}
static DWORD FakePid(){return selfPid;}
static DWORD FakeTid(){return selfTid;}
static DWORD FakeLastError(){return errorCode;}
static HANDLE FakeSnapshot(DWORD,DWORD){++attempts;cursor=0;return mode==1?INVALID_HANDLE_VALUE:handle(1099);}
static BOOL Emit(THREADENTRY32* te){
    if(cursor>siblings){errorCode=mode==3?ERROR_ACCESS_DENIED:ERROR_NO_MORE_FILES;return FALSE;}
    te->dwSize=sizeof(*te);te->th32OwnerProcessID=(cursor==0&&mode==4)?999:selfPid;
    te->th32ThreadID=(cursor==0?(mode==4?9999:selfTid):static_cast<DWORD>(100+cursor));
    ++cursor;return TRUE;
}
static BOOL FakeFirst(HANDLE,THREADENTRY32* te){if(mode==2){errorCode=ERROR_ACCESS_DENIED;return FALSE;}return Emit(te);}
static BOOL FakeNext(HANDLE,THREADENTRY32* te){return Emit(te);}
static HANDLE FakeOpen(DWORD,BOOL,DWORD tid){
    if(active)++bad;
    if(mode==5 && tid==102)return nullptr;
    int n=static_cast<int>(tid)-100;if(n<0||n>=1099)return nullptr;
    ++opened;return handle(n);
}
static DWORD FakeOwner(HANDLE h){return mode==6&&idx(h)==2?999:selfPid;}
static DWORD FakeSuspend(HANDLE h){int n=idx(h);if(mode==7&&n==2)return DWORD(-1);++state[n];++active;return 0;}
static BOOL FakeContext(HANDLE h,CONTEXT* c){int n=idx(h);if(mode==8&&n==2)return FALSE;c->Rip=(mode==9&&n==2)?0:(mode==10?0x1000:0x9000);return TRUE;}
static DWORD FakeResume(HANDLE h){int n=idx(h);if(state[n]!=1){++bad;return DWORD(-1);}--state[n];--active;return 1;}
static BOOL FakeClose(HANDLE h){if(idx(h)!=1099){if(state[idx(h)]!=0)++bad;--opened;}return TRUE;}
static BOOL FakeFree(void*,SIZE_T,DWORD){if(active)++bad;++freed;return TRUE;}
static void FakeSleep(DWORD){if(active)++bad;}
static void LogMsg(const char*,...){if(active)++bad;}
static bool WriteCodeBytes(uint8_t*,const uint8_t*,size_t){if(active!=siblings)++bad;++writes;return !retryWrite||writes>1;}
#define GetCurrentProcessId FakePid
#define GetCurrentThreadId FakeTid
#define GetLastError FakeLastError
#define CreateToolhelp32Snapshot FakeSnapshot
#define Thread32First FakeFirst
#define Thread32Next FakeNext
#define OpenThread FakeOpen
#define GetProcessIdOfThread FakeOwner
#define SuspendThread FakeSuspend
#define GetThreadContext FakeContext
#define ResumeThread FakeResume
#define CloseHandle FakeClose
#define VirtualFree FakeFree
#define Sleep FakeSleep
"""
POSTLUDE = r"""
static void check(bool b,const char* msg){if(!b){std::fprintf(stderr,"FAIL mode=%d %s writes=%d active=%d opened=%d bad=%d attempts=%d freed=%d\n",mode,msg,writes,active,opened,bad,attempts,freed);std::exit(1);}}
static void run(int m,bool expectApply,int n=2,bool transient=false){
    mode=m;siblings=n;cursor=active=opened=writes=bad=freed=attempts=0;retryWrite=transient;std::memset(state,0,sizeof(state));
    std::vector<PendingCodePatch> patches(1);patches[0].addr=reinterpret_cast<uint8_t*>(0x1000);patches[0].len=5;patches[0].ownedExecPage=reinterpret_cast<void*>(0x2000);
    ApplyPendingPatchesSafely(patches);
    check(patches[0].applied==expectApply,"applied");
    check(writes==(expectApply?(transient?2:1):0),"write count");
    check(active==0&&opened==0&&bad==0,"balanced handles and no open/log/free during suspension");
    check(freed==(expectApply?0:1),"unapplied page freed only after resume");
    check(attempts==(expectApply?(transient?2:1):5),"retry bound");
    std::printf("PASS mode=%d siblings=%d writes=%d attempts=%d\n",m,n,writes,attempts);
}
int main(){for(int m=1;m<=10;++m)run(m,false);run(0,false,1025);run(0,true);run(0,true,0);run(0,true,2,true);std::puts("THREAD_FREEZE_API_DOUBLES_PASS cases=14");}
"""


REAL_PRELUDE = r"""
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <tlhelp32.h>
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
static std::atomic<bool> stop{false};
static std::atomic<uint64_t> heartbeat[2]{};
static DWORD WINAPI worker(void* arg){auto i=reinterpret_cast<uintptr_t>(arg);while(!stop.load()){heartbeat[i].fetch_add(1);Sleep(1);}return 0;}
static void check(bool ok,const char* label){if(!ok){std::fprintf(stderr,"FAIL real %s\n",label);std::exit(1);}}
static void progress(uint64_t a,uint64_t b){for(int i=0;i<200;++i){if(heartbeat[0].load()>a&&heartbeat[1].load()>b)return;Sleep(5);}check(false,"workers failed to resume");}
"""
REAL_POSTLUDE = r"""
int main(){
    HANDLE workers[2]={CreateThread(nullptr,0,worker,nullptr,0,nullptr),CreateThread(nullptr,0,worker,reinterpret_cast<void*>(1),0,nullptr)};
    check(workers[0]&&workers[1],"create workers");progress(0,0);
    DWORD before=0,after=0;check(GetProcessHandleCount(GetCurrentProcess(),&before),"count before");
    for(int i=0;i<20;++i){uint64_t a,b;bool ready=false,stable=false;
        {ThreadFreezeGuard freeze;ready=freeze.Ready();a=heartbeat[0].load();b=heartbeat[1].load();Sleep(15);stable=heartbeat[0].load()==a&&heartbeat[1].load()==b;}
        check(ready&&stable,"real guard complete and workers suspended");progress(a,b);
    }
    check(GetProcessHandleCount(GetCurrentProcess(),&after)&&before==after,"no leaked handles");stop.store(true);check(WaitForMultipleObjects(2,workers,TRUE,5000)==WAIT_OBJECT_0,"workers exit");CloseHandle(workers[0]);CloseHandle(workers[1]);
    std::puts("THREAD_FREEZE_REAL_WIN32_PASS cycles=20 workers=2; no game or code writes");
}
"""

def main():
    path=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'native_plugin/dinput8.cpp'
    src=path.read_text(encoding='utf-8')
    block=src[src.index('struct PendingCodePatch {'):src.index('// libdeflate v1.23 Whole-Entry Accelerator')]
    with tempfile.TemporaryDirectory(prefix='qps-freeze-test-') as td:
        td=Path(td);cpp=td/'freeze.cpp';exe=td/'freeze.exe'
        cpp.write_text(PRELUDE+'\n'+block+'\n'+POSTLUDE,encoding='utf-8')
        subprocess.run(['g++','-std=c++20','-O2',str(cpp),'-o',str(exe)],check=True,timeout=60)
        subprocess.run([str(exe)],check=True,timeout=15)
        block=src[src.index('struct SuspendedThreadInfo {'):src.index('void ApplyPendingPatchesSafely')]
        cpp.write_text(REAL_PRELUDE+'\n'+block+'\n'+REAL_POSTLUDE,encoding='utf-8')
        subprocess.run(['g++','-std=c++20','-O2',str(cpp),'-o',str(exe)],check=True,timeout=60)
        subprocess.run([str(exe)],check=True,timeout=15)
if __name__=='__main__':main()
