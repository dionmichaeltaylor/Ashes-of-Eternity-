"""Tests coordinator/ingest with synthetic PNGs and simulated receipts, not UE."""
import sys,tempfile,pathlib,json,copy,shutil
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import bridge as b,cineforge as c
from PIL import Image

def blocked(fn,substring):
    try:fn()
    except (ValueError,OSError) as e:assert substring.lower() in str(e).lower(),str(e);return
    raise AssertionError('Not blocked: '+substring)
def main():
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td);p=c.load(b.ROOT/'benchmark');p['shots']=p['shots'][:1];s=p['shots'][0];s['out_frame']=3;p['total_frames']=3;p['resolution']=[64,48];p['audio_cues']=[];c.save(root,p)
        binding={'A01':{'map':'/Game/Cinematics/Staging/Test.Test','sequence':'/Game/Cinematics/Sequences/Test.Test','source_revision':'synthetic fixture','performance':'test pattern','stage_reviewed':True}}
        def job(profile='master',draft=False):return b.create_job(root,'A01',profile,binding,draft)
        def simulate(folder):
            spec=b.read(folder/'job.json');f=folder/'frames';f.mkdir();
            for i in range(spec['frames']): Image.new('RGB',tuple(spec['settings']['resolution']),(20+i*40,25,30)).save(f/f'frame.{i:06}.png')
            b.write(folder/'receipt.json',{'renderer':'unreal-mrq','job_id':folder.name,'job_sha256':c.digest(folder/'job.json'),'success':True,'engine_version':'SIMULATED ONLY'})
        p['canon']['vessel']['status']='proposed';c.save(root,p);blocked(job,'Unresolved canon');blocked(lambda:job('preview'),'Unresolved canon');d=job('preview',True);simulate(d);out,tid=b.collect(root,d.name);assert out.exists() and tid is None;print('PASS: unresolved canon cannot master; explicit draft preview never imports')
        p['canon']['vessel']['status']='locked';c.save(root,p)
        binding['A01']['stage_reviewed']=False;blocked(job,'reviewed staging');binding['A01']['stage_reviewed']=True;print('PASS: master requires staging review')
        f=job();simulate(f);(f/'frames'/'frame.000001.png').unlink();blocked(lambda:b.collect(root,f.name),'Missing/extra');print('PASS: missing frame blocks ingest')
        f=job();simulate(f);Image.new('RGB',(32,24)).save(f/'frames'/'frame.000001.png');blocked(lambda:b.collect(root,f.name),'Wrong PNG');print('PASS: wrong dimensions blocked')
        f=job();simulate(f);j=b.read(f/'job.json');j['performance']='changed';b.write(f/'job.json',j);blocked(lambda:b.collect(root,f.name),'Job changed');print('PASS: changed job blocked')
        f=job();simulate(f);p['shots'][0]['picture']='changed';c.save(root,p);blocked(lambda:b.collect(root,f.name),'brief changed');print('PASS: stale shot blocked')
        f=job();simulate(f);r=b.read(f/'receipt.json');r['success']=False;b.write(f/'receipt.json',r);blocked(lambda:b.collect(root,f.name),'did not report success');print('PASS: failed render blocked')
        f=job();simulate(f);out,tid=b.collect(root,f.name);p=c.load(root);t=p['shots'][0]['takes'][0];assert tid=='T001' and t['review']['verdict']=='pending' and not p['shots'][0].get('selected');print('PASS: complete frame sequence encoded and registered pending review')
        blocked(lambda:c.assemble(root,p,root/'final.mp4'),'no selected take');print('PASS: no automatic artistic approval')
if __name__=='__main__':main()
