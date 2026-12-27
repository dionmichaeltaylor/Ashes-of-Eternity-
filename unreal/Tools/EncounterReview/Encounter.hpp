#pragma once

// Standard C++17 reference evaluator. No Unreal includes, reflection or asset writes.
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <string>
#include <utility>
#include <vector>

namespace aoe_review {
using Id = std::string;
using Index = std::size_t;
enum class Role { Melee, Ranged, Charge, Caster, Summoner, Ambush, Heavy, Elite };
enum class Channel { Posture, Weapon, Direction, Ground, Audio, Charge, Projectile, Impact, Recovery };
enum class EventKind { Intro, Phase, Reinforce, Arena, Start, Cue, Contact, Recover,
                       Ready, Cancel, Finish, Quest, Outside };

struct Cue {
    Channel channel;
    double at; // seconds from animation start
    Id asset;
    bool flashes = false;
    bool gore = false;
};
struct Attack {
    Id id, motion;
    double motionHit, windUp, active, recovery;
    std::vector<Cue> cues;
    double playRate() const { return motionHit / windUp; }
};
struct Profile {
    Id id;
    std::vector<Role> roles;
    Id movement, reaction, stagger, death;
    std::vector<Id> mutations;
    std::vector<Attack> attacks;
};
struct Phase {
    Id id;
    int enterAt; // remaining health, basis points
    std::vector<Index> sequence; // repeat indices to author a pattern
    Id reinforcements, environment;
};
struct Encounter {
    Id id, revision, intro, completion;
    double arenaRadiusCm; // zero delegates bounds to the host
    Profile profile;
    std::vector<Phase> phases;
};
struct State {
    Id id, revision;
    int health = 10000;
    Index phase = 0, cursor = 0;
    bool started = false, finished = false;
};
struct Event {
    EventKind kind;
    Id id;
    double at = 0;
    Channel channel = Channel::Posture;
};
struct Presentation { bool reducedFlash = false, allowGore = false; };
using Events = std::vector<Event>;

inline bool duration(double value) {
    return std::isfinite(value) && value >= 0 && value <= 1.e9;
}
inline bool valid(const Encounter& spec) {
    const auto& p = spec.profile;
    if (spec.id.empty() || spec.revision.empty() || !duration(spec.arenaRadiusCm) ||
        p.id.empty() || p.roles.empty() || p.movement.empty() || p.reaction.empty() ||
        p.stagger.empty() || p.death.empty() || spec.phases.empty() ||
        spec.phases.front().enterAt != 10000) return false;
    std::vector<Id> ids;
    for (const auto& a : p.attacks) {
        if (a.id.empty() || a.motion.empty() || !duration(a.motionHit) || !a.motionHit ||
            !duration(a.windUp) || a.windUp < .15 || !duration(a.active) ||
            !duration(a.recovery) || std::find(ids.begin(), ids.end(), a.id) != ids.end())
            return false;
        ids.push_back(a.id);
        bool persistentWarning = false;
        for (const auto& c : a.cues) {
            if (!duration(c.at) || c.at > a.windUp + a.active + a.recovery ||
                c.asset.empty()) return false;
            if (c.at < a.windUp && !c.gore && !c.flashes && c.channel != Channel::Audio &&
                c.channel != Channel::Impact && c.channel != Channel::Recovery)
                persistentWarning = true;
        }
        if (!persistentWarning) return false;
    }
    ids.clear();
    int previous = 10001;
    for (const auto& phase : spec.phases) {
        if (phase.id.empty() || phase.enterAt >= previous || phase.enterAt <= 0 ||
            phase.sequence.empty() || std::find(ids.begin(), ids.end(), phase.id) != ids.end())
            return false;
        for (auto index : phase.sequence) if (index >= p.attacks.size()) return false;
        previous = phase.enterAt;
        ids.push_back(phase.id);
    }
    return true;
}

// Authority supplies health, eligibility and attack starts. Calls never apply damage.
class Session {
    Encounter spec;
    State current;
    Events timeline;
    Index next = 0;
    double elapsed = 0;
    bool configured;

