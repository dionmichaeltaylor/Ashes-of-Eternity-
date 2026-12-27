"""Turns Unity Labs' fire films (Thomas Iche, made in Houdini, given away under CC0) into the game's sheets.    python3 films5.py OUT [name ...]
Where they come from: https://unity.com/blog/engine-platform/free-vfx-image-sequences-flipbooks. The originals and their note are in SourceArt/FX/UnityLabsCC0.
Our own burnings (fire4.c) kept rolling up into balls, so the source was changed and not the numbers.
What is taken over is the shape and the movement. Colour is the game's own: each sheet holds heat, and the material turns heat into light (setup_project.py, blaze).
ENLARGED: a folder with pictures four times as fine (Real-ESRGAN, BSD licence), named flame_00.png and so on. Without it the originals are enlarged plainly."""
import os, sys
import cv2, numpy as np
RANGE, FULL = 6.0, 3.2  # as in films4.py; FULL is what the material calls one whole measure of heat
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "..", "..", "..", "SourceArt", "FX", "UnityLabsCC0"); ENLARGED = os.environ.get("ENLARGED", "/tmp/f5/up")
SHEETS = dict(flame=("SmallFlame01_16x4.png", 15, 4), tongue=("Flame03-hollow_16x4.jpg", 16, 5), burst=("Explosion00_5x5.png", 5, 5), big=("Explosion02HD_5x5.png", 5, 5))


def cell(kind, k):
    file, cols, rows = SHEETS[kind]; fine = os.path.join(ENLARGED, "%s_%02d.png" % (kind, k))
    if os.path.exists(fine): a = cv2.imread(fine, -1)
    else:
        a = cv2.imread(os.path.join(SRC, file), -1); h, w = a.shape[:2]; a = a[round(k // cols * h / rows):round((k // cols + 1) * h / rows), round(k % cols * w / cols):round((k % cols + 1) * w / cols)]
    a = a.astype(np.float32) / 255; return a if a.shape[2] == 4 else np.dstack([a, np.zeros(a.shape[:2], np.float32)])


def heat(a, solid):
    """How hot, 0 to about 1.2: yellow-white is hot, red is not, grey is smoke. And how much it hides."""
    b, g, r = a[..., 0], a[..., 1], a[..., 2]; top = a[..., :3].max(-1); step = lambda x, p, q: np.clip((x - p) / (q - p), 0, 1) ** 2 * (3 - 2 * np.clip((x - p) / (q - p), 0, 1))
    burning = np.maximum(step((r - b) / (r + .02), .22, .55), step(top, .80, .96)); lum = .55 * r + .38 * g + .07 * b; h = burning * (.16 * r + 1.05 * lum ** 1.7)
    return h, np.clip(a[..., 3], 0, 1) if solid else np.clip(h * .55, 0, .5)


def between(p, q, t, flow):
    """The picture between two others: each is moved part of the way along how things moved, then they are mixed."""
    h, w = p.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); t = float(t); a = cv2.remap(p.astype(np.float32), x - flow[..., 0] * t, y - flow[..., 1] * t, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); b = cv2.remap(q.astype(np.float32), x + flow[..., 0] * (1 - t), y + flow[..., 1] * (1 - t), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); return a * (1 - t) + b * t


def drawn_out(P, times):
    """P: pictures. times: where in them each wanted picture lies."""
    D = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); g = [(np.clip(cv2.GaussianBlur(p[..., 0] + p[..., 1] * .4, (0, 0), 1.5), 0, 1) * 255).astype(np.uint8) for p in P]; F = {}; out = []
    for t in times:
        i = min(int(t), len(P) - 2); s = t - i
        if i not in F: F[i] = D.calc(g[i], g[i + 1], None)
        out.append(P[i] if s < .02 else between(P[i], P[i + 1], s, F[i]))
    return np.stack(out)


def spread(q, across): n, h, w = q.shape[:3]; down = (n + across - 1) // across; q = np.concatenate([q, np.zeros((down * across - n,) + q.shape[1:], q.dtype)]); return q.reshape(down, across, h, w, -1).transpose(0, 2, 1, 3, 4).reshape(down * h, across * w, -1)
def edge(q, s): h, w = q.shape[1:3]; x, y = np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * s), np.minimum(np.arange(h), np.arange(h)[::-1]) / (h * s); return q * np.clip(np.minimum(x[None], y[:, None]), 0, 1)[None, ..., None]
def write(q, across, out, name):
    """q: heat and cover."""
    q = edge(q, .045); light = np.sqrt(np.clip(q[..., :1] * FULL / RANGE, 0, 1)); s = np.concatenate([light * .15, light * .45, light, np.clip(q[..., 1:2], 0, 1)], -1); cv2.imwrite(os.path.join(out, "T_Fx_%s.png" % name), np.rint(spread(s, across) * 255).astype(np.uint8)); print(name, q.shape, "hottest %.2f" % q[..., 0].max())


def both(kind, k, size, turn=0, solid=False, box=None):
    a = cell(kind, k); h, c = heat(a, solid); q = np.dstack([h, c, a[..., :3].max(-1)])
    if turn: q = np.rot90(q, -1).copy()  # what rose now flies to the right
    if box: H, W = q.shape[:2]; q = q[int(box[1] * H):int(box[3] * H), int(box[0] * W):int(box[2] * W)]
    return cv2.resize(q, size, interpolation=cv2.INTER_AREA if q.shape[0] > size[1] else cv2.INTER_CUBIC)


