"""Generate and recheck a private, skeletal-only staging plan from an A3 build."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

NAMESPACE = '/Game/AOE_SkeletalReview/'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    def unique(pairs):
        data = dict(pairs)
        require(len(data) == len(pairs), 'duplicate JSON field')
        return data

    def finite(token):
        value = float(token)
        require(math.isfinite(value), 'nonfinite number')
        return value

    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique,
                      parse_constant=finite, parse_float=finite)


def local(root, relative):
    name = Path(relative)
    require(not name.is_absolute() and '..' not in name.parts, 'unsafe source name')
    path = (root/name).resolve(strict=True)
    require(root in path.parents and path.is_file(), 'source outside local root')
    return path


def distinct(names):
    require(names and all(isinstance(n, str) and n.strip() and n.casefold() != 'none'
                          for n in names), 'empty or reserved name')
    require(len({n.casefold() for n in names}) == len(names), 'case-insensitive collision')


def hierarchy(parents):
    distinct(list(parents))
    require(list(parents.values()).count(None) == 1, 'one root required')
    resolved = set()
    for bone in parents:
        chain = set()
        while bone is not None and bone not in resolved:
            require(bone in parents and bone not in chain, 'orphan or cycle')
            chain.add(bone)
            bone = parents[bone]
        resolved.update(chain)


def build(report_path, root, cache, batch):
    require(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,31}', batch), 'invalid batch')
    root, cache = root.resolve(strict=True), cache.resolve(strict=True)
    report = read(report_path)
    require(report['errors'] == [], 'blocked build report')
    stage = Path(report['stage']).resolve(strict=True)
    require(stage.parent == cache and re.fullmatch('[a-f0-9]{64}', stage.name),
            'expected a direct child of the selected A3 cache')
    record = read(local(stage, 'cache.json'))
    dep = record['dependencies']
    key = hashlib.sha256(json.dumps(dep, sort_keys=True).encode()).hexdigest()
    require(key == stage.name and Path(dep['root']) == root, 'cache identity mismatch')
    for label in ('scene', 'config'):
        require(dep[label] in dep['inputs'], 'missing build input')
    sources = set()
    for name, expected in dep['inputs'].items():
        path = local(root, name)
        require(digest(path) == expected, f'changed dependency {name}')
        sources.add(path)
    files = record['outputs']
    require(set(files) == {p.name for p in stage.iterdir()} - {'cache.json'},
            'cache contents changed')
    distinct(list(files))
    for name, expected in files.items():
        require(Path(name).name == name and not (stage/name).is_symlink()
                and digest(local(stage, name)) == expected, f'changed output {name}')
    require('stage.json' in files, 'missing worker evidence')
    data = read(stage/'stage.json')
    require(all(Path(p) in sources for p in data['dependencies']), 'untracked dependency')
    bones = data['skeleton']
    hierarchy(bones)
    require(all(type(b['deform']) is bool and len(b['rest']) == 16 and
                all(type(x) in (int,float) for x in b['rest']) for b in data['bind'].values()),
            'invalid bind record')
    require(bones == report['skeleton'] == {n:b['parent'] for n,b in data['bind'].items()},
            'skeleton mismatch')
    require(data['height'] == report['height'] and type(data['height']['sourceCm']) in (int,float)
            and data['height']['sourceCm'] > 0,
            'invalid height evidence')
    dest = NAMESPACE + batch
    entries, expected_rows, names = [], [], []
    distinct(list(data['parts']))
    for part, row in sorted(data['parts'].items()):
        require(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,39}', part), 'invalid part')
        mesh = 'SK_' + part
        names.extend([mesh, mesh+'_Skeleton'])
        require(isinstance(row['materials'], list), 'expected ordered slots')
        distinct(row['materials'])
        require(row['lods'] and all(n in files for n in row['maps']), 'incomplete part')
        lods = []
        previous = None
        for index, level in enumerate(row['lods']):
            filename = f'{part}_LOD{index}.fbx'
            require(level['file'] == filename and filename in files, 'missing or misordered LOD')
            count = level['triangles']
            require(type(count) is int and count > 0 and (previous is None or count < previous),
                    'invalid triangle progression')
            previous = count
            require(level['weighted_bones'] and set(level['weighted_bones']) <= bones.keys() and
                    all(data['bind'][n]['deform'] for n in level['weighted_bones']),
                    'missing or unrecognized deform bone')
            path = stage/filename
            with path.open('rb') as stream:
                require(stream.read(23) == b'Kaydara FBX Binary  \x00\x1a\x00', 'expected binary FBX')
            expected_rows.append(dict(part=part, level=index, file=filename,
                                      sha256=files[filename], materials=row['materials']))
            lods.append(dict(index=index, triangles=count, source=str(path), sha256=files[filename],
                             operation='new_mesh' if index == 0 else 'manual_append'))
        entries.append(dict(name=mesh, package=dest+'/'+mesh, materials=row['materials'], lods=lods))
    distinct(names)
    require({r['file'] for r in expected_rows} == {f for f in files if f.lower().endswith('.fbx')},
            'unaccounted FBX')
    rows = report['skeletalReview']
    require(all(type(r['level']) is int for r in rows) and
            sorted(rows, key=lambda r:(r['part'],r['level'])) == expected_rows,
            'report and FBX inventory differ')
    require(isinstance(report['levels'], list) and len(report['levels']) == len(entries[0]['lods']) and
            all(len(e['lods']) == len(report['levels']) for e in entries), 'inconsistent LOD count')
    return dict(format=1, engine='5.9', batch=batch, destination=dest, stageKey=key,
                reportHash=digest(report_path), hierarchy=bones, height=data['height'],
                animationImport=False, skeletonPolicy='new_per_part', meshes=entries)


def checked(plan, report, root, cache):
    given = read(plan)
    current = build(report, root, cache, given['batch'])
    require(json.dumps(current, sort_keys=True) == json.dumps(given, sort_keys=True),
            'plan differs from independently rebuilt mappings')
    return current


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('source_root', type=Path)
    parser.add_argument('cache', type=Path)
    parser.add_argument('batch')
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    try:
        result = build(args.report, args.source_root, args.cache, args.batch)
        with args.out.open('x', encoding='utf-8') as stream:
            json.dump(result, stream, indent=2, sort_keys=True)
        print(json.dumps(result, indent=2))
        print('Plan SHA256', digest(args.out))
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        parser.error(str(exc))
