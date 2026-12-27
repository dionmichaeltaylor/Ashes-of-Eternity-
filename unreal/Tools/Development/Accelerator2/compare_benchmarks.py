"""Compare explicitly selected matching benchmark runs. No performance claims on missing data."""
import argparse,csv,json,math,statistics
from pathlib import Path
def read(p):
    with p.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def values(rows,key):
    result=[]
    for row in rows:
        try:v=float(row[key])
        except (KeyError,ValueError,TypeError):continue
        if math.isfinite(v):result.append(v)
    return result
def metric(a,b):
    x=statistics.median(a) if a else None;y=statistics.median(b) if b else None
    return {"before_median":x,"after_median":y,"before_n":len(a),"after_n":len(b),"reduction_pct":100*(x-y)/x if x is not None and x>0 and y is not None else None,"three_samples_each":len(a)>=3 and len(b)>=3}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("kind",choices=["development","runtime"])
    p.add_argument("--before",required=True,type=Path);p.add_argument("--after",required=True,type=Path)
    p.add_argument("--before-label",required=True);p.add_argument("--after-label",required=True)
    p.add_argument("--out",type=Path)
    a=p.parse_args(); before=read(a.before);after=read(a.after)
    key="Phase" if a.kind=="development" else "Label"
    before=[r for r in before if r.get(key)==a.before_label];after=[r for r in after if r.get(key)==a.after_label]
    if a.kind=="development":
        before=[r for r in before if r.get("ExitCode")=="0"];after=[r for r in after if r.get("ExitCode")=="0"]
        cols=["Seconds"]
    else:
        def settings(rows):return {tuple(r.get(x) for x in ("Width","Height","ScreenPercentage","Editor")) for r in rows}
        if not before or not after or len(settings(before))!=1 or settings(before)!=settings(after):p.error("Runtime settings missing or inconsistent")
        cols=["AvgMs","P95Ms","P99Ms","WorstMs","GameMs","RenderMs","GpuMs","MemoryMB","MissedBudgetPercent"]
    result={"kind":a.kind,"before_label":a.before_label,"after_label":a.after_label,"metrics":{k:metric(values(before,k),values(after,k)) for k in cols},"warning":"Confirm identical machine, scene/task, cache state, settings and workload; unsuccessful development samples excluded. P99 is not 1% low."}
    text=json.dumps(result,indent=2)
    if a.out:
        a.out.parent.mkdir(parents=True,exist_ok=True)
        with a.out.open("x",encoding="utf-8") as f:f.write(text+"\n")
    print(text)
if __name__=="__main__":main()
