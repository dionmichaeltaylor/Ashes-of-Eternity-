#include "Encounter.hpp"
#include <cassert>
#include <limits>
#include <iostream>

using namespace aoe_review;

int main() {
    Attack claw{"A", "AttackClaw", 18./30, .50, .18, .65,
                {{Channel::Posture, 0, "Pose"}, {Channel::Audio, .2, "Sound"},
                 {Channel::Direction, .1, "Flash", true}, {Channel::Impact, .5, "Gore", false, true}}};
    Attack lunge{"B", "AttackLunge", 20./30, .75, .25, .95,
                 {{Channel::Weapon, 0, "Raise"}}};
    Profile profile{"Fixture", {Role::Melee, Role::Elite}, "Movement", "Hit", "Stagger", "Fall",
                    {"Module"}, {claw, lunge}};
    // Synthetic encounter only. No production character receives these triggers.
    Encounter spec{"Test", "rev1", "Intro", "Complete", 100, profile,
                   {{"First", 10000, {0,1}, "", ""},
                    {"Second", 7500, {1}, "Wave", "Change"},
                    {"Last", 3000, {0}, "", ""}}};
    assert(valid(spec) && claw.playRate() == 1.2);
    auto broken = spec;
    broken.phases[0].sequence = {2};
    assert(!valid(broken));
    broken = spec;
    broken.profile.attacks[0].cues[0].flashes = true;
    assert(!valid(broken));
    broken = spec;
    broken.phases[1].enterAt = 10000;
    assert(!valid(broken));
    broken = spec;
    broken.profile.attacks.front().active = std::numeric_limits<double>::quiet_NaN();
    assert(!valid(broken));

    for (int i=0; i<10; ++i) {
        spec.id = "Test" + std::to_string(i);
        Session s(spec);
        State saved;
        assert(s.ready() && !s.checkpoint(saved) && s.start(0).empty());
        assert(s.begin().size() == 2 && s.begin().empty());
        assert(s.start(101).front().kind == EventKind::Outside);
        assert(s.start(100, {true,false}).size() == 2);
        assert(!s.checkpoint(saved) && s.start(0).empty());
        assert(s.advance(.49).size() == 1);
        assert(s.advance(.01).front().kind == EventKind::Contact);
        assert(s.advance(.18).front().kind == EventKind::Recover);
        assert(s.advance(.65).front().kind == EventKind::Ready);
        assert(s.advance(1).empty() && s.checkpoint(saved));
        Session copy(spec);
        State damaged = saved;
        damaged.revision = "stale";
        assert(!copy.restore(damaged));
        damaged = saved;
        damaged.cursor = 100;
        assert(!copy.restore(damaged));
        assert(copy.restore(saved) && copy.begin().empty());
        assert(copy.start(0).front().id == "B");
        const auto phase = copy.damageTo(3000);
        assert(phase.size() == 5 && phase[0].kind == EventKind::Cancel &&
               phase[2].kind == EventKind::Reinforce && phase[4].id == "Last");
        assert(copy.damageTo(3000).empty() && copy.advance(99).empty());
        copy.start(0, {false,true});
        const auto late = copy.advance(3);
        assert(late.size() == 6 && late.back().kind == EventKind::Ready);
        assert(copy.damageTo(0).back().kind == EventKind::Quest);
        assert(copy.damageTo(0).empty() && copy.checkpoint(saved));
        Session completed(spec);
        assert(completed.restore(saved) && completed.start(0).empty());
    }
    Session interrupt(spec);
    interrupt.begin();
    interrupt.start(0);
    assert(interrupt.advance(.49).size() == 2);
    assert(interrupt.cancel().front().kind == EventKind::Cancel);
    assert(interrupt.cancel().empty() && interrupt.advance(1).empty());
    assert(interrupt.start(0).front().id == "B");
    auto death = interrupt.damageTo(0);
    assert(death.size() == 3 && death.front().kind == EventKind::Cancel);
    assert(interrupt.advance(3).empty() && interrupt.damageTo(0).empty());
    State done;
    assert(interrupt.checkpoint(done));
    Session reload(spec);
    done.finished = false;
    assert(!reload.restore(done));
    done.finished = true;
    assert(reload.restore(done) && reload.begin().empty() && reload.damageTo(0).empty());
    spec.profile.attacks[0].active = spec.profile.attacks[0].recovery = 0;
    Session instant(spec);
    instant.begin();
    instant.start(0, {true, false});
    const auto burst = instant.advance(.5);
    assert(burst.size() == 4 && burst[1].kind == EventKind::Contact &&
           burst[2].kind == EventKind::Recover && burst[3].kind == EventKind::Ready);
    std::cout << "PASS ten isolated sessions, cues, timing, phases and restore\n";
}
