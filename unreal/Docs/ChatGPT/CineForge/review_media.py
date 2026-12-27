"""Technical review evidence: contact sheet + black/freeze flags, not aesthetic approval."""
import argparse,pathlib,json,re,subprocess
import cineforge as c

def inspect(media,out):
    media=pathlib.Path(media).resolve();out=pathlib.Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    sheet=out/'contact.jpg';report=out/'technical_review.json'
    if sheet.exists() or report.exists(): raise ValueError('Choose a new review folder')
    info=c.probe(media);v=next(x for x in info['streams'] if x['codec_type']=='video');n=int(v['nb_read_frames']);fps=float(c.Fraction(v['avg_frame_rate']));duration=n/fps
    points=sorted(set(round((n-1)*i/8) for i in range(9)))
    expression='+'.join(f'eq(n,{i})' for i in points)
    c.run(['ffmpeg','-v','error','-i',media,'-vf',f"select='{expression}',scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2,tile=3x3",'-frames:v',1,sheet])
    p=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(media),'-vf','blackdetect=d=0.25:pix_th=0.10,freezedetect=n=-60dB:d=0.5','-an','-f','null','-'],capture_output=True,text=True)
    if p.returncode:raise ValueError('Review decode failed: '+p.stderr[-1000:])
    flags=[line.strip() for line in p.stderr.splitlines() if ('black_start:' in line or 'freeze_start:' in line or 'freeze_duration:' in line or 'freeze_end:' in line)]
    data={'source_sha256':c.digest(media),'frames':n,'fps':fps,'duration_seconds':duration,'contact_frames':points,'flags':flags,'interpretation':'Warnings only. Intentional darkness or stillness may be valid. Review full playback for temporal artifacts, anatomy, acting, continuity, framing and rights. No artistic approval granted.'}
    report.write_text(json.dumps(data,indent=2)+'\n');return data
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('media');p.add_argument('output_folder');a=p.parse_args();print(json.dumps(inspect(a.media,a.output_folder),indent=2))
