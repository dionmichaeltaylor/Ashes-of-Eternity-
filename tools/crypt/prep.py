"""Turns the bakes, renders and source pictures into game files.  python3 prep.py CRYPT_BAKE MENU_RENDERS MODELS TEXTURES [part]"""
import sys, os, json, shutil, numpy as np, cv2
BAKE, MENU, MODELS, TEX = sys.argv[1:5]; PART = sys.argv[5] if len(sys.argv) > 5 else 'all'; A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../crypt/art/'); os.makedirs(A, exist_ok=True); rnd = np.random.default_rng(5)
def imp(n, mode=2, mip=True, normal=0, hq=True, border=True):  # how Godot should store each picture
    open(A + n + '.import', 'w').write(f'[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://art/{n}"\n\n[params]\n\ncompress/mode={mode}\ncompress/high_quality={str(hq).lower()}\ncompress/lossy_quality=0.8\ncompress/hdr_compression=1\ncompress/normal_map={normal}\ncompress/channel_pack=0\nmipmaps/generate={str(mip).lower()}\nmipmaps/limit=-1\nroughness/mode=0\nprocess/fix_alpha_border={str(border).lower()}\nprocess/premult_alpha=false\nprocess/size_limit=0\ndetect_3d/compress_to=0\n')
def tile(n, f0, o=6, seed=0, p=.5):  # noise that repeats without a seam
    r = np.random.default_rng(seed); s = np.zeros((n, n), np.float32); a = 1.
    for i in range(o):
        f = f0 * 2 ** i
        if f > n // 2: break
        g = r.random((f, f)).astype(np.float32); g = np.pad(g, 2, mode='wrap'); k = n / f; m = np.float32([[1 / k, 0, 2 - .5 + .5 / k], [0, 1 / k, 2 - .5 + .5 / k]]); s += a * cv2.warpAffine(g, m, (n, n), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP); a *= p
    s -= s.min(); return s / s.max()
def nrm(h, k): x = np.roll(h, 1, 1) - np.roll(h, -1, 1); y = np.roll(h, -1, 0) - np.roll(h, 1, 0); z = np.full_like(h, 1 / k); l = np.sqrt(x * x + y * y + z * z); return (np.stack([z / l, y / l, x / l], -1) * 127.5 + 127.5).astype(np.uint8)
if PART in ('all', 'room'):
    pk = lambda a: np.clip(np.sqrt(np.clip(a, 0, 8) / 8) * 255 + rnd.random(a.shape) - .5, 0, 255).astype(np.uint8)
    L = {}
    for k in ('moon', 'fire'):
        a = np.load(f'{BAKE}/{k}.npy'); L[k] = a; g = np.sqrt(a); g = cv2.bilateralFilter(g.astype(np.float32), 5, .07, 1.6); g = cv2.medianBlur(g, 3); cv2.imwrite(A + f'lm_{k}.png', pk((g * g))[..., ::-1]); imp(f'lm_{k}.png', 0, False); print(k, 'brightest', np.percentile(a, 99.9))
    # the light a body standing on each patch of floor would get
    fl = np.load(BAKE + '/floor.npy'); J = json.load(open(BAKE + '/crypt.json')); W, H = 96, 76; X, Z = np.meshgrid(-12 + (np.arange(W) + .5) / W * 24, -10 + (np.arange(H) + .5) / H * 19)
    for k in ('moon', 'fire'):
        P = np.array([[f[0], -f[1]] for f in fl]); C = []; S = []
        for f in fl:
            r = max(2, int(f[4])); q = L[k][int(f[3]) - r:int(f[3]) + r, int(f[2]) - r:int(f[2]) + r].reshape(-1, 3); C.append(np.minimum(q.mean(0), 3.2) if len(q) else np.zeros(3))
        C = np.array(C); d = np.hypot(X[..., None] - P[:, 0], Z[..., None] - P[:, 1]); w = np.exp(-(d / .85) ** 2) + 1e-9; o = (w @ C) / w.sum(-1, keepdims=True); cv2.imwrite(A + f'probe_{k}.png', pk(o)[..., ::-1]); imp(f'probe_{k}.png', 0, False)
    D = np.zeros((H, W, 3))
    for l in J['lights']: v = np.stack([l[0] - X, np.full_like(X, max(l[1], .6) - 1.0), l[2] - Z], -1); D += v / ((v ** 2).sum(-1, keepdims=True) + .3) ** 1.6 * l[3]
    D /= np.linalg.norm(D, axis=-1, keepdims=True); cv2.imwrite(A + 'probe_dir.png', (D * 127.5 + 127.5).astype(np.uint8)[..., ::-1]); imp('probe_dir.png', 0, False)
    shutil.copy(BAKE + '/crypt.glb', A); shutil.copy(BAKE + '/crypt.json', A)
