from pathlib import Path
import unittest

from pools import read, sweep


class PoolTests(unittest.TestCase):
    def setUp(self):
        self.data = read(Path(__file__).with_name('layers.json'))
        self.caps = dict(Pieces=12, Strokes=1, Flame=3, Ember=18, Blood=2,
                         Drop=9, Haze=2, Chip=12)

    def test_exact_boundary(self):
        report = sweep(self.data, self.caps, False, True)
        self.assertEqual(report['errors'], [])
        self.assertEqual(report['peaks']['Pieces'], dict(count=12, atMs=500))
        self.data['layers'][0]['lifetimeMs'] += 1
        self.assertIn('13 exceeds 12', sweep(self.data, self.caps, False, True)['errors'][0])

    def test_accessibility(self):
        report = sweep(self.data, self.caps, True, False)
        self.assertNotIn('Blood', report['peaks'])
        self.assertNotIn('Strokes', report['peaks'])
        self.data['layers'][0]['flash'] = True
        self.assertTrue(sweep(self.data, self.caps, True, False)['errors'])

    def test_invalid(self):
        self.data['layers'][0]['family'] = 'Unknown'
        with self.assertRaises(ValueError):
            sweep(self.data, self.caps, False, False)
