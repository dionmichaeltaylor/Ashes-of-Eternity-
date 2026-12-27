"""Sweep declared overlapping layer lifetimes against existing renderer pool sizes."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from validate import read

FAMILIES = {'Fire', 'Blood', 'Earth', 'Lightning', 'Celestial'}
STAGES = {'anticipation':'Gather', 'charge':'Gather', 'cast':'Release',
          'travel':'Travel', 'impact':'Impact', 'linger':'Impact', 'reaction':'Impact'}


def limits(root):
    header = (root/'AOEFxSubsystem.h').read_text(encoding='utf-8')
    source = (root/'AOEFxSubsystem.cpp').read_text(encoding='utf-8')
    body = header.split('enum class EAOEFxKind', 1)[1].split('};', 1)[0]
    kinds = re.findall(r'^\s*(\w+),\s*$', body, re.M)
    values = re.search(r'MaxParticles\[\]\s*=\s*\{([\d,\s]+)\}', source)
    if not values or not kinds:
        raise ValueError('pool source format changed')
    numbers = [int(n) for n in values[1].split(',') if n.strip()]
    result = dict(zip(kinds, numbers, strict=True))
    for key in ('Pieces', 'Strokes', 'Lights'):
        match = re.search(r'Max'+key+r'\s*=\s*(\d+);', source)
        if not match:
            raise ValueError(f'missing {key} limit')
        result[key] = int(match[1])
    return result


def natural(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f'expected integer >= {minimum}')
    return value


def sweep(data, caps, reduced, gore):
    if not isinstance(data['layers'], list) or not data['layers']:
        raise ValueError('expected layers')
    timeline = defaultdict(Counter)
    eligible, families = set(), set()
    hooks = defaultdict(set)
    for layer in data['layers']:
        family = layer['family']
        if family not in FAMILIES:
            raise ValueError('unknown family')
        families.add(family)
        hook = STAGES[layer['stage']]
        start = natural(layer['startMs'])
        end = start + natural(layer['lifetimeMs'], 1)
        copies = natural(layer['copies'], 1)
        flags = [layer[key] for key in ('flash','gore','warning')]
        if not all(type(v) is bool for v in flags):
            raise ValueError('expected booleans')
        if not layer['cost'] or not set(layer['cost']) <= caps.keys():
            raise ValueError('unknown or empty pool request')
        costs = {k:natural(v, 1)*copies for k, v in layer['cost'].items()}
        if family == 'Blood' and layer['medium'] not in ('liquid', 'silhouette', 'audio'):
            raise ValueError('blood study requires liquid or an accessible cue')
        if reduced and layer['flash'] or not gore and layer['gore']:
            continue
        if layer['warning'] and hook == 'Gather' and layer['medium'] != 'audio':
            eligible.add(family)
        hooks[family].add(hook)
        timeline[start].update(costs)
        timeline[end].subtract(costs)
    errors = [f'{f}: missing visible anticipation' for f in sorted(families-eligible)]
    active, peaks = Counter(), {}
    for ms in sorted(timeline):
        active.update(timeline[ms])
        for key, value in active.items():
            if value > peaks.get(key, {}).get('count', 0):
                peaks[key] = dict(count=value, atMs=ms)
    for key, peak in sorted(peaks.items()):
        if peak['count'] > caps[key]:
            errors.append(f"{key} {peak['count']} exceeds {caps[key]} at {peak['atMs']}ms")
    return dict(reducedFlash=reduced, allowGore=gore, peaks=peaks, errors=errors,
                dispatch={f:sorted(values) for f, values in hooks.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study', type=Path)
    parser.add_argument('--fx', type=Path, default=Path(__file__).resolve().parents[2] /
                        'Source' / 'AshesOfEternity' / 'FX')
    args = parser.parse_args()
    try:
        engine = limits(args.fx)
        study = read(args.study)
        reports = [sweep(study, engine, reduced, gore)
                   for reduced in (False, True) for gore in (False, True)]
        print(json.dumps(reports, sort_keys=True, indent=2))
        raise SystemExit(int(any(r['errors'] for r in reports)))
    except (ValueError, KeyError, TypeError, IndexError, OSError) as error:
        parser.error(str(error))
