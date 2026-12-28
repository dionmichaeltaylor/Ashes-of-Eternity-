#!/usr/bin/env python3
"""Check exact original SFX asset hashes and PCM metadata without regeneration."""
import array
import hashlib
import json
import pathlib
import sys
import wave

ROOT = pathlib.Path(__file__).resolve().parents[2]
BANK = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "crypt/art/audio"
manifest = json.loads((BANK / "SFX_MANIFEST.json").read_text())
assert manifest["status"] == "ORIGINAL NON-MUSICAL SYNTHESIZED SFX"
assets = manifest["assets"]
assert len(assets) == 27 and len({entry["file"] for entry in assets}) == 27
names = {entry["file"] for entry in assets}
assert names == {file.name for file in BANK.iterdir() if file.suffix in (".wav", ".ogg")}
wav_count = 0
for entry in assets:
    name = entry["file"]
    file = BANK / name
    data = file.read_bytes()
    assert hashlib.sha256(data).hexdigest() == entry["sha256"], f"Hash mismatch: {name}"
    if name.endswith(".wav"):
        wav_count += 1
        with wave.open(str(file), "rb") as stream:
            assert stream.getnchannels() == entry["channels"] == 1, name
            assert stream.getsampwidth() == 2, name
            assert stream.getframerate() == entry["sample_rate_hz"], name
            assert stream.getnframes() == entry["samples"], name
            samples = array.array("h", stream.readframes(stream.getnframes()))
            if sys.byteorder != "little":
                samples.byteswap()
            assert max(abs(sample) for sample in samples) < 20000, f"Source clipping/headroom: {name}"
    else:
        assert name == "greyhaven_wind.ogg" and data[:4] == b"OggS", f"Unexpected ambience source: {name}"
assert wav_count == 26
print("SFX ASSET VALIDATION PASS: 27 exact SHA-256 assets, 26 mono PCM16 WAV metadata/headroom checks and one Ogg container")
