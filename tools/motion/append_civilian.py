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
for row in build.out:
    row['off'] += len(base)//2
meta['clips'].extend(build.out)
(ART / 'moves.bin').write_bytes(base+b''.join(build.data))
(ART / 'moves.json').write_text(json.dumps(meta))
print('Civilian neutral appendix',sum(map(len,build.data)),'bytes; unchanged original prefix SHA256',hashlib.sha256(base).hexdigest())
