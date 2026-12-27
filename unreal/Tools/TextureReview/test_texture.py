import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parent


class TextureTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = json.loads((ROOT / 'example.json').read_text())
        self.image = Image.new('RGB', (4, 4), (128, 128, 255))

    def check(self, code, phrase):
        self.image.save(self.root / 'candidate.png')
        (self.root / 'map.json').write_text(json.dumps(self.data))
        before = {p: p.read_bytes() for p in self.root.iterdir()}
        result = subprocess.run([sys.executable, ROOT / 'texture.py', 'map.json'],
                                text=True, capture_output=True, cwd=self.root)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        self.assertIn(phrase, result.stdout + result.stderr)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.iterdir()})

    def test_normal(self):
        self.check(0, '"suspect_normals": 0')
        self.image.putpixel((1, 1), (128, 128, 0))
        self.check(1, '"suspect_normals": 1')

    def test_mask(self):
        self.image = Image.new('L', (4, 4), 0)
        self.data.update(role='mask')
        self.image.putpixel((0, 1), 255)
        self.check(1, 'x edge')
        self.data.update(tileable=False)
        self.check(0, '"metrics": {}')

    def test_color(self):
        self.data.update(role='color')
        self.check(1, 'sRGB')
        self.data.update(space='sRGB', width=5)
        self.check(1, 'dimensions')

    def test_metadata(self):
        self.data['license'] = 'pending'
        self.check(2, 'license')
        self.data.update(license='test', file='../candidate.png')
        self.check(2, 'sibling')

    def test_invalid_png(self):
        (self.root / 'candidate.png').write_bytes(b'invalid')
        (self.root / 'map.json').write_text(json.dumps(self.data))
        result = subprocess.run([sys.executable, ROOT / 'texture.py', 'map.json'],
                                text=True, capture_output=True, cwd=self.root)
        self.assertEqual(result.returncode, 2)
        self.assertIn('input_error', json.loads(result.stderr))

    def test_y_seam_and_length(self):
        self.image.putpixel((1, 0), (128, 128, 128))
        self.check(1, 'y edge')
        self.check(1, '"suspect_normals": 1')

    def test_non_power_of_two(self):
        self.data.update(width=5)
        self.image = Image.new('RGB', (5, 4), (128, 128, 255))
        self.check(0, 'non-power-of-two')
