import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from quest import Ledger, read

ROOT = Path(__file__).resolve().parent


def event(index, kind, subject):
    return dict(id=f'E{index}', kind=kind, subject=subject)


class QuestTests(unittest.TestCase):
    def setUp(self):
        self.packet = read(ROOT/'example.json')
        self.data = read(ROOT/'quests.json')
        self.binding = self.data['bindings'][0]
        self.rule = self.binding['rules'][0]

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            checkpoint = Path(folder)/'save.json'
            cmd = [sys.executable, ROOT/'quest.py', ROOT/'example.json', ROOT/'quests.json']
            before = subprocess.check_output(cmd + ['--events', ROOT/'events.json', '--save', checkpoint])
            after = subprocess.check_output(cmd + ['--load', checkpoint, '--events', ROOT/'events.json'])
            self.assertEqual(before, after)
            self.assertEqual(json.loads(after)['receipts'], ['TestGraph/TestReceipt'])

    def test_seven(self):
        graph = self.packet['quests'][0]
        self.packet['quests'] = [dict(graph, id=f'Test{i}') for i in range(1,8)]
        self.data['bindings'] = [dict(self.binding, id=f'Test{i}', category='fragment', slot=i)
                                 for i in range(1,8)]
        ledger = Ledger(self.packet, self.data, complete=True)
        self.assertEqual(len(ledger.apply(event(0, 'boss','BossDone'))), 7)
        self.data['bindings'][0]['slot'] = 2
        with self.assertRaises(ValueError):
            Ledger(self.packet, self.data, complete=True)

    def test_recovery(self):
        self.data['npcs'] = [dict(id='N', requires=['Open'], blocks=[])]
        self.binding.update(category='resident', npc='N')
        self.packet['quests'][0]['states'] = [
            dict(id='A', terminal=False, next=['C','D']),
            dict(id='C', terminal=False, next=['B']),
            dict(id='D', terminal=False, next=['A']),
            dict(id='B', terminal=True, next=[])]
        self.binding['rules'] = [
            dict(self.rule, kind='collect', subject='X', count=2, to='C', set=['Open']),
            dict(self.rule, kind='fail', subject='Y', to='D', set=[], rewards=[]),
            dict(self.rule, kind='recover', subject='Z', to='A', set=[], rewards=[], **{'from':'D'}),
            dict(self.rule, kind='choice', subject='K', clear=['Open'], set=[], **{'from':'C'})]
        ledger = Ledger(self.packet, self.data)
        self.assertEqual(ledger.available(), [])
        ledger.apply(event(1, 'collect','X'))
        ledger.apply(event(2, 'fail','Y'))
        ledger.apply(event(3, 'recover','Z'))
        ledger.apply(event(4, 'collect','X'))
        restored = Ledger(self.packet, self.data)
        restored.restore(ledger.checkpoint())
        self.assertEqual(restored.states['TestGraph'], 'A')
        self.assertEqual(restored.apply(event(5, 'collect','X')), ['TestGraph/TestReceipt'])
        self.assertEqual(restored.available(), ['N'])
        self.assertEqual(restored.apply(event(6, 'choice','K')), [])
        self.assertEqual(restored.available(), [])

    def test_invalid(self):
        ledger = Ledger(self.packet, self.data)
        save = ledger.checkpoint()
        save['events'] = [event(1,'boss','BossDone'), event(2,'boss','BossDone')]
        with self.assertRaises(ValueError):
            ledger.restore(save)
        self.assertFalse(ledger.log)
        self.data['revision'] = 'R2'
        with self.assertRaises(ValueError):
            Ledger(self.packet, self.data).restore(ledger.checkpoint())
        self.rule['to'] = 'Missing'
        with self.assertRaises(ValueError):
            Ledger(self.packet, self.data)
