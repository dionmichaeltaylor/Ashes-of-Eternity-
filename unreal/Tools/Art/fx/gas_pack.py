"""Films burning gas with gas3.c and lays the pictures out for the game.  python3 gas_pack.py OUT [quick] [name ...]

Colour sheets: red, green and blue hold the root of the light it gives off (as a share of RANGE), alpha how much it hides. Lit sheets: how much of the sky and the moon
reaches the smoke that is seen. Standing films run in a ring: the end is melted into the beginning. Names: blast, flame, comet."""
import os, subprocess, sys
import cv2, numpy as np
RANGE = 6.0  # setup_project.py must say the same
HERE = os.path.dirname(os.path.abspath(__file__))
#        kind    grid  quick  pictures  ring  width height across  seed
FILMS = {"blast": ("blast", 208, 112, 64, 0, 512, 512, 8, 2), "flame": ("flame", 112, 72, 32, 8, 256, 384, 8, 1), "comet": ("comet", 192, 112, 32, 8, 512, 256, 4, 1),
         "dust": ("dust", 176, 96, 64, 0, 512, 512, 8, 3), "veil": ("veil", 176, 96, 32, 8, 512, 256, 4, 4)}


def film(name, quick, work):
    kind, grid, small, count, ring, w, h, across, seed = FILMS[name]
    tool, raw = os.path.join(work, "gas3"), os.path.join(work, name + ".raw")
    subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", os.path.join(HERE, "gas3.c"), "-o", tool, "-lm"])
    subprocess.check_call([tool, kind, str(small if quick else grid), str(count + ring), str(w), str(h), raw, str(seed)], stderr=subprocess.DEVNULL)
    return raw


def lay(name, raw, out):
    kind, grid, small, count, ring, w, h, across, seed = FILMS[name]
    a = np.fromfile(raw, np.float32).reshape(-1, h, w, 8)
    assert len(a) == count + ring, "%s has %d pictures" % (raw, len(a))
    a = np.concatenate([a[..., :4], a[..., 4:5]], -1)
    if name == "flame":  # the finest lines in it are the grid's, not the fire's
        a = np.stack([cv2.GaussianBlur(f, (0, 0), 1.1, sigmaY=1.4) for f in a])
    if ring:
        t = (np.arange(ring) / ring)[:, None, None, None]  # the last few, which come before the first, are melted into it
        a[:ring] = a[:ring] * t + a[count:count + ring] * (1 - t)
        a = a[:count]
    x, y = np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * .05), np.minimum(np.arange(h), np.arange(h)[::-1]) / (h * .05)
    a = a * np.clip(np.minimum(x[None, :], y[:, None]), 0, 1)[None, ..., None]  # nothing may touch the edge of its picture
    if name in ("dust", "veil"):  # these give no light of their own. Dust: how much light reaches it, and how much it hides. Veil: how much there is of it along the line of sight.
        hidden = np.clip(a[..., 3], 0, 1); down = (count + across - 1) // across
        def spread(q): return q.reshape(down, across, h, w).transpose(0, 2, 1, 3).reshape(down * h, across * w)
        if name == "veil":
            c = np.rint(np.sqrt(np.clip(spread(-np.log(1 - np.minimum(hidden, .985)) / 3.0), 0, 1)) * 255).astype(np.uint8)
        else:
            H1 = spread(hidden); L1 = spread(np.clip(a[..., 4], 0, 1)); W1, W2 = cv2.GaussianBlur(L1, (0, 0), 7), cv2.GaussianBlur(H1, (0, 0), 7)
            shade = np.where(H1 > .05, L1 / np.maximum(H1, .02), W1 / np.maximum(W2, 1e-3)); c = np.rint(np.clip(np.dstack([0 * H1, H1, shade]), 0, 1) * 255).astype(np.uint8)
        cv2.imwrite(os.path.join(out, "T_Fx_%s.png" % name.title()), c); print(name, c.shape); return
    peak = float(np.percentile(a[..., 0], 99.95))
    colour = np.sqrt(np.clip(a[..., :3] / RANGE, 0, 1)); hidden = np.clip(a[..., 3:4], 0, 1); lit = np.clip(a[..., 4:5] / np.maximum(hidden, .02), 0, 1)
    down = (count + across - 1) // across
    def sheet(q): return q.reshape(down, across, h, w, -1).transpose(0, 2, 1, 3, 4).reshape(down * h, across * w, -1)
    c = np.rint(sheet(np.concatenate([colour[..., ::-1], hidden], -1)) * 255).astype(np.uint8)
    cv2.imwrite(os.path.join(out, "T_Fx_Fire%s.png" % name.title()), c)
    if name == "blast":
        # Where there is no smoke there is no shade: fill with what is next to it, or the edges go dark.
        q = sheet(np.concatenate([lit * hidden, hidden], -1)); q = cv2.resize(q, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); wide = cv2.GaussianBlur(q, (0, 0), 5)
        v = np.where(q[..., 1] > .04, q[..., 0] / np.maximum(q[..., 1], 1e-3), wide[..., 0] / np.maximum(wide[..., 1], 1e-3))
        cv2.imwrite(os.path.join(out, "T_Fx_FireShade.png"), np.rint(np.clip(v, 0, 1) * 255).astype(np.uint8))
    print("%s: %d pictures, %d x %d, brightest %.2f of %.0f" % (name, count, c.shape[1], c.shape[0], peak, RANGE))


if __name__ == "__main__":
    out, words = sys.argv[1], sys.argv[2:]
    work = os.environ.get("AOE_FX_WORK", "/tmp/fxgas"); os.makedirs(work, exist_ok=True); os.makedirs(out, exist_ok=True)
    for one in [k for k in words if k in FILMS] or list(FILMS):
        lay(one, film(one, "quick" in words, work), out)