def bed(out): P = [both("flame", k, (256, 384), box=(0, .12, 1, .95)) for k in range(0, 60, 2)]; P.append(P[0]); write(np.clip(drawn_out(P, np.arange(32) * 30 / 32), 0, 1.25)[..., :2], 8, out, "FireBed")
def flame(out): P = [both("flame", k, (256, 512), box=(0, .0, 1, .95)) for k in range(0, 60, 2)]; P.append(P[0]); write(np.clip(drawn_out(P, np.arange(32) * 30 / 32), 0, 1.25)[..., :2], 8, out, "FireStand")
def tapered(q, wide):
    """Drawn in towards its middle line: wide says how much of its height is left at each place across."""
    h, w = q.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); k = wide(x[0] / w).astype(np.float32); return cv2.remap(q.astype(np.float32), x, (y - h / 2) / k[None] + h / 2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
def step(x, p, q): x = np.clip((x - p) / (q - p), 0, 1); return x * x * (3 - 2 * x)
def tongue(out):
    """Two throws of sixteen: a flame let go of at the left, narrow at its root, that flies on, tears and goes out from behind."""
    takes = []; x = ((np.arange(512) + .5) / 512)[None, :]
    for start in (4, 34):
        P = [tapered(both("flame", (start + i) % 60, (512, 256), turn=1, box=(.06, 0, 1, 1)), lambda u: .16 + .84 * step(u, .02, .46)) for i in range(0, 34, 2)]; Q = drawn_out(P, np.arange(16))
        for i in range(16):
            t = i / 15; reach = .34 + .80 * min(1, t * 2.6); tail = step(t, .30, 1.12); hold = step(reach - x, 0, .20) * np.where(tail > .01, step(x - tail, -.05, .20), 1); w = np.clip(Q[i, ..., 0], 0, 1.3) ** 1.5 * hold; bite = step(t, .42, 1.05) * .62; w = np.clip(w - bite * (.55 + .45 * np.clip(1 - w, 0, 1)), 0, None) * (1 + .8 * bite) * (1.25 - .30 * t); Q[i, ..., 0] = w; Q[i, ..., 1] = np.clip(w * .5, 0, .45)
        takes.append(Q)
    write(np.clip(np.concatenate(takes), 0, 1.25)[..., :2], 4, out, "FireTongue")
def comet(out):
    """The bolt in the air: the foot of the flame is its head, and all the rest streams out behind. It flies to the right; its nose is three tenths of the picture right of the middle."""
    x = ((np.arange(512) + .5) / 512)[None, :]; y = ((np.arange(256) + .5) / 128 - 1)[:, None]; P = []
    for k in list(range(0, 60, 2)) + [0]:
        a = cell("flame", k); h, c = heat(a, False); q = np.rot90(np.dstack([h, c, h]), 1).copy(); H, W = q.shape[:2]; q = cv2.resize(q[:, int(.12 * W):int(.97 * W)], (440, 256), interpolation=cv2.INTER_AREA); q = np.concatenate([q, np.repeat(q[:, -1:], 72, 1)], 1).astype(np.float32); q = tapered(q, lambda u: .30 + .62 * np.clip(u / .8, 0, 1))
        r = np.sqrt((np.maximum(x - .70, 0) / .175) ** 2 + (y / .50) ** 2); nose = np.where(x > .70, 1 - step(r, .72, 1.05), 1); core = np.exp(-(((x - .77) / np.where(x > .77, .055, .16)) ** 2 + (y / .27) ** 2) * 1.3); q[..., 0] = np.clip(q[..., 0], 0, 1.3) ** 1.4 * nose * (.60 + .65 * step(x, .15, .75)) + core * .62 * (.75 + .5 * np.clip(q[..., 0], 0, 1)); P.append(q)
    Q = np.clip(drawn_out(P, np.arange(32) * 30 / 32), 0, 1.25); Q[..., 1] = np.clip(Q[..., 0] * .5, 0, .5); write(Q[..., :2], 4, out, "FireComet")
def blast(out, kind="burst", name="FireBlast"):
    """A burst from the first tongue to the last smoke. The first two pictures are left out: they are one white disc."""
    P = [both(kind, k, (512, 512), solid=True, box=(.10, .10, .90, .90)) for k in range(2, 25)]; u = np.arange(64) / 63; Q = drawn_out(P, u ** .86 * 21.9); grey = Q[..., 2].copy(); u = u[:, None, None]
    Q[..., 0] = np.clip(Q[..., 0] * (1.15 - .25 * u), 0, 1.22); Q[..., 1] *= 1 - np.clip((u - .52) / .48, 0, 1) ** 1.3; write(Q[..., :2], 8, out, name)
    shade = np.where(Q[..., 0] > .10, .25, np.clip(grey / .42, .12, 1)); s = spread(np.stack([cv2.resize(cv2.GaussianBlur(f.astype(np.float32), (0, 0), 1.2), (256, 256), interpolation=cv2.INTER_AREA) for f in shade])[..., None], 8)[..., 0]; cv2.imwrite(os.path.join(out, "T_Fx_%s.png" % ("FireShade" if name == "FireBlast" else name + "Shade")), np.rint(s * 255).astype(np.uint8))
def great(out): blast(out, "big", "FireGreat")


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for n in sys.argv[2:] or ["bed", "tongue", "comet", "blast"]: globals()[n](out)
