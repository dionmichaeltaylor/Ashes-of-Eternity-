"""Review one 8-bit PNG against a local sidecar. No approval decisions."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate metadata key")
    return result


def metadata(path):
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    return validate_fields(data)


def validate_fields(data):
    strings = {"file", "creator", "source", "license", "evidence", "space", "role"}
    fields = strings | {"width", "height", "tileable"}
    if not isinstance(data, dict) or set(data) != fields:
        raise ValueError("expected exactly " + ", ".join(sorted(fields)))
    for field in sorted(strings):
        value = data[field]
        if not isinstance(value, str) or value.strip().lower() in {
            "", "unknown", "pending", "tbd", "n/a", "none"
        }:
            raise ValueError(f"missing or incomplete {field}")
    for field in ("width", "height"):
        if type(data[field]) is not int or data[field] <= 0:
            raise ValueError(f"invalid {field}")
    if type(data["tileable"]) is not bool:
        raise ValueError("tileable must be boolean")
    if data["role"] not in ("color", "mask", "normal"):
        raise ValueError("unknown role")
    return data


def review(data, pixels, info):
    errors = []
    metrics = {}
    height, width, channels = pixels.shape
    warnings = []
    if width & (width-1) or height & (height-1):
        warnings.append("non-power-of-two source: check mip generation and streaming in editor")
    role = data["role"]
    if (width, height) != (data["width"], data["height"]):
        errors.append(f"actual dimensions {width}x{height} differ from declaration")
    expected = "sRGB" if role == "color" else "linear"
    if data["space"] != expected:
        errors.append(f"{role} requires {expected} sampling in this profile")
    if role != "color" and "srgb" in info:
        errors.append("linear data carries an sRGB tag")
    if role != "color" and "gamma" in info and info["gamma"] != 1:
        errors.append("linear data carries a non-unit gamma")
    if "icc_profile" in info:
        errors.append("embedded ICC profile requires manual review")
    if data["tileable"]:
        if min(width, height) < 2:
            errors.append("tile review requires at least 2x2")
        else:
            for axis, edges in (("x", (pixels[:, 0], pixels[:, -1])),
                                ("y", (pixels[0], pixels[-1]))):
                delta = np.abs(edges[0].astype(np.int16) - edges[1])
                worst = float(delta.mean(axis=0).max()) / 255
                metrics[axis + "_max_channel_mean"] = round(worst, 6)
                metrics[axis + "_peak"] = int(delta.max()) / 255
                if worst > 0.08:
                    errors.append(f"{axis} edge mismatch above 0.08")
    if role == "normal":
        if channels < 3:
            errors.append("normal requires RGB components")
        else:
            bad = 0
            for start in range(0, height, 128):
                xyz = pixels[start:start + 128, :, :3].astype(np.float32) / 127.5 - 1
                length = np.linalg.norm(xyz, axis=2)
                bad += int(np.count_nonzero((np.abs(length - 1) > 0.1) |
                                            (xyz[:, :, 2] < -0.01)))
            metrics["suspect_normals"] = bad
            if bad:
                errors.append("suspect tangent normals")
    return {"errors": errors, "metrics": metrics, "warnings": warnings}


def inspect(sidecar):
    data = metadata(sidecar)
    return inspect_data(sidecar.resolve().parent, data)


def inspect_data(root, data):
    name = data["file"]
    path = root / name
    if Path(name).name != name or path.resolve().parent != root or not path.is_file():
        raise ValueError("expected a sibling file")
    with path.open("rb") as stream:
        header = stream.read(26)
        if (header[:8] != b"\x89PNG\r\n\x1a\n" or len(header) != 26
                or header[24] != 8 or header[25] not in (0, 2, 6)):
            raise ValueError("expected 8-bit L, RGB or RGBA PNG")
        stream.seek(0)
        with Image.open(stream, formats=["PNG"]) as image:
            if image.is_animated or max(image.size) > 8192:
                raise ValueError("expected static PNG up to 8192 per side")
            image.load()
            if "transparency" in image.info:
                raise ValueError("use explicit alpha instead of tRNS")
            pixels = np.asarray(image).reshape(image.height, image.width, -1)
            return review(data, pixels, image.info)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sidecar", type=Path)
    args = parser.parse_args()
    try:
        result = inspect(args.sidecar)
    except (OSError, ValueError, SyntaxError, RuntimeError, RecursionError,
            Image.DecompressionBombError) as error:
        print(json.dumps({"input_error": str(error)}), file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return int(bool(result["errors"]))


if __name__ == "__main__":
    sys.exit(main())
