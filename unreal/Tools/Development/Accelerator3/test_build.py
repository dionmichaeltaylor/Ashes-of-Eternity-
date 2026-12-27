import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from creature import full_chain, WORKER, check_dependencies


HERE = Path(__file__).resolve().parent
BLENDER = os.environ.get('BLENDER', 'blender')


class Builds(unittest.TestCase):
    def test_mips(self):
        self.assertEqual(full_chain(1, 1, 4, 16), 16)
        self.assertEqual(full_chain(8, 8, 4, 16), 112)
        self.assertEqual(full_chain(3, 5, 1, 4), 72)

    def test_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source = root/'linked.blend'
            source.write_bytes(b'fixture')
            (root/'stage.json').write_text(json.dumps(dict(dependencies=[str(source)])))
            with self.assertRaises(ValueError):
                check_dependencies(root, root, [])
            check_dependencies(root, root, ['linked.blend'])
            source.unlink()
            with self.assertRaises(FileNotFoundError):
                check_dependencies(root, root, ['linked.blend'])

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
            alt = root/'alternate.json'
            alt.write_text('{}')
            job['dependencies'].append(alt.name)
            path.write_text(json.dumps(job))
            cold = run('cold')
            warm = run('warm')
            print('Seconds cold/warm', cold['seconds'], warm['seconds'])
            self.assertFalse(cold['cacheHit'])
            self.assertTrue(warm['cacheHit'])
            self.assertEqual(cold['levels'], warm['levels'])
            registry = root/'registry.json'
            registry.write_text('{"scope":"/Game","assets":[]}')
            cmd = [sys.executable, HERE/'inventory.py', root/'warm', registry]
            plan = json.loads(subprocess.check_output(cmd))
            rows = [dict(package=p,name=p.split('/')[-1],referencers=[],**{'class':'/Script/Engine.'+c})
                    for p,c in plan['expected'].items()]
            registry.write_text(json.dumps(dict(scope='/Game', assets=rows)))
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 1)
            self.assertEqual(subprocess.run(cmd+['--imported'], capture_output=True).returncode, 0)
            rows[0]['referencers'] = ['/Game/Outside']
            rows[-1]['class'] = '/Script/Engine.StaticMesh'
            registry.write_text(json.dumps(dict(scope='/Game', assets=rows)))
            invalid = subprocess.run(cmd+['--imported'],capture_output=True,text=True)
            self.assertEqual(invalid.returncode, 1)
            self.assertIn('wrong class', invalid.stdout)
            self.assertIn('external referencer', invalid.stdout)
            with self.subTest('same files in different roles must not reuse the cache'):
                swapped = dict(job, scene=job['config'], config=job['scene'])
                path.write_text(json.dumps(swapped))
                run('swapped', 2)
            with self.subTest('config exchanged with a same-extension dependency'):
                switched = dict(job, config=alt.name, dependencies=[dep.name,job['config']])
                path.write_text(json.dumps(switched))
                run('wrong_config', 2)
            for tag, invalid in [('nan', float('nan')), ('infinite', float('inf'))]:
                with self.subTest(tag):
                    job['limits']['bytes'] = invalid
                    path.write_text(json.dumps(job))
                    run(tag, 2)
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
