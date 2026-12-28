"""Build camera sequences in the currently staged map from selected shot IDs.
Call from UE Python console. Uses saved staging markers, no gameplay map edits.
"""
import json,pathlib,re
import build_camera

def run(project_json,shot_ids,version=1,performances=None):
    p=json.loads(pathlib.Path(project_json).read_text(encoding='utf-8'));performances=performances or {};shots={s['id']:s for s in p['shots']};built={}
    if p['fps']!=24:raise RuntimeError('Expected 24fps')
    # Validate all requested IDs and lenses before first write.
    planned=[]
    for id in shot_ids:
        s=shots[id];m=re.match(r'(\d+)mm',s['camera'])
        if not m:raise RuntimeError(id+' requires manually matched actual gameplay camera; no invented lens')
        planned.append((id,s['out_frame']-s['in_frame'],float(m[1])))
    for id,frames,lens in planned:built[id]=build_camera.construct(id,frames,lens,version,performances.get(id))
    return built
