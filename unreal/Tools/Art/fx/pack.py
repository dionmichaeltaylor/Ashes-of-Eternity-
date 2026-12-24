"""Runs the two simulations and lays their frames out in 8 x 8 sheets.  python3 pack.py out_folder"""
import subprocess, sys, os, numpy as np, cv2
O = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); W = '/tmp/fxsim'; os.makedirs(W, exist_ok=True); os.makedirs(O, exist_ok=True)
for n in ('fire', 'splash'): subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', H+f'/{n}.c', '-o', W+'/'+n, '-lm'])
def sheet(films, ch): f = np.concatenate([np.fromfile(x, np.uint8).reshape(-1, 256, 256, ch) for x in films]); assert len(f) == 64, len(f); return f.reshape(8, 8, 256, 256, ch).transpose(0, 2, 1, 3, 4).reshape(2048, 2048, ch)
for name, runs, each in (('burst', (1, 4), 32), ('lick', (2, 5, 7, 9), 16)):
    fs = []
    for s in runs: fs.append(f'{W}/{name}{s}.raw'); subprocess.check_call([W+'/fire', {'lick': 'tongue'}.get(name, name), str(s), str(each), fs[-1]])
    a = sheet(fs, 2); cv2.imwrite(f'{O}/T_Fx_{name.title()}.png', np.dstack([a[..., 0]*0, a[..., 1], a[..., 0]]))
fs = []
for s in (3, 8, 11, 17): fs.append(f'{W}/sp{s}.raw'); subprocess.check_call([W+'/splash', str(s), '16', fs[-1]])
a = sheet(fs, 4); cv2.imwrite(O+'/T_Fx_Splash.png', a[..., [2, 1, 0, 3]])
subprocess.check_call([sys.executable, H+'/marks.py', O+'/T_Fx_Marks.png'])
