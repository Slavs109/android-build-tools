import copy
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("visual_review", ROOT / "scripts/check_visual_asset_review.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
PROFILE = json.loads(module.PROFILE.read_text())
TEMPLATE = json.loads((ROOT / "templates/VISUAL_ASSET_REVIEW.json").read_text())


def report():
    r = copy.deepcopy(TEMPLATE)
    r.update(asset_id="fixture", builder="builder", reviewer="independent", source={"repository":"fixture/repo","commit":"a"*40,"path":"test.glb","sha256":"b"*64,"license":"fixture"}, metrics={"head_ratio":3.5,"standard_triangles":4000,"close_triangles":12000}, evidence={"engine_import":"test evidence","game_camera_capture":"test capture","capture_sha256":"c"*64,"rig_deformation":"fixture","material_check":"fixture","mobile_profile":"fixture"})
    r["scores"] = {k:{"score":4,"evidence":"fixture explanation"} for k in module.RUBRIC}
    r["owner_approval"] = {"decision":"approved","evidence":"fixture only"}
    return r


class VisualReviewTests(unittest.TestCase):
    def test_fixture_passes(self):
        self.assertEqual(module.check(report(), PROFILE, True), [])

    def test_blank_template_fails(self):
        self.assertTrue(module.check(TEMPLATE, PROFILE, True))

    def test_ratio_and_triangles(self):
        r = report()
        r["metrics"].update(head_ratio=5, standard_triangles=7000)
        self.assertEqual(len(module.check(r, PROFILE)), 2)

    def test_self_review_and_pending_owner_fail(self):
        r = report()
        r["reviewer"] = " BUILDER "
        r["owner_approval"]["decision"] = "pending"
        self.assertEqual(len(module.check(r, PROFILE, True)), 2)
        self.assertEqual(module.check(r, PROFILE), [])

    def test_missing_scores_and_blockers(self):
        r = report()
        r["scores"]["material"] = {"score":3,"evidence":""}
        r["blocking_findings"] = ["plastic skin"]
        self.assertEqual(len(module.check(r, PROFILE, True)), 2)

    def test_bible_and_registry_links(self):
        for key in ("bible", "review_template", "validator"):
            self.assertTrue((ROOT / PROFILE[key]).is_file())
        catalog = json.loads((ROOT / "resources/catalog.json").read_text())
        self.assertTrue(any(x.get("style_id")==PROFILE["id"] for c in catalog["categories"] for x in c["resources"]))
        registry = json.loads((ROOT / "game-framework/registry.json").read_text())
        self.assertTrue(any(x.get("id")==PROFILE["id"] for x in registry["resources"]))


    def test_reference_targets_are_immutable_and_not_production_assets(self):
        refs = PROFILE["approved_visual_targets"]
        self.assertEqual({r["category"] for r in refs}, {"characters", "fauna", "environment"})
        self.assertEqual(len(refs), 3)
        self.assertEqual(len({r["sha256"] for r in refs}), 3)
        for ref in refs:
            self.assertRegex(ref["commit"], r"^[a-f0-9]{40}$")
            self.assertRegex(ref["sha256"], r"^[a-f0-9]{64}$")
            self.assertEqual(ref["status"], "owner_approved_visual_target_only")
            self.assertIs(ref["production_asset"], False)
            self.assertTrue(ref["path"].endswith(".png"))


if __name__ == "__main__":
    unittest.main()
