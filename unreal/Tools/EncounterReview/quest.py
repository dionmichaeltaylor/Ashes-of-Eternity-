"""Replay local quest events into a deterministic preview and versioned checkpoint."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re

from jsonschema import Draft202012Validator
from validate import read, validate


def require(value, reason):
    if not value:
        raise ValueError(reason)


def check(data, packet, complete=False):
    errors = validate(packet)
    require(not errors, str(errors))
    schema = read(Path(__file__).with_name('quests.schema.json'))
    for error in Draft202012Validator(schema).iter_errors(data):
        raise ValueError(f'{error.json_path}: {error.message}')
    graphs = {q['id']: q for q in packet['quests']}
    profiles = data['bindings']
    require(len(profiles) == len(graphs) and {q['id'] for q in profiles} == graphs.keys(),
            'provide one binding per graph')
    npcs = {n['id'] for n in data['npcs']}
    require(len(npcs) == len(data['npcs']), 'duplicate NPC')
    for npc in data['npcs']:
        require(not set(npc['requires']).intersection(npc['blocks']), 'contradictory NPC guard')
    slots = set()
    for binding in profiles:
        key = binding['id']
        slot = binding['slot']
        if binding['category'] == 'fragment':
            require(slot is not None and slot not in slots, 'missing or duplicate fragment slot')
            slots.add(slot)
        else:
            require(slot is None, 'only fragment bindings have slots')
        require(binding['npc'] is None or binding['npc'] in npcs, 'unknown NPC')
        if binding['category'] == 'resident':
            require(binding['npc'] in npcs, 'resident requires an NPC')
        edges = {(s['id'], t) for s in graphs[key]['states'] for t in s['next']}
        actual, seen = set(), set()
        for rule in binding['rules']:
            actual.add((rule['from'], rule['to']))
            signature = rule['from'], rule['kind'], rule['subject']
            require(signature not in seen, f'{key}: ambiguous event')
            seen.add(signature)
            require(not set(rule['requires']).intersection(rule['blocks']), 'contradictory guard')
            require(not set(rule['set']).intersection(rule['clear']), 'contradictory flag change')
            if rule['kind'] in ('dialogue', 'choice'):
                require(binding['npc'] in npcs, 'dialogue requires NPC')
        require(edges == actual, f'{key}: rules must cover exactly the declared graph edges')
    if complete:
        require(slots == set(range(1, 8)), 'expected all seven unique fragment slots')


def allowed(record, flags):
    return set(record['requires']) <= flags and not flags.intersection(record['blocks'])


class Ledger:
    def __init__(self, packet, data, complete=False):
        check(data, packet, complete)
        self.data = deepcopy(data)
        self.states = {q['id']: q['start'] for q in packet['quests']}
        self.flags = set(data['initialFlags'])
        self.rewards = set()
        self.progress = {k: {} for k in self.states}
        self.log = {}
        canonical = json.dumps([packet['quests'], data], sort_keys=True)
        self.version = hashlib.sha256(canonical.encode()).hexdigest()

    def available(self):
        return sorted(n['id'] for n in self.data['npcs'] if allowed(n, self.flags))

    def apply(self, event):
        require(isinstance(event, dict) and set(event) == {'id','kind','subject'} and
                all(isinstance(s, str) and re.fullmatch('[A-Za-z][A-Za-z0-9_]*', s)
                    for s in event.values()), 'invalid event')
        key = event['id']
        if key in self.log:
            require(self.log[key] == event, 'event ID reused for different data')
            return []
        # Every quest sees the pre-event world. Do not cascade within the same tick.
        matches = []
        available = self.available()
        for q in self.data['bindings']:
            name = q['id']
            if event['kind'] in ('dialogue','choice') and q['npc'] not in available:
                continue
            for i, r in enumerate(q['rules']):
                if (r['from'] == self.states[name] and event['kind'] == r['kind']
                        and event['subject'] == r['subject'] and allowed(r, self.flags)):
                    matches.append((name, str(i), r))
        require(matches, 'no eligible objective for event')
        finished = [(name, r) for name, i, r in matches
                    if self.progress[name].get(i, 0) + 1 >= r['count']]
        add = {f for _, r in finished for f in r['set']}
        remove = {f for _, r in finished for f in r['clear']}
        require(not add.intersection(remove), 'conflicting simultaneous effects')
        self.log[key] = dict(event)
        for name, i, _ in matches:
            self.progress[name][i] = self.progress[name].get(i, 0) + 1
        self.flags = (self.flags - remove) | add
        receipts = []
        for name, r in finished:
            self.states[name] = r['to']
            self.progress[name].clear()
            for reward in r['rewards']:
                token = name + '/' + reward
                if token not in self.rewards:
                    self.rewards.add(token)
                    receipts.append(token)
        return sorted(receipts)

    def checkpoint(self):
        return {'version': self.version, 'events': deepcopy(list(self.log.values()))}

    def restore(self, save):
        require(not self.log and isinstance(save, dict) and save.get('version') == self.version
                and isinstance(save.get('events'), list), 'incompatible checkpoint')
        trial = deepcopy(self)
        for event in save['events']:
            trial.apply(event)
        self.__dict__.update(trial.__dict__)

    def status(self):
        return dict(states=self.states.copy(), counts=deepcopy(self.progress), npcs=self.available(),
                    flags=sorted(self.flags), receipts=sorted(self.rewards))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet', type=Path)
    parser.add_argument('bindings', type=Path)
    parser.add_argument('--events', type=Path)
    parser.add_argument('--load', type=Path)
    parser.add_argument('--save', type=Path)
    parser.add_argument('--complete', action='store_true')
    args = parser.parse_args()
    try:
        ledger = Ledger(read(args.packet), read(args.bindings), args.complete)
        if args.load:
            ledger.restore(read(args.load))
        if args.events:
            events = read(args.events)
            require(isinstance(events, list), 'expected events array')
            for event in events:
                ledger.apply(event)
        if args.save:
            with args.save.open('x') as stream:
                json.dump(ledger.checkpoint(), stream)
        print(json.dumps(ledger.status(), sort_keys=True))
    except (OSError, TypeError, KeyError, ValueError) as error:
        parser.error(str(error))
