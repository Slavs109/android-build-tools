import json
import tempfile
import unittest
from pathlib import Path
from sync import REGISTRY, render, sync

class SyncTests(unittest.TestCase):
    def test_parity(self):
        reg = json.loads(REGISTRY.read_text())
        files = render(reg)
        self.assertEqual(len(files), 132)
        for name in reg["skills"]:
            self.assertEqual(files[f".agents/skills/{name}/SKILL.md"], files[f".claude/skills/{name}/SKILL.md"])
    def test_install_and_drift(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            files = render(json.loads(REGISTRY.read_text()))
            self.assertEqual(sync(root, files, "plan"), 0)
            self.assertFalse(list(root.iterdir()))
            self.assertEqual(sync(root, files, "check"), 1)
            self.assertEqual(sync(root, files, "apply"), 0)
            self.assertEqual(sync(root, files, "check"), 0)
            (root / next(iter(files))).unlink()
            self.assertEqual(sync(root, files, "check"), 1)
    def test_unmanaged(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "existing").write_text("user content")
            with self.assertRaises(ValueError):
                sync(root, {"existing": "new"}, "apply")
            self.assertEqual((root / "existing").read_text(), "user content")

if __name__ == "__main__":
    unittest.main()
