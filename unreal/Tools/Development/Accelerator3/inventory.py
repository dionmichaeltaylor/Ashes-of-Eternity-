"""Check an Accelerator2 asset registry export against a local creature build."""
import argparse
import json
from pathlib import Path
import re

from creature import digest, needed


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def verify(report_folder, registry, imported):
    report = load(report_folder/'report.json')
    plan = load(report_folder/'plan.json')
    if report['errors'] or plan['version'] != 2:
        raise ValueError('blocked report or wrong plan version')
    batch = plan['batch']
    if not re.fullmatch('[A-Za-z][A-Za-z0-9_]*', batch):
        raise ValueError('invalid batch')
    destination = '/Game/AOE_Staging/' + batch
    scope = registry['scope'].rstrip('/')
    if scope not in ('/Game', '/Game/AOE_Staging', destination):
        raise ValueError('registry does not cover staging batch')
    if not imported and scope == destination:
        raise ValueError('preflight requires a parent scope')
    cache = Path(report['stage']).resolve(strict=True)
    expected = {}
    files = set()
    for entry in plan['entries']:
        source = Path(entry['source']).resolve(strict=True)
        if (source.parent != cache or source.name not in report['atlases'] or
                entry['name'] != source.stem or digest(source) != entry['sha256']):
            raise ValueError('texture inventory mismatch')
        files.add(source.name)
        expected[destination+'/'+entry['name']] = 'Texture2D'
    if files != set(report['atlases']):
        raise ValueError('incomplete texture plan')
    for item in report['skeletalReview']:
        source = needed(cache, item['file'])
        if digest(source) != item['sha256']:
            raise ValueError('changed FBX')
        if item['level'] == 0:
            expected[destination+'/SK_'+item['part']] = 'SkeletalMesh'
    if len(expected) != len(files) + sum(r['level'] == 0 for r in report['skeletalReview']):
        raise ValueError('staging name collision')
    errors, extra = [], []
    found = set()
    for asset in registry['assets']:
        path = asset['package']
        if not path.casefold().startswith(destination.casefold()+'/'):
            continue
        if not imported:
            errors.append('occupied batch: '+path)
            continue
        if path in expected:
            observed = asset['class'].split('.')[-1]
            if observed != expected[path]:
                errors.append('wrong class: '+path)
            if asset['name'] != path.rsplit('/', 1)[1]:
                errors.append('unexpected asset name: '+path)
            found.add(path)
        else:
            extra.append(path)
        for ref in asset['referencers']:
            if not ref.startswith(destination+'/'):
                errors.append(f'external referencer: {ref} -> {path}')
    if imported:
        errors.extend('missing: '+path for path in sorted(expected.keys()-found))
    return dict(destination=destination, expected=expected, inspectExtra=sorted(extra),
                errors=sorted(errors), imported=imported)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('inventory', type=Path)
    parser.add_argument('--imported', action='store_true')
    args = parser.parse_args()
    try:
        result = verify(args.folder, load(args.inventory), args.imported)
        print(json.dumps(result, indent=2))
        raise SystemExit(int(bool(result['errors'])))
    except (OSError, TypeError, KeyError, ValueError) as error:
        parser.error(str(error))
