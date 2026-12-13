"""Regression against extracted exact production functions. No DST or DLL loading."""
from pathlib import Path
import subprocess, tempfile, sys
root=Path(__file__).resolve().parents[2]
src=Path(sys.argv[1]).read_text(encoding='utf-8') if len(sys.argv)>1 else (root/'native_plugin/dinput8.cpp').read_text(encoding='utf-8')
def cut(a,b):
    i=src.index(a);return src[i:src.index(b,i)]
pre=r"""
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
using DWORD=unsigned long;
constexpr DWORD PAGE_READWRITE=4;
static int errors=0, checks=0;
void ck(bool ok,const char* msg){++checks;if(!ok){++errors;std::fprintf(stderr,"FAIL %s\n",msg);}}
static float f=1.f/30;static double d=1./30;
float* g_clientSimTickFloatPtr=&f;double* g_clientSimTickDoublePtr=&d;
float *g_clientAnimShaderTickPtr=nullptr,*g_clientPathfinderTickPtr=nullptr,*g_clientSpatialTickPtr=nullptr,*g_clientSimTimeDiffPtr=nullptr,*g_clientNetTickScalePtr=nullptr;
void** g_clientNetMgrGlobalPtr=nullptr;
void (*g_fnClientSetNetTickRate)(void*,uint32_t)=nullptr;
void (*g_fnClientSetDownloadMs)(void*,uint64_t)=nullptr;
std::atomic<int> g_clientSimTickRate{30};std::atomic<uint32_t> g_clientSimTickGen{0};
static void* reject=nullptr;static int open=0;
static bool VirtualProtect(void* ptr,size_t,DWORD prot,DWORD* old){if(prot==PAGE_READWRITE){if(ptr==reject)return false;*old=2;++open;}else{*old=4;--open;}return true;}
static void LogMsg(const char*,...){}
std::atomic<bool> g_optFastSpatialQuery{true};
long long g_clientSpatialQueries=0,g_clientSpatialCells=0;
void InterlockedAdd64(long long* p,uint32_t n){*p+=n;}
int calls=0,visits=0;void* seenGrid=nullptr;const float* seenPos=nullptr;void* seenVisitor=nullptr;float seenRadius=0;
void original(void* grid,const float* pos,float radius,void* visitor){++calls;seenGrid=grid;seenPos=pos;seenRadius=radius;seenVisitor=visitor;}
bool visit(void*,void*){++visits;return true;}
using Query=void(*)(void*,const float*,float,void*);using Visitor=bool(*)(void*,void*);
Query g_origClientSpatialQuery[5]={original,original,original,original,original};
Visitor g_clientSpatialVisitor[5]={visit,visit,visit,visit,visit};
std::atomic<int> g_inGameplay{1},g_pressureGuardActive{1};
std::atomic<uint64_t> g_worldHudUntilMs{999},g_placementGuardUntilMs{999};
std::atomic<int64_t> g_vmBaseInterpFrames{0},g_vmBaseWorldPos{0},g_vmBaseSpatialQueries{0};
long long g_animInterpFrames=0,g_worldPosInterpCount=0;
long long InterlockedCompareExchange64(long long* p,long long,long long){return *p;}
int g_hd2dStateLock=0;struct {float params[2]{1,1};} g_hd2dState;
std::atomic<float> g_hd2dMasterStr{1};std::atomic<uint32_t> g_hd2dStateGen{0};
void AcquireSRWLockExclusive(int*){}void ReleaseSRWLockExclusive(int*){}
void (*g_origLuaOpenLibs)(void*)=nullptr;void RegisterHyperSmoothLuaApi(void*){}
"""
post=r"""
int main(){
    reject=&d;ck(!SetClientSimTickRate(60),"partial protect rejects transition");ck(f==1.f/30&&d==1./30&&g_clientSimTickRate==30&&g_clientSimTickGen==0&&open==0,"no partial primary write");
    reject=nullptr;f=1.f/30;d=1./30;ck(SetClientSimTickRate(60)&&f==1.f/60&&d==1./60&&g_clientSimTickRate==60&&g_clientSimTickGen==1&&open==0,"normal 60");
    reject=&f;ck(!SetClientSimTickRate(30)&&f==1.f/60&&d==1./60&&g_clientSimTickGen==1&&open==0,"first protection fails");reject=&d;
    ck(!SetClientSimTickRate(30)&&f==1.f/60&&d==1./60&&g_clientSimTickGen==1&&open==0,"restore failure before write");reject=nullptr;f=1.f/60;d=1./60;
    ck(SetClientSimTickRate(30)&&f==1.f/30&&d==1./30&&g_clientSimTickGen==2&&open==0,"normal restore");ck(!SetClientSimTickRate(120)&&g_clientSimTickGen==2,"invalid tick");
    HookLuaOpenLibs(nullptr);ck(g_placementGuardUntilMs==0&&g_worldHudUntilMs==0&&g_pressureGuardActive==0,"new VM clears both leases");
    alignas(8) uint8_t grid[64]{};float pos[2]={0,0};int visitor=1;
    void* ents[]={&visitor};ClientSpatialCell cells[2]={{0,0,nullptr,ents,ents+1,ents+1},{1,0,nullptr,ents,ents+1,ents+1}};
    auto set=[&](const ClientSpatialCell* b,const ClientSpatialCell* e,float size){std::memcpy(grid+8,&b,8);std::memcpy(grid+16,&e,8);std::memcpy(grid+56,&size,4);};
    auto fallback=[&](const char* label){int before=calls;HookClientSpatialQuery<0>(grid,pos,1,&visitor);ck(calls==before+1&&seenGrid==grid&&seenPos==pos&&seenVisitor==&visitor&&seenRadius==1,label);};
    set(nullptr,nullptr,1);fallback("null cells");set(cells,cells,1);fallback("empty cells");set(cells+1,cells,1);fallback("reverse cells");set(cells,cells+2,0);fallback("zero size");set(cells,cells+2,-1);fallback("negative size");set(cells,cells+2,NAN);fallback("nan size");set(cells,cells+2,INFINITY);fallback("infinite size");
    set(cells,cells+2,1);int before=calls;HookClientSpatialQuery<0>(grid,pos,0.1f,&visitor);ck(calls==before&&visits==1,"valid grid fast path");
    g_optFastSpatialQuery=false;fallback("disabled control");g_optFastSpatialQuery=true;
    uint8_t data[]={1,2,3,1,2,3,9};uint8_t sig[]={1,2,3};
    ck(FindPatternInText(data,7,sig,3)==nullptr,"ambiguous exact pattern");ck(FindMaskedPatternInText(data,7,sig,"x?x",3)==nullptr,"ambiguous masked pattern");
    ck(FindPatternInText(data,3,sig,3)==data,"unique exact");ck(FindMaskedPatternInText(data,3,sig,"x?x",3)==data,"unique masked");ck(FindPatternInText(data+6,1,sig,3)==nullptr,"too short");
    ck(FindPatternInText(data,7,sig,0)==nullptr,"empty signature");ck(FindPatternInText(data,7,nullptr,3)==nullptr,"null signature");ck(FindMaskedPatternInText(data,7,sig,"x?",3)==nullptr,"short mask");ck(FindMaskedPatternInText(data,7,sig,"xxx?",3)==nullptr,"long mask");ck(FindMaskedPatternInText(data,7,sig,"???",3)==nullptr,"all wildcard");ck(FindMaskedPatternInText(data,7,sig,"x!x",3)==nullptr,"invalid mask");ck(FindMaskedPatternInText(data,7,sig,nullptr,3)==nullptr,"null mask");
    if(errors)return 1;std::printf("R7_CONTROLLED_PASS checks=%d tick pair, VM leases, spatial fallback, signature ambiguity\n",checks);
}
"""

