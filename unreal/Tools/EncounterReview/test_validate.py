import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from validate import validate


ROOT = Path(__file__).resolve().parent


class PacketTests(unittest.TestCase):
    def setUp(self):
        self.raw = (ROOT / "example.json").read_text(encoding="utf-8")
        self.packet = json.loads(self.raw)

    def cli(self, raw, code, expected):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "packet.json"
            path.write_text(raw, encoding="utf-8")
            result = subprocess.run([sys.executable, ROOT / "validate.py", path],
                                    capture_output=True, text=True, cwd=folder)
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertIn(expected, result.stderr or result.stdout)

    def test_entry_point(self):
        self.cli(self.raw, 0, "OK")
        self.cli('{"a":1,"a":2}', 2, "duplicate key")
        self.cli("[NaN]", 2, "invalid number")
        self.cli(self.raw.replace('"particles": 300', '"particles": 299'),
                 1, "300 exceeds 299")

    def test_attack(self):
        for field, value, expected in [
            ("WindUp", 0.14, "WindUp"), ("Active", -1, "Active"),
            ("MotionHit", 0, "MotionHit"), ("Arc", 181, "Arc"),
            ("warningStart", 0.1, "minimumLead"), ("warningEnd", 0.49, "contact"),
            ("MinRange", 150, "MinRange"), ("effect", "Missing", "unknown effect"),
            ("typo", True, "typo"), ("Range", True, "Range")
        ]:
            with self.subTest(field=field):
                row = dict(self.packet["attacks"][0], **{field: value})
                self.assertIn(expected, str(validate(dict(self.packet, attacks=[row]))))

    def test_simultaneous_effects(self):
        effects = self.packet["effects"]
        effects.append(dict(effects[0]))
        self.assertIn("duplicate id", str(validate(self.packet)))
        effects[1]["id"] = "Extra"
        self.assertEqual(len(validate(self.packet)), 3)

    def test_graph(self):
        quest = self.packet["quests"][0]
        exits = quest["states"][0]["next"]
        exits.append("A")
        self.assertFalse(validate(self.packet))
        exits.remove("B")
        errors = str(validate(self.packet))
        self.assertIn("unreachable", errors)
        self.assertIn("no path", errors)
        exits.append("Missing")
        self.assertIn("unknown target", str(validate(self.packet)))


if __name__ == "__main__":
    unittest.main()
