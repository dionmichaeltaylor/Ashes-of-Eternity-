#!/usr/bin/env python3
"""CineForge: local, deterministic shot-production coordinator. No network calls."""
import argparse, hashlib, html, json, os, pathlib, re, shutil, subprocess, sys, tempfile
from datetime import datetime, timezone
from fractions import Fraction
ROOT = pathlib.Path(__file__).resolve().parent
CRITERIA = ('canon','identity','continuity','acting','physics','lighting','composition','artifacts','rights')

def fail(msg): raise ValueError(msg)
def run(args):
    p=subprocess.run([str(x) for x in args],capture_output=True,text=True)
    if p.returncode: fail(f'{args[0]} failed: {p.stderr[-1800:]}')
    return p.stdout

def load(root): return json.loads((root/'project.json').read_text(encoding='utf-8'))
def save(root,p):
    path=root/'project.json'; temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(p,indent=2,ensure_ascii=False)+'\n',encoding='utf-8'); os.replace(temp,path)
def digest(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()
def jsonhash(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def safe(root,rel):
    p=(root/rel).resolve()
    if not p.is_relative_to(root.resolve()): fail('Media must stay within project directory')
    return p

def validate(p):
    ids=set(); end=0; fps=p['fps']
    if not isinstance(fps,int) or fps<=0: fail('Invalid fps')
    for s in p['shots']:
        if not re.fullmatch(r'[A-Z0-9_-]+',s['id']) or s['id'] in ids: fail('Duplicate/invalid shot ID')
        ids.add(s['id'])
        if s['in_frame']!=end or s['out_frame']<=end: fail('Timeline gap/overlap: '+s['id'])
        end=s['out_frame']
        for ref in s['references']:
            if ref not in p['continuity']: fail('Unknown reference '+ref)
        for claim in s['claims']:
            if claim not in p['canon']: fail('Unknown claim '+claim)
        if not s['entry'] or not s['exit']: fail('Missing continuity states')
    if end!=p['total_frames']: fail('Timeline duration mismatch')
    for c in p['audio_cues']:
        if not (0<=c['start_frame']<c['end_frame']<=end): fail('Audio cue outside timeline')
    return end

def shot(p,id):
    for s in p['shots']:
        if s['id']==id:return s
    fail('Unknown shot '+id)

def probe(path):
    return json.loads(run(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',path]))

def technical(p,s,path):
    info=probe(path); v=next((x for x in info['streams'] if x['codec_type']=='video'),None)
    if not v: fail('No video stream')
    n=s['out_frame']-s['in_frame']; errors=[]
    if [v['width'],v['height']]!=p['resolution']: errors.append('resolution mismatch')
    if Fraction(v['avg_frame_rate'])!=p['fps']: errors.append('frame rate mismatch')
    if v.get('nb_read_frames') in (None,'N/A') or int(v['nb_read_frames'])!=n: errors.append('decoded frame count mismatch')
    if v.get('sample_aspect_ratio','1:1') not in ('1:1','N/A'): errors.append('non-square pixels')
    # Decode every frame; this is not a semantic/visual-quality assessment.
    run(['ffmpeg','-v','error','-xerror','-i',path,'-map','0:v:0','-f','null','-'])
    return {'frames':v.get('nb_read_frames'),'resolution':[v['width'],v['height']],'fps':v['avg_frame_rate'],'errors':errors}

def blockers(p,s): return [c for c in s['claims'] if p['canon'][c]['status']!='locked']
def signature(p,s):
    return jsonhash({'shot':{k:v for k,v in s.items() if k not in ('takes','selected')},'references':{r:p['continuity'][r] for r in s['references']},'claims':{c:p['canon'][c] for c in s['claims']},'format':[p['resolution'],p['fps']]})
def audio_signature(p,c): return jsonhash({'cue':{k:v for k,v in c.items() if k!='take'},'fps':p['fps']})
def verify_take(root,p,s,t):
    reasons=blockers(p,s)
    if not t: return reasons+['no selected take']
    if t.get('review',{}).get('verdict')!='pass': reasons.append('no passing human review')
    if t.get('signature')!=signature(p,s): reasons.append('brief/canon changed since import')
    path=safe(root,t['file'])
    if not path.is_file() or digest(path)!=t['sha256']: reasons.append('take missing or altered')
    if t['technical']['errors']: reasons+=t['technical']['errors']
    return reasons

def selected(s): return next((t for t in s.get('takes',[]) if t['id']==s.get('selected')),None)
def import_take(root,p,id,source,provenance):
    s=shot(p,id); source=pathlib.Path(source).resolve()
    if not source.is_file():fail('Input missing')
    tech=technical(p,s,source)
    if tech['errors']: fail('; '.join(tech['errors']))
    h=digest(source); sig=signature(p,s)
    if any(t['sha256']==h and t['signature']==sig for t in s.get('takes',[])):fail('Identical take already registered for this brief')
    tid=f'T{len(s.get("takes",[]))+1:03d}'
    dest=root/'media'/id/(tid+source.suffix.lower());dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():fail('Take file already exists')
    shutil.copy2(source,dest)
    t={'id':tid,'file':dest.relative_to(root).as_posix(),'sha256':h,'signature':sig,'provenance':provenance,'technical':tech,'review':{'verdict':'pending'}}
    s.setdefault('takes',[]).append(t);save(root,p);return tid

def review(root,p,id,tid,reviewfile):
    s=shot(p,id); t=next((x for x in s.get('takes',[]) if x['id']==tid),None)
    if not t:fail('Unknown take')
    r=json.loads(pathlib.Path(reviewfile).read_text(encoding='utf-8'))
    if not r.get('reviewer','').strip() or not r.get('notes','').strip():fail('Reviewer and notes required')
    if set(r.get('checks',{}))!=set(CRITERIA) or any(v not in ('pass','fail') for v in r['checks'].values()):fail('Every criterion must be explicitly pass/fail')
    if r['checks']['rights']=='pass' and not r.get('rights_evidence','').strip():fail('Rights evidence required')
    if t['signature']!=signature(p,s):fail('Take belongs to outdated brief')
    if digest(safe(root,t['file']))!=t['sha256']:fail('Take altered')
    r['verdict']='pass' if all(v=='pass' for v in r['checks'].values()) else 'fail'; r['at']=datetime.now(timezone.utc).isoformat()
    t['review']=r
    if r['verdict']=='pass':
        if blockers(p,s):fail('Canon unresolved: '+', '.join(blockers(p,s)))
        s['selected']=tid
    elif s.get('selected')==tid:s.pop('selected')
    save(root,p);return r['verdict']

def brief(p,s):
    return '\n'.join([f'{s["id"]} | {(s["out_frame"]-s["in_frame"])/p["fps"]:.2f}s | {p["fps"]}fps | {p["resolution"][0]}x{p["resolution"][1]}',f'Purpose: {s["purpose"]}',f'Picture: {s["picture"]}',f'Camera: {s["camera"]}',f'Motion: {s["motion"]}',f'Lighting: {s["light"]}',f'Entry: {s["entry"]}',f'Exit: {s["exit"]}',f'Sound: {s["sound"]}','Continuity references: '+ '; '.join(f'{r}: {p["continuity"][r]}' for r in s['references']),'Constraints: '+p['global_constraints'],'Canon blockers: '+(', '.join(blockers(p,s)) or 'none')])

def reports(root,p):
    out=root/'reports';out.mkdir(exist_ok=True);(out/'briefs').mkdir(exist_ok=True)
    esc=html.escape; rows=[]; ready=0
    for s in p['shots']:
        issues=verify_take(root,p,s,selected(s)); ready+=not issues
        (out/'briefs'/f'{s["id"]}.txt').write_text(brief(p,s)+'\n',encoding='utf-8')
        rows.append(f'<tr><td>{esc(s["id"])}</td><td>{s["in_frame"]/p["fps"]:.0f}–{s["out_frame"]/p["fps"]:.0f}s</td><td>{esc(s["purpose"])}</td><td>{esc(s["camera"])}</td><td>{esc("; ".join(issues) or "Ready")}</td><td><a href="briefs/{s["id"]}.txt">Shot brief</a></td></tr>')
    (out/'index.html').write_text(f'''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>CineForge</title><style>body{{font:16px system-ui;margin:32px;background:#1b1c1e;color:#e7e1d7}}h1{{font:36px Georgia}}table{{border-collapse:collapse;width:100%}}th,td{{padding:12px;text-align:left;border-bottom:1px solid #484645;vertical-align:top}}th{{color:#b8a17d}}a{{color:#cdbb98}}small{{color:#b8b5ac}}@media(max-width:700px){{body{{margin:12px}}td,th{{padding:6px;font-size:12px}}}}</style><h1>CineForge / {esc(p['title'])}</h1><p>{ready}/{len(rows)} shots approved · {p['total_frames']/p['fps']:.0f}s target · {p['fps']} fps</p><small>Private production dashboard. Technical checks do not replace artistic review. Refresh via status command.</small><table><thead><tr><th>Shot</th><th>Time</th><th>Purpose</th><th>Camera</th><th>Gate</th><th>Brief</th></tr></thead><tbody>{''.join(rows)}</tbody></table>''',encoding='utf-8')
    print(f'{ready}/{len(rows)} shots ready; dashboard: {out/"index.html"}')

def audio_import(root,p,id,source,rights,voice,reviewer):
    c=next((c for c in p['audio_cues'] if c['id']==id),None)
    if not c:fail('Unknown cue')
    if not all(x.strip() for x in (rights,voice,reviewer)):fail('Rights, source/profile and reviewer required')
    if c.get('kind')=='narration' and voice!=p['narrator']['profile_label']:fail('Narration must use approved profile label (human attestation)')
    source=pathlib.Path(source).resolve(); h=digest(source)
    if h==p['narrator']['audition_sha256']:fail('Audition is reference only; record final dialogue')
    info=probe(source); a=next((x for x in info['streams'] if x['codec_type']=='audio'),None)
    if not a:fail('No audio stream')
    dur=float(a.get('duration',info['format']['duration']))
    if dur>(c['end_frame']-c['start_frame'])/p['fps']+.001:fail('Cue too long; revise edit, do not time-stretch')
    run(['ffmpeg','-v','error','-xerror','-i',source,'-map','0:a:0','-f','null','-'])
    dest=root/'media'/'audio'/f'{id}_{h[:12]}{source.suffix.lower()}';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
    c['take']={'file':dest.relative_to(root).as_posix(),'sha256':h,'signature':audio_signature(p,c),'rights':rights,'source':voice,'reviewer':reviewer,'duration':dur};save(root,p)

def assemble(root,p,out):
    validate(p); issues=[]
    for s in p['shots']:
        errs=verify_take(root,p,s,selected(s)); issues.extend(s['id']+': '+e for e in errs)
    for c in p['audio_cues']:
        t=c.get('take')
        if not t or t['signature']!=audio_signature(p,c) or not safe(root,t['file']).is_file() or digest(safe(root,t['file']))!=t['sha256']:issues.append(c['id']+': missing/stale reviewed audio')
        if any(p['canon'][k]['status']!='locked' for k in c.get('claims',[])):issues.append(c['id']+': unresolved canon')
    if issues:fail('Export blocked:\n'+'\n'.join(issues))
    out=pathlib.Path(out).resolve()
    if out.exists():fail('Output exists; choose a new version')
    if out.suffix.lower()!='.mp4':fail('Output must be MP4')
    out.parent.mkdir(parents=True,exist_ok=True)
    fps=p['fps']; dur=p['total_frames']/fps
    with tempfile.TemporaryDirectory() as td:
        tmp=pathlib.Path(td); segs=[]
        for i,s in enumerate(p['shots']):
            seg=tmp/f'{i:04d}.mp4';segs.append(seg)
            run(['ffmpeg','-v','error','-y','-i',safe(root,selected(s)['file']),'-map','0:v:0','-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','18','-preset','fast','-r',fps,seg])
        concat=tmp/'concat.txt';concat.write_text(''.join(f"file '{s.as_posix()}'\n" for s in segs))
        video=tmp/'video.mp4';run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',concat,'-c','copy',video])
        args=['ffmpeg','-v','error','-y','-i',video]; filters=[]; labels=[]
        for i,c in enumerate(p['audio_cues'],1):
            args+=['-i',safe(root,c['take']['file'])]; delay=round(c['start_frame']*1000/fps); gain=c.get('gain_db',0)
            filters.append(f'[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={gain}dB,adelay={delay}:all=1[a{i}]');labels.append(f'[a{i}]')
        if labels:
            filters.append(''.join(labels)+f'amix=inputs={len(labels)}:normalize=0,apad,alimiter=limit=0.95,atrim=duration={dur}[mix]')
            args+=['-filter_complex',';'.join(filters),'-map','0:v:0','-map','[mix]','-c:a','aac','-b:a','256k']
        else:args+=['-map','0:v:0','-an']
        staged=tmp/'final.mp4';args+=['-c:v','copy','-movflags','+faststart',staged];run(args)
        v=next(x for x in probe(staged)['streams'] if x['codec_type']=='video')
        if int(v['nb_read_frames'])!=p['total_frames']:fail('Final decoded frame count incorrect')
        shutil.copy2(staged,out)
    print(f'Exported {out} ({p["total_frames"]} frames)')

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--project',type=pathlib.Path,default=ROOT);sub=ap.add_subparsers(dest='cmd',required=True)
    sub.add_parser('status'); b=sub.add_parser('brief');b.add_argument('shot');
    a=sub.add_parser('import-take');a.add_argument('shot');a.add_argument('file');a.add_argument('--provenance',required=True)
    r=sub.add_parser('review');r.add_argument('shot');r.add_argument('take');r.add_argument('review_json')
    c=sub.add_parser('lock-canon');c.add_argument('claim');c.add_argument('--approval',required=True)
    n=sub.add_parser('import-audio');n.add_argument('cue');n.add_argument('file');n.add_argument('--rights',required=True);n.add_argument('--source-profile',required=True);n.add_argument('--reviewer',required=True)
    e=sub.add_parser('export');e.add_argument('output')
    args=ap.parse_args(); root=args.project.resolve();p=load(root);validate(p)
    if args.cmd=='status':reports(root,p)
    elif args.cmd=='brief':print(brief(p,shot(p,args.shot)))
    elif args.cmd=='import-take':print(import_take(root,p,args.shot,args.file,args.provenance))
    elif args.cmd=='review':print(review(root,p,args.shot,args.take,args.review_json))
    elif args.cmd=='lock-canon':
        if not args.approval.strip():fail('Explicit owner approval required')
        if args.claim not in p['canon']:fail('Unknown claim')
        p['canon'][args.claim]['status']='locked';p['canon'][args.claim]['approval']=args.approval;save(root,p)
    elif args.cmd=='import-audio':audio_import(root,p,args.cue,args.file,args.rights,args.source_profile,args.reviewer)
    elif args.cmd=='export':assemble(root,p,args.output)
if __name__=='__main__':
    try:main()
    except (ValueError, OSError, KeyError, TypeError) as e:print('BLOCKED:',e,file=sys.stderr);sys.exit(2)