    Index phaseFor(int hp) const {
        Index i = 0;
        while (i+1 < spec.phases.size() && hp <= spec.phases[i+1].enterAt) ++i;
        return i;
    }
    void enter(Events& out) {
        const auto& p = spec.phases[current.phase];
        current.cursor = 0;
        out.push_back({EventKind::Phase, p.id});
        if (!p.reinforcements.empty()) out.push_back({EventKind::Reinforce, p.reinforcements});
        if (!p.environment.empty()) out.push_back({EventKind::Arena, p.environment});
    }

public:
    explicit Session(Encounter data) : spec(std::move(data)), configured(valid(spec)) {
        current.id = spec.id;
        current.revision = spec.revision;
    }
    bool ready() const { return configured; }
    bool busy() const { return next < timeline.size(); }

    // Only checkpoint between attacks after the caller has committed event effects.
    bool checkpoint(State& out) const {
        if (!configured || busy() || !current.started) return false;
        out = current;
        return true;
    }
    bool restore(const State& saved) {
        if (!configured || current.started || saved.id != spec.id ||
            saved.revision != spec.revision || !saved.started || saved.health < 0 ||
            saved.health > 10000 || saved.finished != (saved.health == 0) ||
            saved.phase >= spec.phases.size() ||
            (!saved.finished && saved.phase != phaseFor(saved.health)) ||
            saved.cursor >= spec.phases[saved.phase].sequence.size()) return false;
        current = saved;
        return true;
    }
    Events begin() {
        Events out;
        if (!configured || current.started) return out;
        current.started = true;
        if (!spec.intro.empty()) out.push_back({EventKind::Intro, spec.intro});
        enter(out);
        return out;
    }
    Events cancel() {
        if (!busy()) return {};
        timeline.clear();
        next = 0;
        return {{EventKind::Cancel, spec.id}};
    }
    Events damageTo(int hp) {
        if (!current.started || current.finished || hp < 0 || hp >= current.health) return {};
        current.health = hp;
        Events out;
        if (!hp) {
            out = cancel();
            current.finished = true;
            out.push_back({EventKind::Finish, spec.id});
            if (!spec.completion.empty()) out.push_back({EventKind::Quest, spec.completion});
            return out;
        }
        const auto target = phaseFor(hp);
        if (target != current.phase) {
            out = cancel();
            while (current.phase < target) {
                ++current.phase;
                enter(out);
            }
        }
        return out;
    }
    Events advance(double seconds) {
        Events out;
        if (!busy() || !duration(seconds)) return out;
        elapsed += seconds;
        while (busy() && timeline[next].at <= elapsed + 1.e-10)
            out.push_back(timeline[next++]);
        return out;
    }
    Events start(double radiusCm, Presentation preferences = {}) {
        if (!current.started || current.finished || busy() || !duration(radiusCm)) return {};
        if (spec.arenaRadiusCm > 0 && radiusCm > spec.arenaRadiusCm)
            return {{EventKind::Outside, spec.id}};
        const auto& seq = spec.phases[current.phase].sequence;
        const auto& a = spec.profile.attacks[seq[current.cursor]];
        current.cursor = (current.cursor+1) % seq.size();
        elapsed = 0;
        next = 0;
        timeline = {{EventKind::Start, a.id}};
        for (const auto& c : a.cues) {
            if ((c.flashes && preferences.reducedFlash) || (c.gore && !preferences.allowGore))
                continue;
            timeline.push_back({EventKind::Cue, c.asset, c.at, c.channel});
        }
        timeline.push_back({EventKind::Contact, a.id, a.windUp});
        timeline.push_back({EventKind::Recover, a.id, a.windUp + a.active});
        timeline.push_back({EventKind::Ready, a.id, a.windUp + a.active + a.recovery});
        std::stable_sort(timeline.begin(), timeline.end(),
                         [](const Event& a, const Event& b){ return a.at < b.at; });
        return advance(0);
    }
};
} // namespace aoe_review
