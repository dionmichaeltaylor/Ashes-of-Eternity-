#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <limits>

namespace AOEReview {
using Id = std::uint64_t;
enum class Kind { Damage, Attack, Dodge, Block, Interrupt, Reaction };
struct Event { Id sequence; double time; Kind kind; Id key = 0; double damage = 0; };
// Pure accounting candidate. The caller owns actual Aether and validates event eligibility.
class Ledger {
    struct Credit { double time, amount; Id target; bool damage; };
    struct Attack { double time; Id key; };
    std::deque<Credit> credits;
    std::deque<Attack> attacks;
    std::array<double, 3> last{{-INFINITY, -INFINITY, -INFINITY}};
    Id sequence = 0;
    double time = 0;
public:
    static double BaseCapacity(int level) { return 100 + 100.0 * (std::clamp(level,1,100)-1)/99; }
    static double EquipmentCapacity(int level,double bonus) { return BaseCapacity(level)*(1+std::clamp(bonus,0.0,0.30)); }
    static double PassiveRate(bool combat,double bonus) { return (combat?1.5:3.0)*(1+std::clamp(bonus,0.0,0.30)); }
    double CreditEvent(const Event& e,double current,double maximum) {
        if (!std::isfinite(e.time)||e.time<time||e.sequence<=sequence||!std::isfinite(current)||!std::isfinite(maximum)||maximum<=0||current<0||current>maximum) return 0;
        if ((e.kind==Kind::Damage && (!e.key||!std::isfinite(e.damage)||e.damage<=0)) || (e.kind==Kind::Attack && !e.key)) return 0;
        if(e.kind<Kind::Damage||e.kind>Kind::Reaction) return 0;
        sequence=e.sequence; time=e.time;
        while(!credits.empty()&&time-credits.front().time>=1.0) credits.pop_front();
        while(!attacks.empty()&&time-attacks.front().time>=5.0) attacks.pop_front();
        double all=0, damage=0, target=0;
        for(const auto& c:credits) { all+=c.amount; if(c.damage){damage+=c.amount;if(c.target==e.key)target+=c.amount;} }
        double want=0;
        switch(e.kind){
            case Kind::Damage: want=std::min({e.damage*0.005,3.0-target,6.0-damage}); break;
            case Kind::Attack: {
                unsigned repeats=0;for(const auto& a:attacks)if(a.key==e.key)repeats=std::min(3u,repeats+1);
                attacks.push_back({time,e.key});
                constexpr double shares[]={1,.75,.5,.25};want=.5*shares[repeats];break;
            }
            case Kind::Dodge: case Kind::Block: case Kind::Interrupt: {
                auto i=static_cast<unsigned>(e.kind)-static_cast<unsigned>(Kind::Dodge);
                constexpr double rests[]={2,1.5,3}, amounts[]={1,.5,1.5};
                if(time-last[i]<rests[i])return 0;
                last[i]=time;want=amounts[i];break;
            }
            case Kind::Reaction: want=1.5;break;
        }
        // Proposed policy: only actually received credit consumes the rolling budget;
        // cooldown and repeat history still advance when the pool is full.
        double give=std::max(0.0,std::min({want,10.0-all,maximum-current}));
        if(give>0)credits.push_back({time,give,e.key,e.kind==Kind::Damage});
        return give;
    }
};
}
#ifdef AOE_LEDGER_TEST
#include <cassert>
#include <iostream>
using namespace AOEReview;
int main(){
    auto eq=[](double a,double b){assert(std::abs(a-b)<1e-9);};
    Ledger l; Id s=0; auto add=[&](double t,Kind k,Id key=0,double d=0,double cur=0){return l.CreditEvent({++s,t,k,key,d},cur,200);};
    eq(add(0,Kind::Damage,1,1000),3);eq(add(0,Kind::Damage,1,1000),0);eq(add(0,Kind::Damage,2,1000),3);eq(add(0,Kind::Damage,3,1000),0);
    eq(add(0,Kind::Dodge),1);eq(add(0,Kind::Block),.5);eq(add(0,Kind::Interrupt),1.5);eq(add(0,Kind::Reaction),1);eq(add(.999,Kind::Reaction),0);
    eq(add(1,Kind::Damage,1,1000),3);eq(add(1,Kind::Dodge),0);eq(add(2,Kind::Dodge),1);eq(add(2,Kind::Block),.5);eq(add(3,Kind::Interrupt),1.5);
    Ledger a;eq(a.CreditEvent({1,0,Kind::Attack,1},0,200),.5);eq(a.CreditEvent({2,0,Kind::Attack,1},0,200),.375);eq(a.CreditEvent({3,0,Kind::Attack,1},0,200),.25);eq(a.CreditEvent({4,0,Kind::Attack,1},0,200),.125);eq(a.CreditEvent({4,0,Kind::Attack,1},0,200),0);eq(a.CreditEvent({5,5,Kind::Attack,1},0,200),.5);eq(a.CreditEvent({6,4,Kind::Reaction},0,200),0);
    Ledger b;eq(b.CreditEvent({1,0,Kind::Dodge},200,200),0);eq(b.CreditEvent({2,1,Kind::Dodge},0,200),0);eq(b.CreditEvent({3,2,Kind::Dodge},199.8,200),.2);eq(b.CreditEvent({4,2,Kind::Damage,1,-2},0,200),0);eq(b.CreditEvent({5,2,Kind::Damage,0,100},0,200),0);eq(b.CreditEvent({6,2,Kind::Damage,1,NAN},0,200),0);
    eq(Ledger::BaseCapacity(1),100);eq(Ledger::BaseCapacity(100),200);eq(Ledger::EquipmentCapacity(100,.8),260);eq(Ledger::PassiveRate(true,0),1.5);eq(Ledger::PassiveRate(true,.3),1.95);eq(Ledger::PassiveRate(false,0),3);
    std::cout<<"PASS: 33 deterministic C++ assertions\n";
}
#endif
