"""Looks for models that are turned inside out: Unreal draws only the outside of a face, so such a model shows its far side, unlit and hollow.
    python3 Tools/Art/facing.py [folder ...]        (needs bpy)
A closed piece has a volume. If its faces look inwards, the volume comes out negative. Open pieces (cloth, planes) cannot be judged by volume; for them
the share of faces that look away from the middle of the piece is given, and anything well under a half deserves a look."""
import os, sys, bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ART = os.path.join(HERE, "..", "..", "SourceArt")
def pieces(n, F):
    p = np.arange(n)
    while True:
        m = p[F].min(1); q = p.copy()
        for k in range(3): np.minimum.at(q, F[:, k], m)
        q = q[q]
        if (q == p).all(): return p
        p = q
bad = 0
for folder in sys.argv[1:] or [ART]:
    for at, _, files in sorted(os.walk(folder)):
        for file in sorted(f for f in files if f.endswith(".fbx")):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            try: bpy.ops.import_scene.fbx(filepath=os.path.join(at, file))
            except Exception as error: print("? %s: %s" % (file, error)); continue
            for o in [o for o in bpy.data.objects if o.type == "MESH" and o.data.polygons]:
                me = o.data; me.calc_loop_triangles(); V = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); F = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", F); F = F.reshape(-1, 3)
                key = np.round(V / max(np.ptp(V, 0).max(), 1e-9) * 2e5).astype(np.int64); _, weld = np.unique(key, axis=0, return_inverse=True); W = weld.ravel()[F]; keep = (W[:, 0] != W[:, 1]) & (W[:, 1] != W[:, 2]) & (W[:, 0] != W[:, 2]); F, W = F[keep], W[keep]
                E = np.sort(W[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), 1); e, count = np.unique(E[:, 0] * (W.max() + 1) + E[:, 1], return_counts=True); part = pieces(W.max() + 1, W)[W[:, 0]]
                open_e = np.isin(E[:, 0] * (W.max() + 1) + E[:, 1], e[count == 1]).reshape(-1, 3).any(1); P = V[F]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); area = np.linalg.norm(n, axis=1) + 1e-20; vol = np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])) / 6
                ids, inv = np.unique(part, return_inverse=True); A = np.bincount(inv, area); v = np.bincount(inv, vol); hole = np.bincount(inv, open_e * area) / A; mid = np.stack([np.bincount(inv, P.mean(1)[:, k] * area) / A for k in range(3)], 1)
                away = np.bincount(inv, (np.einsum("ij,ij->i", n, P.mean(1) - mid[inv]) > 0) * area) / A; closed = hole < .02; wrong = (closed & (v < 0) & (away < .5)); w = A[wrong].sum() / A.sum(); loose = ~closed & (away < .35); l = A[loose].sum() / A.sum()
                if w > .02 or l > .15: bad += 1; print("%s %-34s closed and inside out %4.0f %%, open and looking in %4.0f %% of its surface" % ("X" if w > .02 else "?", os.path.relpath(os.path.join(at, file), ART), w * 100, l * 100), flush=True)
print("%d to look at" % bad)
