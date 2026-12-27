"""The land past the last wall nobody can cross. From the edge of the field, looking out, the ground used to end and the sky showed under it.
   Nobody can walk there: it is only what the camera sees. The same hills, the same grass and the same earth, carried on by the same functions.
   python3 beyond.py            writes SourceArt/World/Lane/SM_L_Beyond.fbx and beyond.json"""
import sys, os, json, math, numpy as np
sys.argv = [sys.argv[0], 'nothing']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane as L
from lane import *
from convert import fbx, centimetres
HERE = dict(x=(-16., 38.), y=(-20., 25.)); GROWN = (-14, 36, -18, 23)  # where SM_L_Ground lies, and what already grows
FAR = dict(x=(-36., 58.), y=(-40., 46.)); GROWS = (-21, 45, -23, 31)
def land(x, y):
    """Height and the four colours, word for word as lane.terrain makes them."""
    z = ground(x, y); d, lane, yard = parts(x, y); s = y-curve(x)
    mud = np.clip(np.maximum(lane, yard*.9)-.35*np.exp(-(s/.28)**2)*lane*fbm(x*.9, y*.9, 2)*1.6, 0, 1); cob = np.clip(1.5*yard*smooth(.40, .62, fbm(x*.33+4, y*.33, 1))+.95*lane*smooth(.50, .66, fbm(x*.27+9, y*.35, 0)), 0, 1)
    wet = np.clip(np.exp(-((np.abs(s)-.72)/.24)**2)*lane*smooth(.35, .6, noise(x*.5, y*.15, 3))*1.2+.35*lane+.2*yard*smooth(.5, .7, fbm(x*.6, y*.6, 6)), 0, .78); return z, mud, cob, wet
def ring(step=.4, under=.6):
    P = Pile('Beyond'); xs, ys = np.arange(FAR['x'][0], FAR['x'][1]+.01, step), np.arange(FAR['y'][0], FAR['y'][1]+.01, step); x, y = np.meshgrid(xs, ys); z, mud, cob, wet = land(x, y)
    inside = lambda a, b, by: (a > HERE['x'][0]+by) & (a < HERE['x'][1]-by) & (b > HERE['y'][0]+by) & (b < HERE['y'][1]-by)
    z = np.where(inside(x, y, 0), z-.10, z)  # tucked under the edge of the real ground, so no crack shows between the two
    n = len(xs); cx, cy = (x[:-1, :-1]+x[1:, 1:])/2, (y[:-1, :-1]+y[1:, 1:])/2; keep = np.argwhere(~inside(cx, cy, under)); q = [(j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i) for j, i in keep]
    used = np.unique(np.array(q)); new = np.full(x.size, -1); new[used] = np.arange(len(used)); V = np.c_[x.ravel(), y.ravel(), z.ravel()][used]; F = [tuple(int(new[k]) for k in f) for f in q]; U = V[np.array(F).ravel()][:, :2]
    P.add('Ground', V, F, U, wet.ravel()[used], 0., mud.ravel()[used]); P.b['Ground'][3][0][:, 1] = cob.ravel()[used]; P.b['Ground'][3][0][:, 3] = .92; return P.done()[0]
