"""How the level would look after the first step of Packet 017: the cottage moved, the tavern in its place, the trees in their way gone. Made outside Unreal: never show it as the game.
   python3 tavern_place.py OUT samples "x,y,z" [distance]"""
import os; HERE = os.path.dirname(os.path.abspath(__file__)); src = open(HERE+'/village_see.py').read(); cut = src.index("for o in kit.values(): o.hide_render = True")
STEP = '''
import village_plan as VP
_h = lane.HOUSE; _o = np.asarray(_h['at'], float); _n = next(q for q in VP.HOUSES if q[0] == 'Cottage'); _w = float(M_.G(_n[1], _n[2])); _t = math.radians(_n[7])-_h['yaw']; _c, _s = math.cos(_t), math.sin(_t); _q = np.array([[_c, -_s], [_s, _c]])
def _mv(x, y): a = _q@(np.array([x, y])-_o[:2])+[_n[1], _n[2]]; return float(a[0]), float(a[1])
_near = lambda x, y: abs(x-_o[0]) < 4.6 and abs(y-_o[1]) < 3.6
_b = next(o for o in one if o.name == 'SM_L_Cottage'); _b.matrix_world = Matrix.Translation((_n[1], -_n[2], _w-_o[2]))@Matrix.Rotation(-_t, 4, 'Z')@Matrix.Translation((-_o[0], _o[1], 0))@_b.matrix_world
for l in L['lights']:
    if _near(l[0]/100, l[1]/100): l[0], l[1] = [v*100 for v in _mv(l[0]/100, l[1]/100)]
_feet = [(q[1], q[2], q[3]/2+.9, q[4]/2+.9) for q in VP.HOUSES[:3]]; _gone = 0
for n, Q in L['scatter'].items():
    keep = [q for q in Q if not any(abs(q[0]/100-x) < l and abs(q[1]/100-y) < d for x, y, l, d in _feet)]; _gone += (len(Q)-len(keep))*('Tree' in n); L['scatter'][n] = keep
for o in [o for o in S.collection.objects if o.name.startswith('SM_L_') and o.type == 'MESH' and o.name.split('.')[0] in L['scatter']]:
    if o not in list(kit.values()) and any(abs(o.location.x-x) < l and abs(-o.location.y-y) < d for x, y, l, d in _feet): bpy.data.objects.remove(o)
import tavern; _tv = tavern.make(); L['lights'] += [[l[0]*100, l[1]*100, l[2]*100, 'T'+l[3]] for l in tavern.LAMPS]; print('trees out:', _gone)
'''
src = src[:cut]+STEP+src[cut:]; src = src.replace("forge=300, iron=35, hearth=0)", "forge=300, iron=35, hearth=0, Twindow=34, Tlantern=60, Tdoor=130, Tgreat=80)"); exec(compile(src, HERE+'/village_see.py', 'exec'))
