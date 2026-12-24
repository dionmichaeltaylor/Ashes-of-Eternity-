"""Puts the finished menu and interface pictures into the game.  python3 install.py LAYERS LOGO HUD FONTS"""
import cv2, sys, os, shutil, numpy as np
L, G, H, F = sys.argv[1:5]; A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../crypt/art/')
def imp(n, mode, mip=True, border=True): open(A+n+'.import', 'w').write(f'[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://art/{n}"\n\n[params]\n\ncompress/mode={mode}\ncompress/high_quality=true\ncompress/lossy_quality=0.8\ncompress/hdr_compression=1\ncompress/normal_map=0\ncompress/channel_pack=0\nmipmaps/generate={str(mip).lower()}\nmipmaps/limit=-1\nroughness/mode=0\nprocess/fix_alpha_border={str(border).lower()}\nprocess/premult_alpha=false\nprocess/size_limit=0\ndetect_3d/compress_to=0\n')
def put(n, im, mode=2, **k): cv2.imwrite(A+n, im, [cv2.IMWRITE_PNG_COMPRESSION, 9]); imp(n, mode, **k)
r = lambda p: cv2.imread(p, -1)
put('menu_back.png', r(L+'/menu_back.png'), mip=False); put('menu_knight.png', r(L+'/menu_knight.png'), border=False)
for n in ('menu_shards', 'plate', 'plate_hot'): put(n+'.png', r(f'{L}/{n}.png'))
shutil.copy(L+'/menu.json', A)
g = r(G+'/logo.png'); al = g[..., 3:]/255.; put('logo.png', g); w = r(G+'/logo_w.png'); put('logo_w.png', cv2.GaussianBlur(cv2.dilate(cv2.resize(w[..., 0] if w.ndim == 3 else w, (430, 258), interpolation=cv2.INTER_AREA), np.ones((5, 5), np.uint8)), (0, 0), 3), 0)
y, x = np.mgrid[0:256, 0:256]/127.5 - 1; d = np.hypot(x, y); m = np.clip((1.0-d)*40, 0, 1); sh = 1 - .72*np.clip((d-.55)/.45, 0, 1)**1.6
for n in ('hit', 'fire', 'frost', 'earth', 'storm', 'stars', 'step', 'face'):
    c = r(f'{H}/i_{n}.png').astype(float)
    if c.shape[2] == 4: k = c[..., 3:]/255; b = np.stack([30-14*d, 20-8*d, 24-10*d], -1); c = c[..., :3]*k + b*(1-k)
    c = np.clip(c*sh[..., None]*(.92 if n in ('frost', 'earth') else 1.) + 10*np.clip(1-np.hypot(x+.3, y+.5)/.9, 0, 1)[..., None], 0, 255); put(f'ui_{n}.png' if n == 'x' else f'ui_i_{n}.png', np.dstack([c, m*255]).astype(np.uint8), 0)
for n in ('medal', 'bar'): put(f'ui_{n}.png', r(f'{H}/{n}.png'), 0)
shutil.copy(F+'/uncial-antiqua/files/uncial-antiqua-latin-400-normal.woff2', A+'title.woff2'); shutil.copy(F+'/eb-garamond/files/eb-garamond-latin-600-normal.woff2', A+'body.woff2')
for n in ('menu_castle.png', 'menu_castle_bolt.png', 'menu_knight_void.png', 'Sorcerer.glb', 'Sorcerer.glb.import'):
    for e in ('', '.import'):
        if os.path.exists(A+n+e): os.remove(A+n+e)
