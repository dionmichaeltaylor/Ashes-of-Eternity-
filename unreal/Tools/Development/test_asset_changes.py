import tempfile
import unittest
from pathlib import Path
from asset_changes import scan, diff, snapshot, read_state

class PlannerTests(unittest.TestCase):
    def test_added_changed_removed_and_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for n in ("a", "b", "c"):
                (root/n).write_text(n)
            before = scan(root)
            (root/"a").write_text("updated")
            (root/"b").unlink()
            (root/"d").write_text("new")
            delta = diff(before, scan(root))
            self.assertEqual(delta["changed"], ["a"])
            self.assertEqual(delta["added"], ["d"])
            self.assertEqual(delta["removed_review_only"], ["b"])
            self.assertEqual(delta["unchanged_count"], 1)
    def test_snapshot_is_immutable(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"s.json"
            s={"version":1,"root":"r","recipe":"v1","files":{}}
            snapshot(p,s)
            self.assertEqual(read_state(p),s)
            with self.assertRaises(FileExistsError):
                snapshot(p,s)
if __name__ == "__main__":
    unittest.main()
