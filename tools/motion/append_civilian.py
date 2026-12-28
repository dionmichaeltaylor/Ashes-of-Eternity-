"""Append neutral resident-only clips; never rebuild/alter existing combat data.
Path tools/motion/bvh/113_21.bvh must contain the SHA-pinned BVH conversion.
CMU 113_21 is Standing Still (https://mocap.cs.cmu.edu/search.php?subjectnumber=113).
BVH conversion: Bruce Hahne, distributed via una-dinosauria/cmu-mocap.
CMU grants commercial game use; data created with NSF EIA-0196217.
"""
import hashlib
import json
from pathlib import Path
import build
import numpy as np

HERE = Path(__file__).resolve().parent
ART = HERE.parent.parent / 'crypt' / 'art'
SOURCE = HERE / 'bvh' / '113_21.bvh'
SHA = '127c9364e77f6a8eb4197a4d58959f71758072a4db2f05e0360464aef16ce57a'
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == SHA, 'Wrong recording/conversion'
meta = json.loads((ART / 'moves.json').read_text())
base = (ART / 'moves.bin').read_bytes()
# Re-running safely strips only the prior neutral appendix.
first = next((c for c in meta['clips'] if c['name'].startswith('civilianIdle')), None)
if first:
    base = base[:first['off'] * 2]
    meta['clips'] = [c for c in meta['clips'] if not c['name'].startswith('civilianIdle')]
assert meta['bones'] == build.B and meta['fps'] == 30
assert len(base) == (meta['clips'][-1]['off'] + meta['clips'][-1]['n']*(len(meta['bones'])*4+3))*2
# Non-overlapping sections of actual quiet stance, preserving the movement of
# the planted feet and a gentle shift of body weight. Short seam blends match
# the existing capture converter; both loops use relaxed arms at the sides.
build.loop('civilianIdleA','113_21',145,219,60,67,10,True)
build.loop('civilianIdleB','113_21',225,299,60,67,10,True)
# Subject 113_21 was standing with her head turned and tilted. Recenter
# only the mean orientation of neck/head in these two civilian clips;
# preserve recorded small angle deviations, every other bone and root/feet.
# Player-aware runtime gaze now starts relaxed, level and forward-looking.
for i, row in enumerate(build.out):
    stride = len(meta['bones'])*4+3
    a = np.frombuffer(build.data[i], dtype='<i2').copy().reshape(-1,stride)
    for name in ('neck_01','head'):
        at = meta['bones'].index(name)*4
        q = a[:,at:at+4]/32000.0
        q = q/np.linalg.norm(q,axis=-1,keepdims=True)
        # Sign-independent quaternion mean; fixed inverse mean removes
        # the captured directional bias but leaves the real motion deltas.
        _, axes = np.linalg.eigh(q.T @ q)
        mean = axes[:, -1]
        if mean[3] < 0:
            mean = -mean
        v = -mean[:3]
        w = mean[3]
        xyz = w*q[:, :3] + q[:, 3, None]*v + np.cross(v,q[:, :3])
        scalar = w*q[:, 3] - q[:, :3]@v
        corrected = np.c_[xyz,scalar]
        corrected = corrected/np.linalg.norm(corrected,axis=-1,keepdims=True)
        # Keep the authentic angular trajectory, modestly restraining its
        # amplitude for quiet conversation. No synthetic motion or added
        # bobbing. Shortest-arc slerp from neutral to each captured delta.
        corrected[corrected[:,3]<0] *= -1
        half = np.arccos(np.clip(corrected[:,3],-1,1))
        gain = .65 if name=='head' else .75
        ratio = np.divide(np.sin(half*gain),np.sin(half),out=np.full_like(half,gain),where=np.sin(half)>1e-7)
        corrected[:,:3] *= ratio[:,None]
        corrected[:,3] = np.cos(half*gain)
        a[:,at:at+4] = np.round(corrected*32000.0).astype('<i2')
        print(row['name'], name, 'centred static bias', round(float(np.degrees(2*np.arccos(np.clip(mean[3],-1,1)))),2), 'degrees')
    build.data[i] = a.tobytes()
    row['off'] += len(base)//2
meta['clips'].extend(build.out)
(ART / 'moves.bin').write_bytes(base+b''.join(build.data))
(ART / 'moves.json').write_text(json.dumps(meta))
print('Civilian neutral appendix',sum(map(len,build.data)),'bytes; unchanged original prefix SHA256',hashlib.sha256(base).hexdigest())
