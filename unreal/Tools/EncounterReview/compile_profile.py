"""Join a validated packet and a profile into one C++17 fixture factory."""
import argparse
from pathlib import Path
import re

from validate import read, validate


def check(ok, message):
    if not ok:
        raise ValueError(message)


def ident(value, optional=False):
    if value == '' and optional:
        return '""'
    check(isinstance(value, str) and re.fullmatch('[A-Za-z][A-Za-z0-9_]*', value),
          f'invalid id {value!r}')
    return '"' + value + '"'


def group(values):
    return '{' + ', '.join(values) + '}'


def number(value):
    check(not isinstance(value, bool) and 0 <= value <= 1e9, 'invalid number')
    return str(value)


def flag(value):
    check(type(value) is bool, 'expected boolean')
    return 'true' if value else 'false'


def compile_profile(packet, data):
    errors = validate(packet)
    check(not errors, str(errors))
    roles = 'Melee Ranged Charge Caster Summoner Ambush Heavy Elite'.split()
    channels = 'Posture Weapon Direction Ground Audio Charge Projectile Impact Recovery'.split()
    actor = data['actor']
    check(actor['roles'] and all(r in roles for r in actor['roles']), 'unknown role')
    ids = [row['id'] for row in packet['attacks']]
    check(set(ids) == set(data['cues']), 'provide cues for every attack')
    attacks = []
    for row in packet['attacks']:
        cues = []
        warned = False
        end = row['WindUp'] + row['Active'] + row['Recovery']
        for cue in data['cues'][row['id']]:
            kind = cue['channel']
            check(kind in channels and cue['at'] <= end, 'invalid cue')
            if kind not in ('Audio', 'Impact', 'Recovery') and not cue['flashes'] and not cue['gore']:
                warned |= cue['at'] == row['warningStart']
            cues.append(group(['Channel::'+kind, number(cue['at']), ident(cue['asset']),
                               flag(cue['flashes']), flag(cue['gore'])]))
        check(warned, 'provide a non-flashing, gore-independent visual warning at warningStart')
        attacks.append(group([ident(row['id']), ident(row['Motion']),
                              *[number(row[k]) for k in ('MotionHit','WindUp','Active','Recovery')],
                              group(cues)]))
    profile = group([ident(actor['id']), group('Role::'+r for r in actor['roles']),
                     *[ident(actor[k]) for k in ('movement','reaction','stagger','death')],
                     group(ident(n) for n in actor['mutations']), group(attacks)])
    phases = []
    used = set()
    last = 10001
    check(data['phases'] and data['phases'][0]['enterAt'] == 10000, 'full-health phase required')
    for phase in data['phases']:
        hp = phase['enterAt']
        check(type(hp) is int and 0 < hp < last, 'descending integer thresholds required')
        last = hp
        check(phase['id'] not in used and phase['sequence'], 'duplicate or empty phase')
        used.add(phase['id'])
        phases.append(group([ident(phase['id']), str(hp),
                             group(str(ids.index(n)) for n in phase['sequence']),
                             ident(phase['reinforcements'], True), ident(phase['environment'], True)]))
    fields = [ident(data['id']), ident(data['revision']), ident(data['intro'], True),
              ident(data['completion'], True), number(data['arenaRadiusCm']), profile, group(phases)]
    return ('#pragma once\n#include "Encounter.hpp"\nnamespace aoe_review {\n'
            'inline Encounter make_' + data['id'] + '() { return ' + group(fields) + '; }\n}\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet', type=Path)
    parser.add_argument('profile', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        content = compile_profile(read(args.packet), read(args.profile))
        with args.output.open('x', encoding='utf-8') as output:
            output.write(content)
    except (OSError, ValueError, TypeError, KeyError, IndexError) as error:
        parser.error(str(error))
