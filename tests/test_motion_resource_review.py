"""Ensure the seven motion resource registrations remain aligned."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDS = [
    "lemomo-ai/lemo-opuscar",
    "Vincentwei1021/video-shotcraft",
    "ahujasid/mcp-for-blender",
    "ManimCommunity/manim",
    "patch-gg/pixelfx",
    "librosa/librosa",
    "pmndrs/react-three-rapier"
]

class MotionResourceReviewTest(unittest.TestCase):
    def test_catalogs_agree(self):
        catalog = json.loads((ROOT / "resources/catalog.json").read_text())
        registry = json.loads((ROOT / "game-framework/registry.json").read_text())
        flat = [r for c in catalog["categories"] for r in c["resources"]]
        for id_ in IDS:
            with self.subTest(id=id_):
                url = "https://github.com/" + id_
                rows = [r for r in flat if r["url"].casefold() == url.casefold()]
                refs = [r for r in registry["resources"] if r["id"].casefold() == id_.casefold()]
                self.assertEqual(len(rows), 1)
                self.assertEqual(len(refs), 1)
                row, ref = rows[0], refs[0]
                self.assertEqual(row["status"], ref["status"])
                self.assertEqual(row["license"], ref["license"])
                self.assertEqual(row["review_commit"], ref["version"])
                self.assertRegex(row["review_commit"], r"^[0-9a-f]{40}$")
                self.assertEqual(ref["url"], url)
                if ref["status"] == "candidate":
                    self.assertFalse(ref["android_verified"])

    def test_both_providers_reference_guidance(self):
        guide = "docs/studio-motion-and-cinematics.md"
        self.assertTrue((ROOT / guide).is_file())
        for name in ("AGENTS.md", "CLAUDE.md"):
            self.assertIn(guide, (ROOT / name).read_text())
        content = (ROOT / guide).read_text()
        for id_ in IDS:
            self.assertIn("https://github.com/" + id_, content)

if __name__ == "__main__":
    unittest.main()
