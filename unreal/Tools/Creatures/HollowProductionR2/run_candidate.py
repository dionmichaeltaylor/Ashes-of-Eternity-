"""Run staged sculpt and bake using the same Python/bpy environment as Claude's existing pipeline.
No imports into Unreal. No existing source or work directory is overwritten."""
import argparse,os,subprocess,sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--surf",type=Path,required=True)
    p.add_argument("--size",type=int,choices=(512,1024,2048),default=2048)
    a=p.parse_args()
    out=a.out.resolve(); allowed=(PROJECT/"Saved").resolve()
    if allowed not in out.parents or out.exists():p.error("Choose a NEW directory under unreal/Saved")
    surf=a.surf.resolve(strict=True)
    for n in ("skin.npy","cloth.npy"):
        if not (surf/n).is_file():p.error("Missing "+n)
    out.mkdir(parents=True)
    work=out/"sculpt";work.mkdir()
    env=dict(os.environ,HOLLOW=str(work),SURF=str(surf),AOE_HOLLOW_R2_EXPORT=str(out/"export"))
    stages=[("hollow_body.py",[]),("hollow_bone.py",[]),("hollow_cloth.py",[]),("hollow_game.py",[str(a.size)])]
    for name,args in stages:
        print("R2 stage",name,flush=True)
        subprocess.run([sys.executable,str(HERE/name),*args],env=env,cwd=HERE,check=True)
    from audit_maps import audit
    report=audit(out/"export",a.size)
    (out/"audit.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("Candidate complete; review required",out)
if __name__=="__main__":main()