win_pre=r"""
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <initializer_list>
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
float* g_clientSimTickFloatPtr=nullptr; double* g_clientSimTickDoublePtr=nullptr;
float *g_clientAnimShaderTickPtr=nullptr,*g_clientPathfinderTickPtr=nullptr,*g_clientSpatialTickPtr=nullptr,*g_clientSimTimeDiffPtr=nullptr,*g_clientNetTickScalePtr=nullptr;
void** g_clientNetMgrGlobalPtr=nullptr;
void (*g_fnClientSetNetTickRate)(void*,uint32_t)=nullptr;
void (*g_fnClientSetDownloadMs)(void*,uint64_t)=nullptr;
std::atomic<int> g_clientSimTickRate{30};std::atomic<uint32_t> g_clientSimTickGen{0};
static void* reject=nullptr;
static BOOL WINAPI GuardedProtect(void* p,SIZE_T n,DWORD mode,DWORD* old){if(p==reject&&mode==PAGE_READWRITE)return FALSE;return VirtualProtect(p,n,mode,old);}
#define VirtualProtect GuardedProtect
static void LogMsg(const char*,...){}
static void ck(bool ok,const char* label){if(!ok){std::fprintf(stderr,"FAIL real %s\n",label);std::exit(1);}}
static DWORD protection(void* p){MEMORY_BASIC_INFORMATION info{};ck(VirtualQuery(p,&info,sizeof(info))==sizeof(info),"VirtualQuery");return info.Protect;}
"""
win_post=r"""
int main(){
    SYSTEM_INFO info{};GetSystemInfo(&info);const size_t size=info.dwPageSize;
    auto* mem=static_cast<unsigned char*>(VirtualAlloc(nullptr,2*size,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE));
    ck(mem!=nullptr,"alloc"); DWORD old=0;
    for(bool same:{true,false}){
        auto* f=reinterpret_cast<float*>(mem);
        auto* d=reinterpret_cast<double*>(mem+(same?16:size));
        g_clientSimTickFloatPtr=f;g_clientSimTickDoublePtr=d;
        ck(VirtualProtect(mem,2*size,PAGE_READWRITE,&old),"init writable");
        *f=1.f/30;*d=1./30;g_clientSimTickRate=30;g_clientSimTickGen=0;
        ck(VirtualProtect(mem,2*size,PAGE_READONLY,&old),"init readonly");
        for(int i=0;i<50;++i){
            reject=d;
            ck(!SetClientSimTickRate(60)&&*f==1.f/30&&*d==1./30&&g_clientSimTickRate==30,"failed second permission, both unchanged");
            ck(protection(f)==PAGE_READONLY&&protection(d)==PAGE_READONLY,"failure permissions restored");
            reject=nullptr;
            ck(SetClientSimTickRate(60)&&*f==1.f/60&&*d==1./60,"60");
            ck(protection(f)==PAGE_READONLY&&protection(d)==PAGE_READONLY,"60 permissions restored");
            ck(SetClientSimTickRate(30)&&*f==1.f/30&&*d==1./30,"30");
            ck(protection(f)==PAGE_READONLY&&protection(d)==PAGE_READONLY,"30 permissions restored");
        }
        ck(g_clientSimTickGen==100,"generation count");
    }
    ck(VirtualFree(mem,0,MEM_RELEASE),"free");
    std::puts("R7_WIN32_PROTECTION_PASS 100 cycles on same/separate private pages; no game or DLL loading");
}
"""