if PART in ('all', 'tex'):
    for n in ('crack', 'rock'): shutil.copy(f'{TEX}/{n}.webp', A); shutil.copy(f'{TEX}/{n}_n.webp', A); imp(n + '.webp'); imp(n + '_n.webp', normal=1)
    for n in ('bark', 'blood'): shutil.copy(f'{TEX}/{n}.webp', A); imp(n + '.webp')
    for n in ('smoke', 'explosion'): shutil.copy(f'{TEX}/{n}.webp', A); imp(n + '.webp')
    N = np.stack([tile(512, 4, 7, 1), tile(512, 5, 7, 2), tile(512, 4, 7, 3)], -1); eq = lambda a: np.interp(a, np.quantile(a, np.linspace(0, 1, 65)), .5 + .5 * np.sign(np.linspace(-1, 1, 65)) * np.abs(np.linspace(-1, 1, 65)) ** 1.25); N = np.stack([eq(N[..., i]) for i in range(3)], -1); cv2.imwrite(A + 'noise.png', (N * 255).astype(np.uint8)); imp('noise.png', 0)
    y, x = np.mgrid[0:64, 0:64]; r = np.hypot(x - 31.5, y - 31.5) / 32; s = np.clip(np.exp(-r * r * 6) - .0025, 0, 1); s = np.clip(s + .6 * np.exp(-r * r * 40), 0, 1); cv2.imwrite(A + 'spark.png', np.dstack([np.full((64, 64, 3), 255), s * 255]).astype(np.uint8)); imp('spark.png', 0)
    # flesh: wet folds with veins under the skin
    a, b, c = tile(512, 5, 6, 11), tile(512, 9, 6, 12), tile(512, 3, 5, 13); fold = 1 - np.abs(a - .5) * 2; vein = np.clip(1 - np.abs(b - .5) * 26, 0, 1); h = fold ** 2 * .9 + b * .35 + vein * .28; col = np.stack([.10 + .10 * c, .055 + .08 * a * c, .30 + .34 * fold * (.6 + .4 * c)], -1) * (.55 + .7 * fold[..., None]) + vein[..., None] * np.array([.09, .0, .06]); cv2.imwrite(A + 'flesh.webp', (np.clip(np.sqrt(np.clip(col, 0, 1)) * .92, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90]); cv2.imwrite(A + 'flesh_n.webp', nrm(cv2.GaussianBlur(h, (0, 0), 1.2), 26), [cv2.IMWRITE_WEBP_QUALITY, 92]); imp('flesh.webp'); imp('flesh_n.webp', normal=1)
    # cloth: a woven red with a worn border and a black sun, repeating along its length
    y, x = np.mgrid[0:512, 0:512] / 512.; w = .5 + .25 * np.sin(x * 512 * .9) * np.sin(y * 512 * .9) + .25 * np.sin((x + y) * 512 * .45); g, q = tile(512, 4, 7, 21), tile(512, 10, 6, 22); e = np.minimum(x, 1 - x); bd = ((e > .055) & (e < .085)) | ((e > .10) & (e < .108)); r = np.hypot(x - .5, y - .5); an = np.arctan2(y - .5, x - .5); sun = ((r > .150) & (r < .185)) | ((r > .20) & (r < .20 + .055 * (1 - np.abs(((an / np.pi * 8) % 1) - .5) * 2))); m = np.clip((bd | sun).astype(np.float32) * (.35 + 1.1 * q), 0, 1)[..., None]; col = np.array([.030, .022, .235]) * (.55 + .8 * g[..., None]) * (1 - m) + np.array([.06, .15, .23]) * m; col *= .72 + .4 * w[..., None]; cv2.imwrite(A + 'cloth.webp', (np.clip(np.sqrt(col), 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90]); cv2.imwrite(A + 'cloth_n.webp', nrm((w * .10 + q * .5 + m[..., 0] * .08).astype(np.float32), 9), [cv2.IMWRITE_WEBP_QUALITY, 90]); imp('cloth.webp'); imp('cloth_n.webp', normal=1)
    for f, n in (('grenze-gotisch/files/grenze-gotisch-latin-600-normal.woff2', 'title'), ('alegreya-sans/files/alegreya-sans-latin-700-normal.woff2', 'body')): shutil.copy('/tmp/b/node_modules/@fontsource/' + f, A + n + '.woff2')
    for n in ('moves.bin', 'moves.json'): shutil.copy(f'{TEX}/{n}', A)
    for k in ('HuskMan', 'HuskWoman', 'HuskOld', 'Burst', 'Crusher'): shutil.copy(f'{MODELS}/{k}/{k}.glb', A)
if PART in ('all', 'menu'):
    import bpy
    def load(p): i = bpy.data.images.load(os.path.abspath(p)); w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1].copy()
    en = lambda a: np.clip(np.sqrt(np.clip(a, 0, 4) / 4) * 255 + rnd.random(a.shape) - .5, 0, 255).astype(np.uint8)
    for n in ('castle', 'knight'):
        r, f = load(f'{MENU}/{n}_red.exr'), load(f'{MENU}/{n}_flash.exr'); al = np.clip(r[..., 3:] * 255, 0, 255).astype(np.uint8); lum = en(f[..., :3] @ np.float32([.3, .5, .2]))[..., None]; cv2.imwrite(A + f'menu_{n}.png', np.concatenate([en(r[..., :3])[..., ::-1], al], -1)); imp(f'menu_{n}.png', 0, True, border=False)
        if n == 'castle': cv2.imwrite(A + 'menu_castle_bolt.png', lum[..., 0]); imp('menu_castle_bolt.png', 0)
        else: cv2.imwrite(A + 'menu_knight_void.png', np.concatenate([en(load(f'{MENU}/knight_void.exr')[..., :3])[..., ::-1], lum], -1)); imp('menu_knight_void.png', 0, True, border=False)
