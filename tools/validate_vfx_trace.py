#!/usr/bin/env python3
"""Compare exact native Magic traces from the approved baseline and selected VFX.

The sole exception is a pre-existing post-storm final RNG value, reproduced by
two executions of the exact 0.3.1 base itself in run 52254416430, job 161593008763.
The earlier paired run 52253508735 saw the same two values across base/candidate.
No new value is accepted; all other fields, all seven other final RNGs, and the
immediate RNG in all eight cases must match exactly. Keep raw trace outputs.
"""
import json
import sys
from pathlib import Path

CASES = {(school, charged) for school in range(4) for charged in (False, True)}
KNOWN_STORM_FINAL_RNG = {462128224, 1548275368}

def read(path):
    rows = {}
    for line in Path(path).read_text().splitlines():
        if not line.startswith("TRACE "):
            raise SystemExit(f"Unexpected trace line: {line}")
        row = json.loads(line[6:])
        if len(row) != 8:
            raise SystemExit("Malformed row")
        key = tuple(row[:2])
        if key in rows:
            raise SystemExit(f"Duplicate cast {key}")
        rows[key] = row
    if set(rows) != CASES:
        raise SystemExit(f"Unexpected cases in {path}: {list(rows)}")
    return rows

def main(paths):
    if len(paths) != 4:
        raise SystemExit("Supply baseline, baseline repeat, candidate, candidate repeat")
    traces = [read(p) for p in paths]
    base = traces[0]
    for key in sorted(CASES):
        rows = [t[key] for t in traces]
        if key == (3, True):
            finals = {int(r[4]) for r in rows}
            if not finals <= KNOWN_STORM_FINAL_RNG:
                raise SystemExit(f"New Stormfall final RNG variation: {sorted(finals)}")
            compare = [r[:4]+r[5:] for r in rows]
            if any(r != compare[0] for r in compare[1:]):
                raise SystemExit(f"Stormfall gameplay field differs: {compare}")
            print("PASS: Stormfall exact launch/initial RNG/damage/HP/velocity; documented final RNG values", sorted(finals))
        elif any(r != base[key] for r in rows[1:]):
            raise SystemExit(f"Non-Stormfall trace mismatch for {key}: {rows}")
        else:
            print("PASS: exact repeated baseline/candidate trace", key)
    print("PASS: 8/8 gameplay and immediate RNG exact; 7/8 complete traces exact; no new Stormfall final RNG variation.")

if __name__ == "__main__":
    main(sys.argv[1:])
