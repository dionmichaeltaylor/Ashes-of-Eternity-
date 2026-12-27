"""Optional Pillow matched screenshot pixel comparison; NOT an art quality verdict."""
import argparse,json
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
def main():
    p=argparse.ArgumentParser()
    p.add_argument("before",type=Path);p.add_argument("after",type=Path);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args();x=Image.open(a.before).convert("RGB");y=Image.open(a.after).convert("RGB")
    if x.size!=y.size:p.error("Identical image dimensions required")
    a.out.mkdir(parents=True,exist_ok=True)
    if any(a.out.iterdir()):p.error("Use empty comparison directory")
    d=ImageChops.difference(x,y);stat=ImageStat.Stat(d)
    result={"dimensions":x.size,"mean_absolute_channel_difference":sum(stat.mean)/3,"warning":"Only pixel difference; camera, time, lighting and render settings must match. Human approval required."}
    d.save(a.out/"difference.png")
    sheet=Image.new("RGB",(x.width*2,x.height));sheet.paste(x,(0,0));sheet.paste(y,(x.width,0));sheet.save(a.out/"side_by_side.png")
    (a.out/"report.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
