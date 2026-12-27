"""Checks on authored UV and bind data. Independent of bpy for unit testing."""
from collections import defaultdict
import json
from math import isfinite, sqrt
from pathlib import Path


def read_job(path):
    """Reject ambiguous keys and values that would bypass comparisons."""
    def fields(pairs):
        mapping = dict(pairs)
        if len(mapping) != len(pairs):
            raise ValueError('duplicate job key')
        return mapping

    def finite(token):
        value = float(token)
        if not isfinite(value):
            raise ValueError('nonfinite job number')
        return value

    data = json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=fields,
                      parse_constant=finite, parse_float=finite)
    if not isinstance(data, dict):
        raise ValueError('expected job object')
    return data


def overlap(a, b):
    # Separating axis test. Contact on a seam alone is fine.
    for tri in (a, b):
        for i, (x, y) in enumerate(tri):
            u, v = tri[i-1]
            nx, ny = y-v, u-x
            p = [nx*(s-x)+ny*(t-y) for s, t in a]
            q = [nx*(s-x)+ny*(t-y) for s, t in b]
            if min(max(p), max(q))-max(min(p), min(q)) <= 1.2e-7 * sqrt(nx*nx + ny*ny):
                return False
    return True


def check_uv(triangles):
    """Triangles in [0,1]. Report first collision. Cell count follows input size."""
    size = max(1, min(256, int(sqrt(len(triangles)))))
    grid = defaultdict(list)
    coverage = 0.
    for i, tri in enumerate(triangles):
        (x, y), (s, t), (u, v) = tri
        coverage += abs((s-x)*(v-y)-(t-y)*(u-x))/2
        checked = set()
        for col in range(int(min(x, s, u)*size), int(max(x, s, u)*size)+1):
            for row in range(int(min(y, t, v)*size), int(max(y, t, v)*size)+1):
                cell = grid[col, row]
                for j in cell:
                    if j not in checked and overlap(triangles[j], tri):
                        raise ValueError(f'UV area overlap, triangles {j} and {i}')
                    checked.add(j)
                cell.append(i)
    return coverage


def bind_contract(reference, candidate, extensions):
    """Explicit extensions are permitted only outside the locked hierarchy."""
    if set(candidate) != set(reference) | set(extensions) or set(reference) & set(extensions):
        raise ValueError('unexpected or missing bones')
    for name, row in reference.items():
        actual = candidate[name]
        if row['parent'] != actual['parent'] or row['deform'] != actual['deform']:
            raise ValueError('incompatible hierarchy ' + name)
        if 'connected' in row and row['connected'] is not actual.get('connected'):
            raise ValueError('changed connection mode ' + name)
        if 'length' in row and ('length' not in actual or not
                abs(row['length']-actual['length']) <= 1e-5):
            raise ValueError('changed rest length ' + name)
        if len(row['rest']) != 16 or len(actual['rest']) != 16 or any(
                not abs(a-b) <= 1e-5 for a, b in zip(row['rest'], actual['rest'])):
            raise ValueError('changed rest transform ' + name)
    for name, parent in extensions.items():
        if candidate[name]['parent'] != parent:
            raise ValueError('wrong extension parent ' + name)
