"""Require parity for the 20 world-building resource rows."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDS = [
    "jrouwe/JoltPhysics",
    "dimforge/rapier",
    "KenneyNL/Starter-Kit-3D-Platformer",
    "godotengine/godot",
    "TokisanGames/Terrain3D",
    "HungryProton/scatter",
    "RodZill4/material-maker",
    "KenneyNL/Starter-Kit-City-Builder",
    "nerfstudio-project/gsplat",
    "nerfstudio-project/nerfstudio",
    "isl-org/Open3D-ML",
    "mrdoob/three.js",
    "VAST-AI-Research/TripoSR",
    "TencentARC/InstantMesh",
    "microsoft/TRELLIS",
    "ahujasid/mcp-for-blender",
    "CoplayDev/unity-mcp",
    "BabylonJS/Babylon.js",
    "htdt/godogen",
    "KenneyNL/Starter-Kit-Racing"
]

class WorldResourceReviewTest(unittest.TestCase):
    def test_registered_and_pinned(self):
        c = json.loads((ROOT / "resources/catalog.json").read_text())
        reg = json.loads((ROOT / "game-framework/registry.json").read_text())
        flat = [r for category in c["categories"] for r in category["resources"]]
        guide = (ROOT / "docs/studio-world-building-resources.md").read_text()
        for repo in IDS:
            with self.subTest(repo=repo):
                url = "https://github.com/" + repo
                a = [r for r in flat if r["url"].casefold() == url.casefold()]
                b = [r for r in reg["resources"] if r["id"].casefold() == repo.casefold()]
                self.assertEqual(len(a), 1)
                self.assertEqual(len(b), 1)
                self.assertEqual(a[0]["license"], b[0]["license"])
                self.assertEqual(a[0]["review_commit"], b[0]["version"])
                self.assertRegex(b[0]["version"], r"^[0-9a-f]{40}$")
                self.assertEqual(a[0]["status"], b[0]["status"])
                self.assertFalse(b[0]["android_verified"])
                self.assertIn(url, guide)
        for name in ("AGENTS.md", "CLAUDE.md"):
            self.assertIn("docs/studio-world-building-resources.md", (ROOT / name).read_text())
