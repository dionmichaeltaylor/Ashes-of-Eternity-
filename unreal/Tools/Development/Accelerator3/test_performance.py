import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from performance import COLUMNS


class Performance(unittest.TestCase):
    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp)/'perf.csv'
            cmd = [sys.executable, Path(__file__).with_name('performance.py'), file,'A','B']
            values = [14, 15, 16, 16.5, 7, 5, 9, 1024, 0]
            for index, change, expected in [(0,14,0), (3,21,1), (6,0,1), (2,'NaN',2), (3,16.68,1), (8,5,2)]:
                with file.open('w',newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(['Date','Label','Editor','Width','Height',
                                     'ScreenPercentage','Frames',*COLUMNS])
                    for label in ['A','B']:
                        for i in range(3):
                            sample = values.copy()
                            if label == 'B' and i == 1:
                                sample[index] = change
                            writer.writerow([i,label,'no',1920,1080,100,300,*sample])
                r = subprocess.run(cmd, capture_output=True, text=True)
                self.assertEqual(r.returncode, expected, r.stderr)
