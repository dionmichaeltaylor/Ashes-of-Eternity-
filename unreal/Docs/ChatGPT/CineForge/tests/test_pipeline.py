"""Isolated synthetic fixture tests; never approves real game footage."""
import sys, pathlib, tempfile, json, hashlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import cineforge as c

def main():
 with tempfile.TemporaryDirectory() as td:
    root=pathlib.Path(td); media=root/'fixture.mp4';audio=root/'fixture.wav'
    c.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=64x48:r=24:d=1','-c:v','libx264','-pix_fmt','yuv420p',media])
    c.run(['ffmpeg','-v','error','-f','lavfi','-i','anullsrc=r=48000:cl=mono','-t','0.5',audio])
    def shot(id,a,b):return dict(id=id,in_frame=a,out_frame=b,references=['r'],claims=['x'],entry='fixture entry',exit='fixture exit',purpose='synthetic test only',picture='black',camera='none',motion='none',light='none',sound='none',takes=[])
    p=dict(title='synthetic fixture',fps=24,resolution=[64,48],total_frames=48,continuity={'r':'test'},canon={'x':{'status':'proposed'}},global_constraints='Synthetic fixture only',narrator={'profile_label':'fixture','audition_sha256':'not this'},shots=[shot('S01',0,24),shot('S02',24,48)],audio_cues=[dict(id='A',kind='foley',start_frame=12,end_frame=24,claims=[],gain_db=-6)])
    c.save(root,p);assert c.validate(p)==48
    def blocked(func,word):
        try:func()
        except ValueError as e:assert word in str(e),(word,str(e));return
        raise AssertionError('Should have blocked '+word)
    blocked(lambda:c.assemble(root,p,root/'bad.mp4'),'no selected take');print('PASS: unreviewed export blocked')
    for s in p['shots']:assert c.import_take(root,p,s['id'],media,'generated synthetic test')=='T001'
    report=root/'review.json';r={'reviewer':'automated synthetic fixture only','notes':'Tests software behavior, not real footage quality.','rights_evidence':'generated synthetic black frame fixture','checks':{k:'pass' for k in c.CRITERIA}};report.write_text(json.dumps(r))
    blocked(lambda:c.review(root,p,'S01','T001',report),'Canon unresolved');print('PASS: unresolved canon blocks selection')
    p['canon']['x']['status']='locked';c.save(root,p)
    # Changing canon invalidates previous takes by design.
    blocked(lambda:c.review(root,p,'S02','T001',report),'outdated brief');print('PASS: changed canon invalidates earlier takes')
    for s in p['shots']:
        tid=c.import_take(root,p,s['id'],media,'generated synthetic test');assert c.review(root,p,s['id'],tid,report)=='pass'
    c.audio_import(root,p,'A',audio,'synthetic silence','fixture','test');c.assemble(root,p,root/'out.mp4')
    v=next(x for x in c.probe(root/'out.mp4')['streams'] if x['codec_type']=='video');assert int(v['nb_read_frames'])==48;print('PASS: two-shot and audio export, 48 decoded frames')
    path=c.safe(root,c.selected(p['shots'][0])['file']);path.write_bytes(b'altered');blocked(lambda:c.assemble(root,p,root/'bad2.mp4'),'missing or altered');print('PASS: tampered media blocked')
    p['shots'][1]['in_frame']=25;blocked(lambda:c.validate(p),'gap/overlap');print('PASS: timeline gap blocked')
if __name__=='__main__':main()
