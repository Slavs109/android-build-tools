"""Verify shared router pins, all project profiles and parity with negative cases."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("router", ROOT / "scripts/studio-resource-router.py")
router = importlib.util.module_from_spec(spec)
spec.loader.exec_module(router)
ROUTES = json.loads((ROOT / "studio-runtime/resource-routes.json").read_text())
PROFILES = json.loads((ROOT / "studio-runtime/resource-profiles.json").read_text())["profiles"]
SKILL = (ROOT / ".agents/skills/studio-resource-router/SKILL.md").read_bytes()

class StudioResourceReviewTest(unittest.TestCase):
    def fixture(self, root, p):
        for marker in p["markers"]:
            path = root / marker
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        for name in (".agents", ".claude"):
            f = root / name / "skills/studio-resource-router/SKILL.md"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(SKILL)

    def test_registry_pins(self):
        registry = json.loads((ROOT / "game-framework/registry.json").read_text())["resources"]
        by_id = {r["id"].casefold(): r for r in registry}
        self.assertEqual(len(ROUTES["resources"]), 25)
        for rid, r in ROUTES["resources"].items():
            with self.subTest(rid=rid):
                ref = by_id[rid.casefold()]
                self.assertEqual((r["revision"], r["license"], r["status"], r["android_verified"]),
                                 (ref["version"], ref["license"], ref["status"], ref["android_verified"]))
        self.assertEqual(SKILL, (ROOT / ".claude/skills/studio-resource-router/SKILL.md").read_bytes())

    def test_all_profiles(self):
        seen = set()
        for p in PROFILES:
            with self.subTest(project=p["repository"], branch=p["target_branch"]), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.fixture(root, p)
                router.verify(root, p, ROUTES)
                plan = router.plan(p, ROUTES, "all")
                self.assertEqual(len(plan["routes"]), len(p["tasks"]))
                self.assertEqual(plan, router.plan(p, ROUTES, "all"))
                for route in plan["routes"]:
                    self.assertLessEqual(len(route["candidates_for_review"]), 3)
                    self.assertTrue(all(x["id"] in p["resource_allowlist"] for x in route["candidates_for_review"]))
                key = (p["repository"], p["target_branch"])
                self.assertNotIn(key, seen)
                seen.add(key)

    def test_incompatible_task_and_missing_marker(self):
        p = next(x for x in PROFILES if x["mode"] == "android_web")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root, p)
            with self.assertRaises(ValueError):
                router.plan(p, ROUTES, "world")
            (root / p["markers"][0]).unlink()
            with self.assertRaisesRegex(ValueError, "missing"):
                router.verify(root, p, ROUTES)

    def test_parity_drift_and_wrong_resource(self):
        p = next(x for x in PROFILES if x["mode"] == "android_web")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root, p)
            with self.assertRaisesRegex(ValueError, "outside enabled"):
                router.verify(root, {**p,"resource_allowlist":["TokisanGames/Terrain3D"]}, ROUTES)
            (root / ".claude/skills/studio-resource-router/SKILL.md").write_text("drift")
            with self.assertRaisesRegex(ValueError, "parity drift"):
                router.verify(root, p, ROUTES)
