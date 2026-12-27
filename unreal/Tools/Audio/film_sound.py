"""The sound of a film, put together from what the game wrote down while it was taken (UAOEAudioSubsystem::KeepScore): every sound with its moment, loudness, pitch, distance and side.
A film is taken slower than it plays, so its sound cannot be recorded along with it. Nothing is added here and nothing left out.
    python3 film_sound.py story_warrior_sound.csv OUT.wav SECONDS [--from S]
"""
import csv, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ART = os.path.join(HERE, "..", "..", "SourceArt")
SR = 48000
known = {}


def load(name):
    if name not in known:
        path = next((p for p in (os.path.join(ART, d, name + ".wav") for d in ("Audio", "Cinematic")) if os.path.exists(p)), None)
        known[name] = None if path is None else np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True).stdout, np.float32).reshape(-1, 2).copy()
        if path is None:
            print("not here:", name)
    return known[name]


def curve(n, points):
    """points: moment, loudness to reach, seconds to get there."""
    out = np.zeros(n, np.float32); now, at = 0.0, 0
    for i, (t, goal, secs) in enumerate(points):
        a = min(n, int(t * SR)); out[at:a] = now; b = min(n, a + max(1, int(secs * SR))); end = min(b, int(points[i + 1][0] * SR)) if i + 1 < len(points) else b
        out[a:end] = now + (goal - now) * (np.arange(end - a) / max(1, b - a)); now = now + (goal - now) * (end - a) / max(1, b - a) if end < b else goal; at = end
    out[at:] = now
    return out


def bed(mix, name, points, since):
    w = load(name)
    if w is None: return
    n = len(mix); a = min(n, int(since * SR)); mix[a:] += np.resize(w, (n - a, 2)) * curve(n, points)[a:, None] if n > a else 0


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]; start = float(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 0.0
    if "--from" in sys.argv: args.remove(sys.argv[sys.argv.index("--from") + 1])
    rows = list(csv.DictReader(open(args[0]))); secs = float(args[2]) + start; n = int(secs * SR); mix = np.zeros((n, 2), np.float32); beds = {}
    f = lambda r, k: float(r[k])
    voices = []
    for r in rows:
        t = f(r, "time")
        if t >= secs: continue
        if r["kind"] in ("at", "voice"):
            w = load(r["name"])
            if w is None: continue
            pitch = f(r, "pitch")
            if abs(pitch - 1) > 0.004:
                at = np.arange(0, len(w) - 1, pitch); i = at.astype(int); g = (at - i)[:, None].astype(np.float32); w = w[i] * (1 - g) + w[i + 1] * g
            loud = f(r, "volume") * (float(np.clip(1 - (f(r, "distance") - 350) / 3600, 0, 1)) if r["kind"] == "at" else 1.0)
            side = f(r, "right") * 0.8 if r["kind"] == "at" else 0.0; pan = np.array([np.cos((side + 1) * np.pi / 4), np.sin((side + 1) * np.pi / 4)], np.float32) * (2 ** 0.5 if r["kind"] == "voice" else 1.0)
            a = int(t * SR); e = min(n, a + len(w)); mix[a:e] += (w[:e - a] if r["kind"] == "voice" else w[:e - a].mean(1, keepdims=True)) * loud * pan
            if r["kind"] == "voice": voices.append((t, t + len(w) / SR))
        elif r["kind"] == "layer":
            beds.setdefault(("layer", r["name"]), []).append((t, f(r, "volume"), max(0.02, f(r, "seconds"))))
        else:
            for key in [k for k in beds if k[0] == r["kind"]]:  # what played before fades out under it
                beds[key].append((t, 0.0, max(0.02, f(r, "seconds"))))
            beds.setdefault((r["kind"], r["name"]), []).append((t, f(r, "volume"), max(0.02, f(r, "seconds"))))
    for (kind, name), points in beds.items():
        if kind == "music":
            level = max(p[1] for p in points)
            for a, e in voices:  # it makes room for whoever speaks
                points += [(a, level * 0.42, 0.6), (e, level, 1.4)] if any(p[0] <= a and p[1] > 0 for p in points) and not any(p[1] == 0 and p[0] <= a for p in points) else []
            points.sort()
        bed(mix, name, points, points[0][0])
    mix = mix[int(start * SR):]; peak = float(np.abs(mix).max()); print("peak %.2f, loudness %.1f dB, %d sounds" % (peak, 20 * np.log10(np.sqrt((mix ** 2).mean()) + 1e-9), sum(r["kind"] == "at" for r in rows)))
    over = np.abs(mix) > 0.8; mix = np.where(over, np.sign(mix) * (0.8 + 0.2 * np.tanh((np.abs(mix) - 0.8) / 0.2)), mix)  # the engine's own limiter, roughly
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", args[1]], input=mix.astype(np.float32).tobytes())


main()
