"""Films burning gas (fire4.c) and blood (blood4.c) and lays the pictures out for the game.    python3 films4.py OUT [name ...]

Fire sheets: red, green and blue hold the root of the light it gives off, as a share of RANGE; alpha how much it hides. FireShade: how much of the sky reaches the smoke.
Blood sheets: red how much light comes through, green the root of what its skin mirrors as a share of 3, blue how far it faces up, alpha its cover.
Standing films run in a ring: the end is melted into the beginning. AOE_FX_WORK keeps the raw films; one that is there already is not reckoned again."""
import os, subprocess, sys
import cv2, numpy as np
RANGE = 6.0  # setup_project.py must say the same
HERE = os.path.dirname(os.path.abspath(__file__))
#          tool     arguments of each throw (kind grid seed)        pictures  ring  width height across  sheet
FILMS = {"strike": ("fire4", [("strike", 288, 5)], 64, 0, 512, 512, 8, "FireBlast"), "comet": ("fire4", [("comet", 256, 1)], 32, 8, 512, 256, 4, "FireComet"),
         "bed": ("fire4", [("bed", 128, 1)], 32, 8, 256, 384, 8, "FireBed"), "tongue": ("fire4", [("jet", 224, 1), ("jet", 224, 3)], 16, 0, 512, 256, 4, "FireTongue"),
         "lance": ("blood4", [("lance", 640, 1)], 32, 0, 768, 192, 4, "BloodFly"), "burst": ("blood4", [("burst", 448, s) for s in (3, 2, 7, 11)], 16, 0, 512, 512, 8, "Splash")}


def film(tool, kind, grid, seed, frames, w, h, work, step=1):
    raw = os.path.join(work, "%s_%d_%d.raw" % (kind, grid, seed)); deep = 6 if tool == "fire4" else 4
    if not os.path.exists(raw):
        exe = os.path.join(work, tool)
        subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-w", os.path.join(HERE, tool + ".c"), "-o", exe, "-lm"])
        args = [kind, grid, frames, w, h, raw + ".part", seed] if tool == "fire4" else [kind, frames, w, h, raw + ".part", seed, grid]
        subprocess.check_call([exe] + [str(a) for a in args], stderr=subprocess.DEVNULL); os.replace(raw + ".part", raw)
    return np.fromfile(raw, np.float32).reshape(-1, h, w, deep)


def spread(q, across):
    n, h, w = q.shape[:3]; down = (n + across - 1) // across
    return q.reshape(down, across, h, w, -1).transpose(0, 2, 1, 3, 4).reshape(down * h, across * w, -1)


def edge(a, share):
    """Nothing may touch the edge of its picture."""
    h, w = a.shape[1:3]; x, y = np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * share), np.minimum(np.arange(h), np.arange(h)[::-1]) / (h * share)
    return a * np.clip(np.minimum(x[None, :], y[:, None]), 0, 1)[None, ..., None]


def fire(name, out, work):
    tool, throws, count, ring, w, h, across, sheet = FILMS[name]; takes = []
    for kind, grid, seed in throws:
        a = film(tool, kind, grid, seed, 24 if name == "tongue" else count + ring, w, h, work)[..., :5]
        if name == "tongue":
            a = a[np.linspace(0, 22, count).round().astype(int)]  # after that there is only a little smoke left
        if name == "bed":  # only where it burns: the smoke above it is made by the game
            a = np.stack([cv2.resize(f[h // 4:, w // 8:w - w // 8], (w, h), interpolation=cv2.INTER_CUBIC) for f in a])
        if ring:
            t = (np.arange(ring) / ring)[:, None, None, None]; a[:ring] = a[:ring] * t + a[count:count + ring] * (1 - t)
        takes.append(a[:count])
    a = edge(np.concatenate(takes), .05); a[..., :3] = np.stack([cv2.GaussianBlur(f, (0, 0), .7) for f in a[..., :3]])
    hidden = np.clip(a[..., 3:4], 0, 1); c = np.concatenate([np.sqrt(np.clip(a[..., 2::-1] / RANGE, 0, 1)), hidden], -1)
    cv2.imwrite(os.path.join(out, "T_Fx_%s.png" % sheet), np.rint(spread(c, across) * 255).astype(np.uint8))
    if name == "strike":  # where there is no smoke there is no shade: fill it with what is next to it, or the edges go dark
        q = spread(np.concatenate([a[..., 4:5], hidden], -1), across); q = cv2.resize(q, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); wide = cv2.GaussianBlur(q, (0, 0), 5)
        v = np.where(q[..., 1] > .04, q[..., 0] / np.maximum(q[..., 1], 1e-3), wide[..., 0] / np.maximum(wide[..., 1], 1e-3)); cv2.imwrite(os.path.join(out, "T_Fx_FireShade.png"), np.rint(np.clip(v, 0, 1) * 255).astype(np.uint8))
    print("%s: %d pictures of %d x %d, brightest %.1f" % (sheet, len(a), w, h, a[..., 0].max()))


def blood(name, out, work):
    tool, throws, count, ring, w, h, across, sheet = FILMS[name]; a = np.concatenate([film(tool, kind, grid, seed, count, w, h, work) for kind, grid, seed in throws]); o = []
    for f in a:  # colours run on into what is not covered, or a dark line is drawn round every drop when the picture is made smaller
        k = f[..., 3]; m = np.dstack([f[..., 0], np.sqrt(np.clip(f[..., 1] / 3, 0, 1)), f[..., 2]]); sure = (k > .4).astype(np.float32); c = m * sure[..., None]; full = sure.copy()
        for s in (2, 6, 18, 60):
            b, bk = cv2.GaussianBlur(m * sure[..., None], (0, 0), s), cv2.GaussianBlur(sure, (0, 0), s); new = (full < .5) & (bk > 1e-3); c[new] = (b / np.maximum(bk, 1e-6)[..., None])[new]; full[new] = 1
        o.append(np.dstack([c[..., 2], c[..., 1], c[..., 0], k]))
    o = np.stack(o); e = edge(np.ones((1, h, w, 1), np.float32), .03)[0]; o[..., 3:] *= e
    cv2.imwrite(os.path.join(out, "T_Fx_%s.png" % sheet), np.rint(np.clip(spread(o, across), 0, 1) * 255).astype(np.uint8)); print("%s: %d pictures of %d x %d" % (sheet, len(o), w, h))


if __name__ == "__main__":
    out, words = sys.argv[1], sys.argv[2:] or [n for n in FILMS if n != "bed"]; work = os.environ.get("AOE_FX_WORK", "/tmp/fxfilms4"); os.makedirs(work, exist_ok=True); os.makedirs(out, exist_ok=True)
    for n in words:  # the bed of flames is not used by the game yet
        (fire if FILMS[n][0] == "fire4" else blood)(n, out, work)
