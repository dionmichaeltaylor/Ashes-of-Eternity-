"""What loose smoke, mist and breath are cut out of: a cloud that repeats without a seam.   python3 smoke_noise.py OUT
Red: soft cloud. Green: billows, the same with rounded tops and sharp valleys. Blue: another soft cloud, to bend the first two with."""
import cv2, numpy as np, os, sys
N = 512
def cloud(seed, low, fall, high=90):
    g = np.random.default_rng(seed); f = np.hypot(*np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N))
    a = np.where((f >= low) & (f < high), np.maximum(f, 1) ** -fall, 0); z = np.real(np.fft.ifft2(np.fft.fft2(g.normal(size=(N, N))) * a)); return (z - z.mean()) / z.std()
def level(z): r = np.argsort(np.argsort(z.ravel())).reshape(z.shape) / z.size; return .5 + (np.clip(z * .19, -.5, .5)) * .6 + (r - .5) * .4
red = level(cloud(3, 1, 1.9)); blue = level(cloud(9, 1, 2.2, 24))
b = sum(w * np.abs(cloud(20 + i, lo, 1.7, hi)) for i, (w, lo, hi) in enumerate(((1, 2, 5), (.55, 5, 11), (.30, 11, 23), (.17, 23, 47)))); green = 1 - np.clip(b / np.percentile(b, 99), 0, 1)
cv2.imwrite(os.path.join(sys.argv[1], "T_Fx_Smoke.png"), np.rint(np.clip(np.dstack([blue, green, red]), 0, 1) * 255).astype(np.uint8))
