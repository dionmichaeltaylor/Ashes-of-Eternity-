"""Host-side integration tests. Run with normal Python, Pillow and Blender on PATH."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from PIL import Image

from compare import compare
from swatch import report


ROOT = Path(__file__).resolve().parent


def blender(*args):
    run = subprocess.run([os.environ.get('BLENDER', 'blender'), '-b', '--factory-startup',
                          '--disable-autoexec', '-t', '2', '--python-exit-code', '1', *args],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if run.returncode:
        raise AssertionError(run.stdout[-1600:])


class Studio(unittest.TestCase):
    def test_views(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            refs = dict(heightCm=210, approvalRecord='test', rightsRecord='test',
                        landmarks=['test'], views={})
            for view in ('front', 'side', 'rear', 'threeQuarter'):
                Image.new('RGB', (100, 220), 'white').save(root / (view + '.png'))
                refs['views'][view] = dict(file=view + '.png', topY=5, floorY=215,
                                           axisX=50, points={'test': [50, 110]})
            spec = root / 'refs.json'
            spec.write_text(json.dumps(refs))
            blender('--python', ROOT/'reference.py', '--', spec, root/'work')
            stats = json.loads((root/'work/landmarks.json').read_text())
            self.assertEqual(stats['side']['test']['heightCm'], 105)
            capture = dict(objects=['Cube'], samples=1, views=[
                {'id': name, 'from': direction, 'center': [0, 0, 0],
                 'span': 4, 'size': [64, 64], 'frames': [1]}
                for name, direction in [('front', [0, -1, 0]), ('angle', [1, -1, 1])]])
            capture['lighting'] = json.loads((ROOT/'views.template.json').read_text())['lighting']
            capture['views'][0]['regions'] = {'left':[20,20,30,30], 'right':[34,20,44,30]}
            spec.write_text(json.dumps(capture))
            blender(root/'work/artist.blend', '--python', ROOT/'capture.py', '--',
                    spec, root/'renders')
            paths = sorted((root/'renders').glob('*.png'))
            self.assertEqual(len(paths), 8)
            rows = report(root/'renders')
            self.assertEqual(len(rows), 2)
            values = [r['regions']['left']['median'] for r in rows.values()]
            self.assertGreater(values[0], values[1])
            self.assertEqual(len(next(iter(rows.values()))['pairs']), 1)
            for p in paths:
                with Image.open(p) as image:
                    self.assertEqual(image.getchannel('A').getextrema(), (0, 255))
            compare(paths[:4], root/'proof.png')
            with self.assertRaises(ValueError):
                compare(paths[:3], root/'absent.png')
            self.assertFalse((root/'absent.png').exists())

    def test_invalid_capture_job(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            spec = root/'input.json'
            for tag, value in [('duplicate','"samples":1,"samples":2'),
                               ('nan','"unused":NaN'), ('overflow','"unused":1e10000'), ('empty','"samples":1')]:
                spec.write_text('{"objects":["Cube"],"views":[],'+value+'}')
                reason = {'duplicate':'duplicate job key', 'empty':'empty capture schedule'}
                with self.subTest(tag), self.assertRaisesRegex(AssertionError, reason.get(tag,'nonfinite job number')):
                    blender('--python', ROOT/'capture.py', '--', spec, root/tag)
                self.assertFalse((root/tag/'capture.json').exists())
