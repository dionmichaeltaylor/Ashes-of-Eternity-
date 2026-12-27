"""Measure registered silhouette masks. No fitting, rescaling or pass threshold."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

COLUMNS = ('concept', 'current', 'r2', 'candidate')


def mask(path):
    with Image.open(path) as image:
        if image.mode == 'RGBA':
            image = image.getchannel('A')
        if image.mode != 'L':
            raise ValueError('use an explicit grayscale mask or an RGBA cutout')
        pixels = np.asarray(image) >= 128
    if not pixels.any() or pixels.all():
        raise ValueError(f'missing foreground or background in {path.name}')
    return pixels


def region(reference, sample):
    union = np.count_nonzero(reference | sample)
    expected = np.count_nonzero(reference)
    # Compare both outer edges even when widths agree but a limb is displaced.
    common = np.any(reference, axis=1) & np.any(sample, axis=1)
    edges = []
    for direction in (1, -1):
        a = np.argmax(reference[common, ::direction], axis=1)
        b = np.argmax(sample[common, ::direction], axis=1)
        edges.extend(np.abs(a-b).tolist())
    return dict(iou=float(np.count_nonzero(reference & sample) / union) if union else None,
                missingPixels=int(np.count_nonzero(reference & ~sample)),
                excessPixels=int(np.count_nonzero(sample & ~reference)),
                referencePixels=int(expected),
                meanEdgeOffsetPx=float(np.mean(edges)) if edges else None,
                maxEdgeOffsetPx=max(edges) if edges else None,
                sharedRows=int(np.sum(common)))


def measure(path):
    spec = json.loads(path.read_text(encoding='utf-8'))
    result = {}
    for view in spec['views']:
        files = [(path.parent / view[key]).resolve(strict=True) for key in COLUMNS]
        if len(set(files)) != 4:
            raise ValueError('four distinct evidence files required')
        ref, *samples = [mask(p) for p in files]
        h, w = ref.shape
        if any(s.shape != ref.shape for s in samples):
            raise ValueError('use matching registered canvases')
        if view['id'] in result:
            raise ValueError('duplicate view')
        boxes = dict(view['regions'])
        boxes['full'] = [0, 0, w, h]
        report = {}
        for name, (x, y, right, bottom) in boxes.items():
            if not (0 <= x < right <= w and 0 <= y < bottom <= h):
                raise ValueError(f'bad box {name}')
            sl = np.s_[y:bottom, x:right]
            report[name] = {key:region(ref[sl], sample[sl])
                            for key, sample in zip(COLUMNS[1:], samples)}
        result[view['id']] = report
    if not result:
        raise ValueError('expected registered views')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('spec', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(measure(args.spec), sort_keys=True, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
