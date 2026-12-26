#include "GaokunPeriphBridge.h"
#include <cassert>
#include <cstdio>

namespace pb=GkPeriphBridge;
struct Votes {
    unsigned word, writes=0;
    bool deny=false;
    unsigned read(unsigned off) {assert(off==8);return word;}
    void write(unsigned off, unsigned value) {
        assert(off==8);
        assert(((word^value)&~0x1080u)==0);
        ++writes;
        if(!deny)word=value;
    }
    void delayUs(unsigned us){assert(us==1);}
};

int main() {
    for(unsigned mode=0;mode<7;++mode) {
        Votes bus{mode==3?0x9180u:0x8100u,0,mode==1};
        unsigned reads=0;
        auto clock=[&](uint64_t base,unsigned off)->unsigned {
            assert(base==pb::kGccBase);
            if(off==0x173a4 && (mode==2 || !(bus.word&0x1000)))return 0x80000000u;
            if(off==0x17008)return 0x80000002u;
            return 0;
        };
        auto uart=[&](uint64_t base,unsigned off)->unsigned {
            assert(base==pb::kBtUart2Base && (bus.word&0x1080)==0x1080);
            assert(off!=0x780u && off!=0x700u);
            ++reads;
            bus.word |= 0x40000; // a different client adds a vote
            if(off==pb::kGeniFwRevRo)return mode==5?0x301:0x201;
            return 0;
        };
        pb::BridgePolicy policy{};
        policy.btMode=mode==4?pb::BringupMode::Disabled:pb::BringupMode::ReadOnlySurvey;
        pb::BtVoteSurvey sv{};
        if(!mode)assert(pb::uart2ClockHalted(clock)==5);
        auto result=pb::surveyBtUart2WithClockVote(clock,bus,uart,policy,sv,4,true,
            [](const pb::BtSurveyResult &,const pb::BtVoteSurvey &,void *ctx){
                return *static_cast<unsigned *>(ctx)!=6;
            },&mode);
        char line[96]={};
        pb::formatBtVoteRow(line,sizeof(line),result,sv);
        puts(line);
        assert(!result.resetTouched);
        assert(result.valid==(mode==0 || mode==3 || mode==6));
        assert(sv.sampled==result.valid);
        assert(reads==(result.valid?12u:mode==5?6u:0u));
        if(mode==6) {assert(!sv.restored && bus.word==0x49180u);continue;}
        assert(bus.word==(mode==3?0x49180u:mode==4 || mode==1?0x8100u:mode==2?0x8180u:0x48180u));
        if(mode==3 || mode==4)assert(bus.writes==0);
    }
}
