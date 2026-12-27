"""Check repeated native 1080p AOEBenchmark runs against frame budget."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median

COLUMNS = ('AvgMs','P95Ms','P99Ms','WorstMs','GameMs','RenderMs','GpuMs',
           'MemoryMB','MissedBudgetPercent')
BUDGET = 1000/60


def summarize(rows, label, runs):
    samples = [row for row in rows if row['Label'] == label]
    if len(samples) < runs:
        raise ValueError(f'{label}: expected at least {runs} runs')
    times = set()
    numeric = []
    for row in samples:
        if [row[k] for k in ('Editor','Width','Height','ScreenPercentage')] != ['no','1920','1080','100']:
            raise ValueError(f'{label}: require standalone native 1080p samples')
        if not row['Date'] or row['Date'] in times or int(row['Frames']) < 1:
            raise ValueError(f'{label}: empty or duplicate sample')
        times.add(row['Date'])
        sample = {k:float(row[k]) for k in COLUMNS}
        if not all(math.isfinite(v) and v >= 0 for v in sample.values()):
            raise ValueError('invalid benchmark number')
        if not (0 < sample['P95Ms'] <= sample['P99Ms'] <= sample['WorstMs']
                and 0 < sample['AvgMs'] <= sample['WorstMs']
                and sample['MissedBudgetPercent'] <= 100):
            raise ValueError('invalid benchmark statistics')
        if sample['MissedBudgetPercent'] and sample['WorstMs'] + .005 < BUDGET:
            raise ValueError('budget misses contradict recorded worst frame')
        numeric.append(sample)
    metrics = {k:median(row[k] for row in numeric) for k in COLUMNS}
    flags = []
    if any(not r['GpuMs'] for r in numeric):
        flags.append('GPU timing unavailable on at least one run')
    if any(r['MissedBudgetPercent'] > 0 or r['WorstMs'] > BUDGET + .005 for r in numeric):
        flags.append('frame budget misses observed')
    if any(r['P99Ms'] > BUDGET + .005 for r in numeric):
        flags.append('P99 exceeded budget')
    return dict(runs=len(samples), medians=metrics, flags=flags,
                worstMs=max(r['WorstMs'] for r in numeric))


def compare(path, before, after, runs):
    if before == after or runs < 1:
        raise ValueError('use distinct labels and positive repeat count')
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    a, b = [summarize(rows, label, runs) for label in (before, after)]
    return dict(baseline=a, candidate=b, budgetMs=BUDGET,
                medianDelta={k:round(b['medians'][k]-a['medians'][k],4) for k in COLUMNS})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    parser.add_argument('baseline')
    parser.add_argument('candidate')
    parser.add_argument('--runs', type=int, default=3)
    args = parser.parse_args()
    try:
        result = compare(args.csv, args.baseline, args.candidate, args.runs)
        print(json.dumps(result, indent=2))
        raise SystemExit(int(bool(result['candidate']['flags'])))
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
