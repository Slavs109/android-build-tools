"""Ensure the three reel resources are pinned, constrained and provider-neutral."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDS = ("ahujasid/mcp-for-blender", "microsoft/TRELLIS.2", "facebookresearch/vggt")

class AI3DAuthoringReviewTest(unittest.TestCase):
    def test_pinned_candidate_parity(self):
        catalog = json.loads((ROOT / "resources/catalog.json").read_text())
        registry = json.loads((ROOT / "game-framework/registry.json").read_text())
        routes = json.loads((ROOT / "studio-runtime/resource-routes.json").read_text())
        flat = [r for c in catalog["categories"] for r in c["resources"]]
        guide = (ROOT / "docs/studio-3d-ai-authoring.md").read_text()
        for rid in IDS:
            with self.subTest(rid=rid):
                url = "https://github.com/" + rid
                a = [r for r in flat if r["url"].casefold() == url.casefold()]
                b = [r for r in registry["resources"] if r["id"].casefold() == rid.casefold()]
                self.assertEqual(len(a), 1)
                self.assertEqual(len(b), 1)
                self.assertEqual(a[0]["review_commit"], b[0]["version"])
                self.assertEqual(a[0]["license"], b[0]["license"])
                self.assertEqual(routes["resources"][rid]["revision"], b[0]["version"])
                self.assertEqual(routes["resources"][rid]["license"], b[0]["license"])
                self.assertEqual(a[0]["status"], "candidate")
                self.assertEqual(b[0]["status"], "candidate")
                self.assertFalse(b[0]["android_verified"])
                self.assertIn(url, guide)
                self.assertIn(rid, routes["conditional_resources"])
        self.assertIn("VGGT-1B-Commercial", guide)
        self.assertIn("non-commercial", guide)
        self.assertIn("24 GB", guide)
        self.assertIn("DISABLE_TELEMETRY=true", guide)
        for provider in ("AGENTS.md", "CLAUDE.md"):
            self.assertIn("docs/studio-3d-ai-authoring.md", (ROOT / provider).read_text())

    def test_desktop_scope_and_allowlists(self):
        routes = json.loads((ROOT / "studio-runtime/resource-routes.json").read_text())
        profiles = json.loads((ROOT / "studio-runtime/resource-profiles.json").read_text())["profiles"]
        for mode, tasks in routes["modes"].items():
            for task, route in tasks.items():
                if "facebookresearch/vggt" in route["resources"]:
                    self.assertEqual((mode, task), ("asset_authoring", "assets"))
                if "microsoft/TRELLIS.2" in route["resources"]:
                    self.assertIn((mode, task), (("asset_authoring", "assets"), ("godot", "assets")))
        for p in profiles:
            if "facebookresearch/vggt" in p["resource_allowlist"]:
                self.assertEqual(p["mode"], "asset_authoring")
                self.assertIn("assets", p["tasks"])
            if "microsoft/TRELLIS.2" in p["resource_allowlist"]:
                self.assertIn("microsoft/TRELLIS", p["resource_allowlist"])
                self.assertIn("assets", p["tasks"])
        self.assertTrue(any("facebookresearch/vggt" in p["resource_allowlist"] for p in profiles))
