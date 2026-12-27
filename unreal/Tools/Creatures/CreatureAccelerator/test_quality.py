import unittest
from quality import check_uv, bind_contract


class Quality(unittest.TestCase):
    def test_distinct(self):
        a = [(0, 0), (1, 0), (0, 1)]
        b = [(1, 0), (1, 1), (0, 1)]
        self.assertEqual(check_uv([a, b]), 1)
        self.assertAlmostEqual(check_uv([a, [(1, 0), (1, 1), (0, .99999998)]]), 1)
        for other in [a, a[::-1], [(0, 0), (.1, 0), (0, .1)],
                      [(.2, 0), (1, .25), (.5, .8)]]:
            with self.assertRaises(ValueError):
                check_uv([a, other])

    def test_binding(self):
        row = dict(parent=None, deform=True, rest=[0]*16)
        lock = {'Root': row}
        candidate = dict(lock, Extension=dict(row, parent='Root'))
        bind_contract(lock, candidate, {'Extension': 'Root'})
        with self.assertRaises(ValueError):
            bind_contract(lock, candidate, {})
        for field in [dict(parent='Tip'), dict(deform=False), dict(rest=[.1]*16)]:
            with self.assertRaises(ValueError):
                bind_contract(lock, {'Root': dict(row, **field)}, {})

    def test_branch_tip_and_link_lock(self):
        original = {'parent':'Hub', 'deform':True, 'rest':[0.]*16,
                    'length':.8, 'connected':False}
        for change in [dict(length=.7), dict(connected=True), dict(length=float('nan'))]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                bind_contract({'A':original}, {'A':dict(original, **change)}, {})
        with self.assertRaises(ValueError):
            bind_contract({'A':original}, {'A':original, 'B':original}, {'B':'A'})
        with self.assertRaises(ValueError):
            bind_contract({'A':original}, {'a':original}, {})
