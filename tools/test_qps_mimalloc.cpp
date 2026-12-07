// Test the exact patched static object, without loading the game or replacing Windows heaps.
#include "mimalloc.h"
#include <atomic>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include <thread>
#include <vector>
int main(){
  constexpr unsigned N=25000;
  std::vector<void*> transfer[4];
  std::vector<std::thread> ts;
  std::atomic<unsigned> checked{0};
  for(unsigned k=0;k<4;k++) ts.emplace_back([&,k]{
    for(unsigned i=0;i<N;i++){
      size_t n=1+(i*37u+k*19u)%8192u;
      unsigned char v=(unsigned char)((i+k)%251);
      auto* ptr=(unsigned char*)mi_malloc(n);
      assert(ptr); std::memset(ptr,v,n);
      auto* grow=(unsigned char*)mi_realloc(ptr,n+67);
      assert(grow);
      for(size_t j=0;j<n;j++) assert(grow[j]==v);
      auto* shrink=(unsigned char*)mi_realloc(grow,1);
      assert(shrink && shrink[0]==v);
      if(i%100==0) transfer[k].push_back(shrink); else mi_free(shrink);
      checked++;
    }
  });
  for(auto& t:ts)t.join();
  // Free on another thread after producer termination; tests abandoned segments.
  for(auto& group:transfer)for(auto* ptr:group)mi_free(ptr);
  for(size_t n:{size_t(1<<20),size_t(64)<<20}){
    auto* ptr=(unsigned char*)mi_malloc(n);
    assert(ptr); ptr[0]=31; ptr[n-1]=79;
    auto* grow=(unsigned char*)mi_realloc(ptr,n+4096);
    assert(grow && grow[0]==31 && grow[n-1]==79); mi_free(grow);
  }
  void* old=mi_malloc(64);assert(old);std::memset(old,42,64);
  volatile size_t impossible=std::numeric_limits<size_t>::max();
  void* fail=mi_realloc(old,impossible); assert(!fail);
  assert(((unsigned char*)old)[63]==42); mi_free(old);
  assert(checked==4*N);
  std::printf("PASS mimalloc %u allocation/grow/shrink cycles, cross-thread free, huge blocks, failed realloc preservation\n",checked.load());
}
