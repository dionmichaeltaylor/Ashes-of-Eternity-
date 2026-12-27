#!/usr/bin/env python3
"""CineForge 0.2: private per-shot Unreal job exchange and frame ingest."""
import argparse, json, pathlib, re, shutil, tempfile, uuid, sys
import cineforge as c
ROOT=pathlib.Path(__file__).resolve().parent
ASSET=re.compile(r'^/Game/Cinematics/[A-Za-z0-9_/]+\.[A-Za-z0-9_]+$')
JOB=re.compile(r'^[A-Za-z0-9_-]+$')
PROFILES={'preview':{'resolution':[960,540],'temporal':1,'spatial':1,'warmup':24},'master':{'resolution':[1920,1080],'temporal':4,'spatial':1,'warmup':48}}
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def write(p,obj):
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(obj,indent=2)+'\n',encoding='utf-8');tmp.replace(p)
def need(ok,msg):
    if not ok: raise ValueError(msg)
def asset(v):
    need(isinstance(v,str) and ASSET.fullmatch(v) and v.rsplit('/',1)[1].split('.')[0]==v.split('.')[-1], 'Use an explicit saved /Game/Cinematics/... asset object path')
    return v
def create_job(root,shot_id,profile,bindings,allow_draft=False):
    p=c.load(root);c.validate(p);s=c.shot(p,shot_id)
    need(profile in PROFILES,'Unknown render profile'); b=bindings.get(shot_id,{})
    need(not c.blockers(p,s) or (profile=='preview' and allow_draft),'Unresolved canon: only an explicitly requested draft preview may render')
    need(isinstance(b,dict),'Shot binding must be object')
    for k in ('map','sequence'): asset(b.get(k))
    need('/Staging/' in b['map'],'Render only dedicated cinematic staging maps')
    need('/Sequences/' in b['sequence'],'Render only dedicated cinematic sequences')
    need(bool(str(b.get('source_revision','')).strip()),'Record the actual asset/source revision')
    need(bool(str(b.get('performance','')).strip()),'Record actual staged performance or environment action')
    if profile=='master': need(b.get('stage_reviewed') is True,'Master requires reviewed staging/performance')
    settings=dict(PROFILES[profile]); settings['resolution']=p['resolution'] if profile=='master' else settings['resolution']
    job_id=shot_id+'_'+uuid.uuid4().hex[:12]; folder=root/'jobs'/job_id;folder.mkdir(parents=True)
    spec={'schema':1,'job_id':job_id,'shot_id':shot_id,'signature':c.signature(p,s),'profile':profile,'draft':bool(c.blockers(p,s)),'fps':p['fps'],'frames':s['out_frame']-s['in_frame'],'map':b['map'],'sequence':b['sequence'],'source_revision':b['source_revision'],'performance':b['performance'],'settings':settings,'brief':c.brief(p,s)}
    write(folder/'job.json',spec);return folder

def checked_job(root,job_id):
    need(JOB.fullmatch(job_id),'Bad job ID'); folder=c.safe(root,'jobs/'+job_id);spec=read(folder/'job.json');need(spec['job_id']==job_id,'Job mismatch');return folder,spec

def frames(folder,spec):
    receipt=read(folder/'receipt.json');need(receipt.get('job_id')==spec['job_id'] and receipt.get('success') is True,'Unreal render did not report success')
    need(receipt.get('job_sha256')==c.digest(folder/'job.json'),'Job changed since rendering')
    need(receipt.get('renderer')=='unreal-mrq','Unexpected renderer receipt')
    files=list((folder/'frames').glob('*.png')); nums={}
    for f in files:
        m=re.fullmatch(r'frame\.(\d{6})\.png',f.name);need(m is not None,'Unexpected frame filename: '+f.name); n=int(m[1]);need(n not in nums,'Duplicate frame number');nums[n]=f
    need(set(nums)==set(range(spec['frames'])),'Missing/extra frames: expected exactly 0..'+str(spec['frames']-1))
    # Inspect PNG IHDR dimensions for every frame. FFmpeg subsequently decodes the complete sequence.
    import struct
    for f in nums.values():
        with f.open('rb') as h: header=h.read(24)
        need(len(header)==24 and header[:8]==b'\x89PNG\r\n\x1a\n' and header[12:16]==b'IHDR','Invalid PNG: '+f.name)
        need(list(struct.unpack('>II',header[16:24]))==spec['settings']['resolution'],'Wrong PNG resolution: '+f.name)
    return nums

def collect(root,job_id):
    folder,spec=checked_job(root,job_id);p=c.load(root);s=c.shot(p,spec['shot_id']);need(spec['signature']==c.signature(p,s),'Shot brief changed after queueing; create a new job')
    need(spec['profile'] in PROFILES,'Unknown job profile');need(spec['fps']==p['fps'] and spec['frames']==s['out_frame']-s['in_frame'],'Job timing differs from project');need(spec['settings']['resolution']==(p['resolution'] if spec['profile']=='master' else PROFILES['preview']['resolution']),'Job resolution differs from profile');frames(folder,spec);out=folder/'review.mp4';need(not out.exists(),'Review already exists; no overwrite')
    with tempfile.TemporaryDirectory(dir=folder) as td:
        temp=pathlib.Path(td)/'review.mp4'
        c.run(['ffmpeg','-v','error','-xerror','-framerate',spec['fps'],'-start_number',0,'-i',folder/'frames'/'frame.%06d.png','-frames:v',spec['frames'],'-c:v','libx264','-preset','fast','-crf',18,'-pix_fmt','yuv420p','-movflags','+faststart',temp])
        v=next(x for x in c.probe(temp)['streams'] if x['codec_type']=='video');need(int(v['nb_read_frames'])==spec['frames'],'Wrong encoded frame count');need([v['width'],v['height']]==spec['settings']['resolution'],'Wrong encoded dimensions')
        shutil.copy2(temp,out)
    if spec['profile']=='master':
        need(not spec['draft'] and not c.blockers(p,s),'Draft cannot become a master take')
        tid=c.import_take(root,p,s['id'],out,f"Unreal MRQ job {job_id}; {spec['source_revision']}; {spec['performance']}; receipt SHA {c.digest(folder/'receipt.json')}")
    else: tid=None
    write(folder/'collected.json',{'review_sha256':c.digest(out),'take':tid,'artistic_approval':False,'job_id':job_id});return out,tid

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--project',type=pathlib.Path,default=ROOT);sub=ap.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('queue');a.add_argument('shot');a.add_argument('--profile',choices=PROFILES,default='preview');a.add_argument('--bindings',type=pathlib.Path,required=True);a.add_argument('--draft',action='store_true')
    b=sub.add_parser('collect');b.add_argument('job_id');args=ap.parse_args();root=args.project.resolve()
    if args.cmd=='queue':print(create_job(root,args.shot,args.profile,read(args.bindings),args.draft))
    else:print(collect(root,args.job_id))
if __name__=='__main__':
    try:main()
    except (ValueError, OSError,KeyError,TypeError) as e:print('BLOCKED:',e,file=sys.stderr);sys.exit(2)
