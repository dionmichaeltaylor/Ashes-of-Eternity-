import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image


class MaskChecks(unittest.TestCase):
    def test_offsets(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            job = dict(id='Test', regions=dict(detail=[2,2,8,8]))
            for name, x in [('concept',2), ('current',3), ('r2',4), ('candidate',2)]:
                image = Image.new('L', (10,10), 0)
                image.paste(255, (x,2,x+4,8))
                job[name] = name+'.png'
                image.save(root/job[name])
            spec = root/'masks.json'
            spec.write_text(json.dumps(dict(views=[job])))
            cmd = [sys.executable, Path(__file__).with_name('silhouette.py'), spec]
            result = json.loads(subprocess.check_output(cmd))['Test']
            self.assertEqual(result['full']['current']['iou'], .6)
            self.assertEqual(result['detail']['current']['meanEdgeOffsetPx'], 1)
            self.assertEqual(result['full']['r2']['missingPixels'], 12)
            self.assertEqual(result['full']['candidate']['iou'], 1)
            Image.new('L',(10,10),255).save(root/job['candidate'])
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode, 2)
