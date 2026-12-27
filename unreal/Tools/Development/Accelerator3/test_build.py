import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from creature import full_chain, WORKER


HERE = Path(__file__).resolve().parent
BLENDER = os.environ.get('BLENDER', 'blender')


class Builds(unittest.TestCase):
    def test_mips(self):
        self.assertEqual(full_chain(1, 1, 4, 16), 16)
        self.assertEqual(full_chain(8, 8, 4, 16), 112)
        self.assertEqual(full_chain(3, 5, 1, 4), 72)

    def test_build(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)/'private'
            result = subprocess.run([BLENDER, '-b', '--factory-startup', '--disable-autoexec',
                                     '-t', '2', '--python-exit-code', '1', '--python',
                                     WORKER.with_name('smoke.py'), '--', root],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            self.assertEqual(result.returncode, 0, result.stdout[-1200:])
            job = json.loads((HERE/'example.json').read_text())
            path = root/'job.json'
            path.write_text(json.dumps(job))

            def run(name, code=0):
                dest = root/name
                result = subprocess.run([sys.executable, HERE/'creature.py', path,
                                         '--cache', root/'cache', '--prepare',
                                         '--out', dest, '--blender', BLENDER],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stdout + result.stderr[-1200:])
                if code:
                    self.assertFalse((dest/'plan.json').exists())
                else:
                    plan = json.loads((dest/'plan.json').read_text())
                    self.assertEqual([i['kind'] for i in plan['entries']], ['normal','color','mask'])
                    return json.loads((dest/'report.json').read_text())

            run('missing', 2)
            dep = root/'revision.txt'
            dep.write_text('1')
            cold = run('cold')
            warm = run('warm')
            print('Seconds cold/warm', cold['seconds'], warm['seconds'])
            self.assertFalse(cold['cacheHit'])
            self.assertTrue(warm['cacheHit'])
            self.assertEqual(cold['levels'], warm['levels'])
            job['limits']['bytes'] = 1
            path.write_text(json.dumps(job))
            run('over', 1)
            job['limits']['bytes'] = 20000
            path.write_text(json.dumps(job))
            dep.write_text('2')
            rebuilt = run('rebuild')
            self.assertFalse(rebuilt['cacheHit'])
            (Path(rebuilt['stage'])/'Swatch_LOD0.fbx').write_bytes(b'changed')
            run('drift', 2)
