"""One-command local regression for the isolated tooling. No Unreal changes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
ENCOUNTER = TOOLS/'EncounterReview'
CREATURE = TOOLS/'Creatures'/'CreatureAccelerator'


def commands(temp):
    python = sys.executable
    for name, folder in [('encounter', ENCOUNTER), ('texture', TOOLS/'TextureReview'),
                         ('studio', CREATURE), ('accelerator', HERE)]:
        yield name, folder, [python, '-B', '-m', 'unittest', 'discover', '-v']
    yield 'packet', ENCOUNTER, [python, '-B', 'validate.py', 'example.json']
    yield 'pools', ENCOUNTER, [python, '-B', 'pools.py', 'layers.json']
    yield 'prepare', CREATURE, [os.environ.get('BLENDER','blender'), '-b', '--factory-startup',
                                '--disable-autoexec', '-t', '2', '--python-exit-code', '1',
                                '--python', str(CREATURE/'prepare_smoke.py')]
    yield 'guards', CREATURE, [os.environ.get('BLENDER','blender'), '-b', '--factory-startup',
                               '--disable-autoexec', '-t', '2', '--python-exit-code', '1',
                               '--python', str(CREATURE/'guard_smoke.py')]
    executable = temp/('session.exe' if os.name == 'nt' else 'session')
    yield 'compile', ENCOUNTER, ['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror',
                                 '-pedantic', 'test_encounter.cpp', '-o', str(executable)]
    yield 'session', ENCOUNTER, [str(executable)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('logs', type=Path, help='new private directory for reports')
    args = parser.parse_args()
    args.logs.mkdir(parents=True, exist_ok=False)
    results = {}
    with tempfile.TemporaryDirectory() as folder:
        for key, cwd, cmd in commands(Path(folder)):
            start = time.perf_counter()
            with (args.logs/(key+'.log')).open('x', encoding='utf-8') as log:
                try:
                    code = subprocess.run(cmd, cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
                                          env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1')).returncode
                except OSError as error:
                    print(error, file=log)
                    code = 127
            results[key] = dict(returncode=code, seconds=round(time.perf_counter()-start, 3))
            print(key, results[key], flush=True)
    (args.logs/'results.json').write_text(json.dumps(results, indent=2))
    return int(any(row['returncode'] for row in results.values()))


if __name__ == '__main__':
    sys.exit(main())
