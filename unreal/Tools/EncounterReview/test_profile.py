from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from compile_profile import compile_profile, read


ROOT = Path(__file__).resolve().parent


class Profiles(unittest.TestCase):
    def test_compile(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            subprocess.run([sys.executable, ROOT/'compile_profile.py', ROOT/'example.json',
                            ROOT/'profile.json', path/'fixture.hpp'], check=True)
            (path/'main.cpp').write_text('#include "fixture.hpp"\n'
                'int main(){return !aoe_review::valid(aoe_review::make_Trial());}\n')
            subprocess.run(['g++', '-I', ROOT, '-std=c++17', path/'main.cpp', '-o', path/'test'],
                           check=True)
            subprocess.run([path/'test'], check=True)

    def test_warning(self):
        profile = read(ROOT/'profile.json')
        packet = read(ROOT/'example.json')
        profile['cues']['Test01'][0]['flashes'] = True
        with self.assertRaises(ValueError):
            compile_profile(packet, profile)

    def test_untrusted_identifier(self):
        profile = read(ROOT/'profile.json')
        profile['id'] = 'bad"{}'
        with self.assertRaises(ValueError):
            compile_profile(read(ROOT/'example.json'), profile)
