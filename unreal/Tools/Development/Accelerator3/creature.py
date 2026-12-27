"""Private Blender builds, content-addressed cache, cost report and A2 preparation."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from PIL import Image

TOOLS = Path(__file__).resolve().parents[2]
WORKER = TOOLS / 'Creatures' / 'CreatureAccelerator' / 'stage.py'
PREPARE = TOOLS / 'Development' / 'Accelerator2' / 'prepare_import.py'
sys.path.insert(0, str(TOOLS / 'TextureReview'))
import texture


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def needed(root, name):
    path = (root / name).resolve(strict=True)
    if not path.is_file() or not path.is_relative_to(root):
        raise ValueError(f'expected local file {name}')
    return path


def full_chain(width, height, block, size):
    """Bytes including 1x1 assuming square compression blocks, no alignment."""
    total = 0
    while True:
        total += ((width+block-1)//block) * ((height+block-1)//block) * size
        if width == height == 1:
            return total
        width, height = max(1, width//2), max(1, height//2)


def inventory(stage):
    return {p.name: digest(p) for p in sorted(stage.iterdir()) if p.is_file()
            and p.name != 'cache.json'}


def check_dependencies(stage, root, files):
    supplied = {needed(root, f) for f in files}
    discovered = json.loads((stage / 'stage.json').read_text())['dependencies']
    missing = sorted(str(p) for p in map(Path, discovered) if p not in supplied)
    if missing:
        raise ValueError(f'pack resources or add undeclared dependencies: {missing}')


def compile_stage(root, job, cache, blender):
    # Explicit immutable inputs. Hash dependencies on hits too, including the worker.
    if not isinstance(job['dependencies'], list):
        raise ValueError('dependencies must be a list')
    if Path(job['scene']).suffix.lower() != '.blend' or Path(job['config']).suffix.lower() != '.json':
        raise ValueError('scene must be .blend and config must be .json')
    files = [job['scene'], job['config'], *job['dependencies']]
    fingerprints = {f: digest(needed(root, f)) for f in files}
    engine = subprocess.check_output([blender, '--version'], text=True).splitlines()[0]
    dep = dict(root=str(root), scene=job['scene'], config=job['config'], inputs=fingerprints, worker=digest(WORKER),
               quality=digest(WORKER.with_name('quality.py')), blender=engine,
               runner=digest(Path(__file__)))
    key = hashlib.sha256(json.dumps(dep, sort_keys=True).encode()).hexdigest()
    final = cache / key
    if final.exists():
        record = json.loads((final / 'cache.json').read_text())
        if record['dependencies'] != dep or record['outputs'] != inventory(final):
            raise ValueError('cache drift, preserve evidence and choose a clean cache')
        check_dependencies(final, root, files)
        return final, True
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as temp:
        stage = Path(temp) / 'build'
        subprocess.run([blender, '-b', '--factory-startup', '--disable-autoexec',
                        str(needed(root, job['scene'])), '--python-exit-code', '1',
                        '--python', str(WORKER), '--', str(needed(root, job['config'])),
                        str(stage)], check=True, stdout=sys.stderr)
        if not (stage / 'stage.json').is_file():
            raise ValueError('missing stage report')
        check_dependencies(stage, root, files)
        if any(digest(needed(root, f)) != h for f, h in fingerprints.items()):
            raise ValueError('input changed during build')
        record = dict(dependencies=dep, outputs=inventory(stage))
        (stage / 'cache.json').write_text(json.dumps(record, indent=2))
        stage.rename(final)
    return final, False


def review(stage, job):
    data = json.loads((stage / 'stage.json').read_text())
    report = dict(atlases={}, levels=[], errors=[], height=data['height'],
                  skeleton=data['skeleton'], clips=data['clips'], skeletalReview=[])
    groups = defaultdict(list)
    entries = []
    levels = set()
    for name, part in data['parts'].items():
        levels.add(len(part['lods']))
        for i, lod in enumerate(part['lods']):
            path = needed(stage, lod['file'])
            fingerprint = digest(path)
            groups[fingerprint].append(path.name)
            report['skeletalReview'].append(dict(part=name, level=i, file=path.name,
                                                  sha256=fingerprint, materials=part['materials']))
            if i == len(report['levels']):
                report['levels'].append(dict(triangles=0, sections=0, bones=set()))
            row = report['levels'][i]
            row['triangles'] += lod['triangles']
            row['sections'] += lod['sections']
            row['bones'].update(lod['weighted_bones'])
        for file in part['maps']:
            path = needed(stage, file)
            groups[digest(path)].append(file)
            suffix = path.stem.split('_')[-1]
            role = {'Diffuse': 'color', 'Roughness': 'mask', 'Normal': 'normal'}[suffix]
            with Image.open(path) as image:
                size = image.size
            # Keep rights data out of the public repository and generated binaries.
            entry = dict(job['provenance'], file=file, width=job['atlas'][name],
                         height=job['atlas'][name], role=role,
                         space='sRGB' if role == 'color' else 'linear', tileable=False)
            texture.validate_fields(entry)
            result = texture.inspect_data(stage, entry)
            report['errors'].extend(f'{file}: {m}' for m in result['errors'])
            report['atlases'][file] = dict(size=size, metrics=result['metrics'], warnings=result['warnings'],
                                            rgba8=full_chain(*size, 1, 4),
                                            bc16=full_chain(*size, 4, 16))
            entries.append(dict(name=path.stem, source=file, kind=role,
                                flip_green=role == 'normal' and job['flipGreen']))
    if len(levels) != 1:
        report['errors'].append('unequal LOD counts')
    for i, row in enumerate(report['levels']):
        row['bones'] = len(row['bones'])
        for metric in ('triangles', 'sections', 'bones'):
            if row[metric] > job['limits'][metric][i]:
                report['errors'].append(f'LOD{i} {metric} over budget')
    report['duplicates'] = [items for items in groups.values() if len(items) > 1]
    report['bc16'] = sum(row['bc16'] for row in report['atlases'].values())
    if report['bc16'] > job['limits']['bytes']:
        report['errors'].append('estimated texture budget exceeded')
    return report, entries


def run(args):
    started = time.perf_counter()
    root = args.job.resolve().parent
    job = json.loads(args.job.read_text(encoding='utf-8'), object_pairs_hook=texture.unique)
    limits = job['limits']
    for metric in ('triangles', 'sections', 'bones'):
        values = limits[metric]
        if not isinstance(values, list) or not values or any(type(n) is not int or n < 0 for n in values):
            raise ValueError(f'expected nonnegative integer limits for {metric}')
    if type(limits['bytes']) is not int or limits['bytes'] < 0:
        raise ValueError('expected nonnegative integer byte budget')
    if type(job['flipGreen']) is not bool:
        raise ValueError('declare flipGreen explicitly')
    if args.out.exists():
        raise ValueError('choose a new output path')
    stage, hit = compile_stage(root, job, args.cache.resolve(), args.blender)
    report, entries = review(stage, job)
    report.update(cacheHit=hit, stage=str(stage), seconds=time.perf_counter()-started)
    args.out.mkdir(parents=True)
    (args.out / 'report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(dict(hit=hit, seconds=report['seconds'], errors=report['errors'])))
    if report['errors']:
        return 1
    if args.prepare:
        listing = args.out / 'textures.json'
        listing.write_text(json.dumps(entries, indent=2))
        subprocess.run([sys.executable, PREPARE, '--list', listing, '--source-root', stage,
                        '--batch', job['batch'], '--out', args.out/'plan.json'],
                       check=True, stdout=sys.stderr)
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job', type=Path)
    parser.add_argument('--cache', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--prepare', action='store_true')
    parser.add_argument('--blender', default='blender')
    args = parser.parse_args()
    try:
        sys.exit(run(args))
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.CalledProcessError) as e:
        parser.error(str(e))