blocks=[cut('uint8_t* FindPatternInText(', 'uint8_t* ResolveRel32Call('),cut('static bool PatchClientFloatProtected(', 'void InitClientSimTickPointers('),cut('struct ClientSpatialCell {','static uint8_t* FindUniqueMaskedCallsite('),cut('template <size_t Slot>\nstatic void HookClientSpatialQuery(', 'static bool QueueRel32NearRelayHook('),cut('void HookLuaOpenLibs(void* L) {','void PrepareLuaBridgeHook(')]
with tempfile.TemporaryDirectory(prefix='qps-r7-') as td:
    f=Path(td)/'t.cpp';exe=Path(td)/('t.exe' if sys.platform=='win32' else 't');f.write_text(pre+'\n'+'\n'.join(blocks)+post,encoding='utf8')
    subprocess.run(['g++','-std=c++20','-O2',str(f),'-o',str(exe)],check=True,timeout=60)
    subprocess.run([str(exe)],check=True,timeout=15)
    if sys.platform=='win32':
        f.write_text(win_pre+'\n'+blocks[1]+win_post,encoding='utf8')
        subprocess.run(['g++','-std=c++20','-O2',str(f),'-o',str(exe)],check=True,timeout=60)
        subprocess.run([str(exe)],check=True,timeout=15)
