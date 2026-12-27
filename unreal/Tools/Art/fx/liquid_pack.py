"""The films of blood, simulated by liquid.c and laid out in sheets.   python3 liquid_pack.py OUT [burst fly]
T_Fx_Splash.png   8 x 8 pictures of 512: four different throws of sixteen moments each, thrown to the right from a point 8.5% in.
T_Fx_BloodFly.png 8 x 4 pictures of 512 x 256: one mass in flight to the right, thirty-two moments that join up again. Its nose is 86% across.
R, G: which way the wet surface faces (right, down). B: how thick it is, 0 to 6 cm (square root). A: cover."""
import os, subprocess, sys
import cv2
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; WHAT = sys.argv[2:] or ['burst', 'fly']; exe = '/tmp/liquid_sim'
subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-o', exe, HERE+'/liquid.c', '-lm'], check=True)


def film(kind, seed, frames, w, h, fine):
    raw = '/tmp/liquid_%s%d.raw' % (kind, seed)
    subprocess.run([exe, kind, str(seed), str(frames), str(w), str(h), raw, str(fine)], check=True)
    a = np.fromfile(raw, np.float32).reshape(-1, h, w, 4); os.remove(raw)
    return a


def cells(a):
    """Colours bleed into what is not covered, so that no dark line is drawn round a drop when the picture is made smaller."""
    out = []
    for f in a:
        c = f[..., 3:]; m = f[..., :3]*c; k = c.copy()
        for s in (3, 9, 27):
            b, bk = cv2.GaussianBlur(m, (0, 0), s), cv2.GaussianBlur(k, (0, 0), s)[..., None] if k.ndim == 2 else cv2.GaussianBlur(k, (0, 0), s).reshape(k.shape); f[..., :3] = np.where(c > .02, f[..., :3], np.where((bk > 1e-4) & (np.abs(f[..., :3]).sum(-1, keepdims=True) == 0), b/np.maximum(bk, 1e-4), f[..., :3]))
        e = cv2.resize(np.pad(np.ones((f.shape[0]-8, f.shape[1]-8), np.float32), 4), (f.shape[1], f.shape[0])); a_ = f[..., 3]*np.clip(cv2.GaussianBlur(e, (0, 0), 3), 0, 1)
        out.append(np.dstack([127.5+127.5*f[..., 0], 127.5+127.5*f[..., 1], 255*np.sqrt(np.clip(f[..., 2]/6, 0, 1)), 255*a_]).round().clip(0, 255).astype(np.uint8))
    return out


def sheet(name, pictures, cols):
    rows = [np.hstack(pictures[i:i+cols]) for i in range(0, len(pictures), cols)]; im = np.vstack(rows)
    cv2.imwrite(os.path.join(OUT, name), im[..., [2, 1, 0, 3]]); print(name, im.shape, flush=True)


if 'burst' in WHAT:
    sheet('T_Fx_Splash.png', sum([cells(film('burst', s, 16, 512, 512, .56)) for s in (1, 2, 3, 4)], []), 8)
if 'fly' in WHAT:
    a = film('fly', 1, 40, 512, 256, 1.0); t = np.linspace(0, 1, 10)[1:-1, None, None, None]; p = a[:32].copy()
    for i in range(8): # the end runs into the beginning: cover and thickness are mixed, the facing by its cover
        A, B, k = a[32+i], a[i], float(t.ravel()[i]); ca, cb = A[..., 3:]*(1-k), B[..., 3:]*k; m = (A[..., :3]*ca+B[..., :3]*cb)/np.maximum(ca+cb, 1e-4); p[i] = np.dstack([m, np.maximum(A[..., 3]*min(1, 2*(1-k)), B[..., 3]*min(1, 2*k))])
    sheet('T_Fx_BloodFly.png', cells(p), 8)