def growth():
    """As thick as the field on this side of the wall: the same chances over the same area, and nothing where something grows already."""
    r = np.random.default_rng(71); out = {}; area = (GROWS[1]-GROWS[0])*(GROWS[3]-GROWS[2])/((GROWN[1]-GROWN[0])*(GROWN[3]-GROWN[2]))
    trees = [(41, 9, 0), (39, -6, 1), (40.5, 20, 2), (33, 27.5, 0), (20, 28, 1), (8, 27, 2), (-3, 26.5, 0), (-15, 24, 1), (-18.5, 13, 2), (-18, 1, 0), (-17.5, -11, 1), (-9, -20.5, 2), (6, -21, 0), (24, -20.5, 1), (37, -17, 2), (14, 33, 2), (44, 30, 0), (-24, 20, 0), (48, 2, 2), (-2, 33, 1)]
    shade = lambda X, Y: np.max([np.exp(-((X-a)**2+(Y-b)**2)/5.) for a, b, _ in trees], axis=0); edge = lambda w: np.exp(-((w-.25)/.22)**2)
    def lay(name, n, ok, zoff, s):
        n = int(n*area); X, Y = r.uniform(GROWS[0], GROWS[1], n), r.uniform(GROWS[2], GROWS[3], n); d, lane, yard = parts(X, Y); w = np.maximum(lane, yard); f = ok(X, Y, w); z = ground(X, Y); old = (X > GROWN[0]) & (X < GROWN[1]) & (Y > GROWN[2]) & (Y < GROWN[3])
        out.setdefault(name, []).extend([round(float(X[i])*100, 1), round(float(Y[i])*100, 1), round(float(z[i]+zoff)*100, 1), round(float(r.uniform(0, 360)), 1), round(float(r.uniform(*s)), 3)] for i in np.nonzero((r.random(n) < f) & ~old)[0])
    lay('SM_L_GrassA', 26000, lambda X, Y, w: (1-smooth(.12, .5, w))*np.clip(fbm(X*.35, Y*.35, 2)*2.6-.75, .04, 1)*.75, -.01, (.7, 1.35)); lay('SM_L_GrassB', 15000, lambda X, Y, w: (1-smooth(.1, .4, w))*np.clip(fbm(X*.30+7, Y*.30, 5)*3.2-1.25, .0, 1)*.8, -.01, (.8, 1.5))
    lay('SM_L_GrassC', 9000, lambda X, Y, w: (1-smooth(.35, .8, w))*.30+edge(w)*.35, -.01, (.6, 1.2)); lay('SM_L_GrassC', 9000, lambda X, Y, w: (1-smooth(.25, .6, w))*np.clip(fbm(X*.5+3, Y*.5, 7)*2.4-.7, 0, 1), -.01, (.8, 1.5))
    lay('SM_L_Fern', 5200, lambda X, Y, w: (1-smooth(.02, .22, w))*np.clip(.75*shade(X, Y)+np.clip(fbm(X*.42+11, Y*.42, 1)*3.4-1.65, 0, .55), 0, .8)*.55, -.01, (.7, 1.3)); lay('SM_L_Herb', 13000, lambda X, Y, w: (1-smooth(.30, .75, w))*np.clip(fbm(X*.6+2, Y*.6, 4)*3.0-1.05, .02, 1)*.62+edge(w)*.16, 0, (.7, 1.5))
    lay('SM_L_Bramble', 1500, lambda X, Y, w: (1-smooth(.02, .12, w))*np.clip(fbm(X*.25+20, Y*.25, 3)*4-2.15, 0, 1)*.32, -.02, (.7, 1.3)); lay('SM_L_LeafDrift', 4200, lambda X, Y, w: .35+.5*(fbm(X*.5, Y*.5, 3) > .55), 0, (.8, 1.3)); lay('SM_L_StoneC', 500, lambda X, Y, w: .10*edge(w)+.03, -.05, (.5, 2.0))
    for a, b, k in trees: out.setdefault('SM_L_Tree'+'ABC'[k], []).append([a*100., b*100., round(G(a, b)*100, 1), round(float(r.uniform(0, 360)), 1), round(float(r.uniform(.9, 1.25)), 3)])
    return out
if __name__ == '__main__':
    o = ring(); o.name = 'SM_L_Beyond'; grown = growth(); print(len(o.data.polygons), 'faces;', {k: len(v) for k, v in grown.items()})
    # does it meet the ground that is in the game?
    have = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=OUT+'SM_L_Ground.fbx'); g = [q for q in bpy.data.objects if q not in have and q.type == 'MESH'][0]; v = np.array([(g.matrix_world@p.co)[:] for p in g.data.vertices]); k = max(1., round(np.ptp(v[:, 0])/54)); v = v/k; v[:, 1] *= -1; rim = (v[:, 0] < -15.99) | (v[:, 0] > 37.99) | (v[:, 1] < -19.99) | (v[:, 1] > 24.99); off = v[rim, 2]-ground(v[rim, 0], v[rim, 1]); print('rim points', rim.sum(), 'height apart, cm: mean %.2f most %.2f' % (off.mean()*100, np.abs(off).max()*100))
    for q in [q for q in bpy.data.objects if q not in have]: bpy.data.objects.remove(q)
    centimetres(None, o); fbx([o], OUT+'SM_L_Beyond.fbx'); json.dump(dict(mesh='SM_L_Beyond', scatter=grown), open(OUT+'beyond.json', 'w')); print(os.path.getsize(OUT+'SM_L_Beyond.fbx')//1000, 'KB,', os.path.getsize(OUT+'beyond.json')//1000, 'KB')
