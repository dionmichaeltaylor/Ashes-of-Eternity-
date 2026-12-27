"""Report display-space luminance and clipping for art-directed sample rectangles."""
import argparse
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from PIL import Image


def summarize(path, boxes):
    with Image.open(path) as image:
        pixels = np.asarray(image.convert("RGBA"))
    h, w, _ = pixels.shape
    readings = {}
    for name, (x, y, right, bottom) in boxes.items():
        if not (0 <= x < right <= w and 0 <= y < bottom <= h):
            raise ValueError(f"invalid rectangle {name}")
        patch = pixels[y:bottom, x:right]
        rgb = patch[patch[..., 3] == 255, :3] / 255.
        if not len(rgb):
            raise ValueError(f"no opaque samples for {name}")
        linear = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055)**2.4)
        luminance = linear @ [.2126, .7152, .0722]
        readings[name] = dict(samples=len(rgb), median=float(np.median(luminance)),
                              p05=float(np.quantile(luminance, .05)),
                              p95=float(np.quantile(luminance, .95)),
                              black=float(np.mean(np.max(rgb, axis=1) == 0)),
                              clipped=float(np.mean(np.max(rgb, axis=1) == 1)))
    pairs = [dict(a=a, b=b, medianDifference=abs(readings[a]["median"]-readings[b]["median"]))
             for a, b in combinations(sorted(boxes), 2)]
    return dict(regions=readings, pairs=pairs)


def report(folder):
    spec = json.loads((folder / "capture.json").read_text())
    outputs = {}
    for view in spec["views"]:
        boxes = view.get("regions", {})
        if not boxes:
            continue
        for frame in view["frames"]:
            for light in spec["lighting"]:
                filename = f"{view['id']}_{frame}_surface_{light['id']}.png"
                if Path(filename).name != filename:
                    raise ValueError("invalid sample name")
                outputs[filename] = summarize(folder / filename, boxes)
    if not outputs:
        raise ValueError("no regions declared in capture views")
    return outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(report(parser.parse_args().folder), sort_keys=True, indent=2))
