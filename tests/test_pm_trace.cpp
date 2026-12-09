#include <cassert>
#include <cstdio>
#include "Ath10kPMTrace.hpp"
int main(){
    using namespace Ath10k;
    PMTrace t; PMTraceRecord out[PMTrace::capacity]{};
    assert(t.copyOrdered(out)==0);
    t.add(10,PMTraceEvent::PolicyMakerEnter,1,2,3);
    t.add(20,PMTraceEvent::SetStateEnter,0);
    t.add(21,PMTraceEvent::SetStateReturn,0,0);
    t.add(22,PMTraceEvent::ProviderWill,0,258);
    t.add(23,PMTraceEvent::ProviderDid,0,258);
    t.add(24,PMTraceEvent::GeneralRoot,0xe0000280);
    t.add(25,PMTraceEvent::PriorityRoot,0xe0000340);
    t.add(26,PMTraceEvent::PriorityCapability,1,15,0);
    assert(t.copyOrdered(out)==8 && out[0].sequence==1 && out[0].c==3 && out[7].c==0);
    assert(t.policyCalls==1 && t.setStateCalls==1 && t.providerWill==1 && t.providerDid==1 && t.generalCalls==1 && t.priorityCalls==1);
    for(unsigned i=0;i<100;++i)t.add(30+i,PMTraceEvent::PriorityRoot,i);
    assert(t.copyOrdered(out)==32 && t.sequence==108 && t.priorityCalls==101);
    for(unsigned i=0;i<32;++i){assert(out[i].sequence==77+i && out[i].a==68+i && out[i].reserved==0);}
    assert(t.policyCalls==1 && t.setStateCalls==1 && t.generalCalls==1);
    // Reproduce the hardware trace: two noisy general messages must not evict milestones.
    PMTrace boot;
    assert(boot.add(1,PMTraceEvent::BeforeSuperStart,2,0xffffffffu,2));
    assert(boot.add(2,PMTraceEvent::AfterPMInit,3,0,2));
    assert(boot.add(3,PMTraceEvent::PolicyMakerReturn,0xe00002c7u));
    for(unsigned i=0;i<1000;++i){
        assert(!boot.add(4+i,PMTraceEvent::GeneralRoot,0xe0034100u));
        assert(!boot.add(4+i,PMTraceEvent::GeneralRoot,0xe0034150u));
    }
    assert(boot.sequence==2003 && boot.generalCalls==2000 && boot.generalSuppressed==2000);
    assert(boot.clamshellCalls==1000 && boot.assertionCalls==1000);
    assert(boot.copyOrdered(out)==3 && out[2].sequence==3);
    assert(boot.add(1005,PMTraceEvent::GeneralRoot,0xe0000280u));
    assert(boot.add(1006,PMTraceEvent::GeneralRoot,0xdeadbeefu));
    assert(boot.copyOrdered(out)==5 && out[3].sequence==2004 && out[4].a==0xdeadbeefu);
    assert(boot.add(1007,PMTraceEvent::AfterRegisterRequest,3,1,2));
    assert(boot.add(1008,PMTraceEvent::AfterInitialRequest,3,1,2));
    assert(boot.add(1009,PMTraceEvent::RuntimeSample,2,0xffffffffu,2));
    for(unsigned i=0;i<100;++i)boot.add(1010+i,PMTraceEvent::ProviderDid,i);
    boot.add(1200,PMTraceEvent::AfterPMInit,2,0xffffffffu,2);
    assert(boot.copyOrdered(out)==32);
    assert(boot.copyStartup(out)==6 && out[0].sequence==1 && out[1].a==3 && out[2].a==0xe00002c7u);
    assert(out[3].event==24 && out[4].event==25 && out[5].event==8);
    PMTrace on;
    on.add(1,PMTraceEvent::SetStateEnter,1);
    on.add(2,PMTraceEvent::SetStateReturn,1,0);
    on.add(3,PMTraceEvent::InitialOnSample,3,1,2);
    for(unsigned i=0;i<100;++i)on.add(4+i,PMTraceEvent::SetStateEnter,0);
    assert(on.copyStartup(out)==3 && out[0].a==1 && out[1].event==17 && out[2].event==26 && out[2].b==1);
    puts("PM trace ring passed: fixed capacity, ordered wrap, cumulative counters, pointer-free records.");
}
