"""Bakes into game files.   python3 prep.py BAKE_DIR name"""
import sys, os, json, shutil, numpy as np, cv2
B, N = sys.argv[1:3]; A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../crypt/art/'); rnd = np.random.default_rng(5)
def imp(n, mode=2, mip=False, normal=0): open(A+n+'.import', 'w').write(f'[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://art/{n}"\n\n[params]\n\ncompress/mode={mode}\ncompress/high_quality=true\ncompress/lossy_quality=0.8\ncompress/hdr_compression=1\ncompress/normal_map={normal}\ncompress/channel_pack=0\nmipmaps/generate={str(mip).lower()}\nmipmaps/limit=-1\nroughness/mode=0\nprocess/fix_alpha_border=false\nprocess/premult_alpha=false\nprocess/size_limit=0\ndetect_3d/compress_to=0\n')
pk = lambda a: np.clip(np.sqrt(np.clip(a, 0, 8)/8)*255+rnd.random(a.shape)-.5, 0, 255).astype(np.uint8)
def fill(a, it=5): # thin beams get almost no picture of their own, so what is next to nothing takes its neighbour's light
    a = a.astype(np.float32); m = (a.sum(-1) > .006).astype(np.float32); k = np.ones((3, 3), np.float32)
    for _ in range(it): w = cv2.filter2D(m, -1, k); b = cv2.filter2D(a*m[..., None], -1, k); f = (m == 0) & (w > 0); a[f] = (b[f]/w[f][:, None])*.92; m[f] = 1
    return a
def soft(a, r=5): g = np.sqrt(np.maximum(a, 0)).astype(np.float32); g = cv2.bilateralFilter(g, r, .09, 1.8); return g*g
moon = np.load(f'{B}/{N}_moon.npy'); lamp, fire = [np.load(f'{B}/{N}_{k}.npy') for k in ('glow', 'fire')]; g = lambda a: a@np.float32([.3, .5, .2]); two = np.dstack([soft(g(lamp)), soft(g(fire)), np.zeros(moon.shape[:2], np.float32)]); moon = soft(fill(moon), 3); print(N, 'p99.5 moon', np.percentile(moon, 99.5), 'lamp', np.percentile(two[..., 0], 99.5), 'fire', np.percentile(two[..., 1], 99.5), 'medians', np.median(moon), np.median(two[..., 0]), np.median(two[..., 1]))
cv2.imwrite(A+f'{N}_moon.png', pk(moon)[..., ::-1]); cv2.imwrite(A+f'{N}_fire.png', pk(two)[..., ::-1]); imp(f'{N}_moon.png'); imp(f'{N}_fire.png')
J = json.load(open(f'{B}/{N}.json')); b = J['bounds']; fl = np.load(f'{B}/{N}_floor.npy'); X0, Z0, X1, Z1 = b[0]-3, b[1]-3, b[2]+3, b[3]+3; J['probe'] = [X0, Z0, X1-X0, Z1-Z0]; W = 256 if X1-X0 > Z1-Z0 else int(256*(X1-X0)/(Z1-Z0)); H = int(W*(Z1-Z0)/(X1-X0)); S = moon.shape[0]
keep = (fl[:, 0] > X0-1) & (fl[:, 0] < X1+1) & (-fl[:, 1] > Z0-1) & (-fl[:, 1] < Z1+1); fl = fl[keep]
for k, a in (('moon', moon), ('fire', two)):
    bl = cv2.blur(np.minimum(a, 3.4), (5, 5)); C = bl[np.clip(S-1-fl[:, 3].astype(int), 0, S-1), np.clip(fl[:, 2].astype(int), 0, S-1)]; num, den = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32); px, py = np.clip(((fl[:, 0]-X0)/(X1-X0)*W).astype(int), 0, W-1), np.clip(((-fl[:, 1]-Z0)/(Z1-Z0)*H).astype(int), 0, H-1); np.add.at(num, (py, px), C); np.add.at(den, (py, px), 1); s = .55*W/(X1-X0); q = np.zeros_like(num)
    for sc in (s, s*2.5, s*8, s*30): nb, db = cv2.GaussianBlur(num, (0, 0), sc), cv2.GaussianBlur(den, (0, 0), sc); ok = (q.sum(2) == 0) & (db > 2e-4); q[ok] = nb[ok]/db[ok][:, None]
    q = cv2.GaussianBlur(q, (0, 0), 1.2); cv2.imwrite(A+f'{N}_probe_{k}.png', pk(q)[..., ::-1]); imp(f'{N}_probe_{k}.png', 0)
X, Z = np.meshgrid(X0+(np.arange(W)+.5)/W*(X1-X0), Z0+(np.arange(H)+.5)/H*(Z1-Z0)); D = np.zeros((H, W, 3))
for l in J['lights']: v = np.stack([l[0]-X, np.full_like(X, max(l[1]-1.2, .4)), l[2]-Z], -1); D += v/((v**2).sum(-1, keepdims=True)+.3)**1.6*l[3]
D /= np.linalg.norm(D, axis=-1, keepdims=True); cv2.imwrite(A+f'{N}_probe_dir.png', (D*127.5+127.5).astype(np.uint8)[..., ::-1]); imp(f'{N}_probe_dir.png', 0)
json.dump(J, open(A+f'{N}.json', 'w')); shutil.copy(f'{B}/{N}.bin', A); shutil.copy(f'{B}/{N}.glb', A)
if os.path.exists(f'{B}/{N}_mask.png'): shutil.copy(f'{B}/{N}_mask.png', A); imp(f'{N}_mask.png', 0, True)
print('ok', W, H)
