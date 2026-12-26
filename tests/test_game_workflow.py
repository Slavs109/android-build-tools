import contextlib, importlib.util, io, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("gw", ROOT / "scripts" / "game-workflow.py")
gw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gw)


class GameWorkflowTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "e.md").write_text("evidence")
        self.run_cli("init")

    def run_cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return gw.main(["--root", str(self.root), *args])

    def complete(self, stage):
        for key in stage["evidence"]:
            self.run_cli("evidence", key, "e.md")
        for key, minimum in stage.get("scores", {}).items():
            self.run_cli("score", key, str(minimum))
        if stage.get("owner_approval"):
            self.run_cli("approve", "yes, this one")
        return self.run_cli("pass")

    def test_all_stages_pass_in_order(self):
        self.assertEqual(self.run_cli("require", "release"), 1)
        for stage in gw.stages():
            self.assertEqual(self.complete(stage), 0, stage["id"])
        self.assertEqual(self.run_cli("require", "release"), 0)

    def test_blocked_without_evidence_or_approval(self):
        self.assertEqual(self.run_cli("pass"), 1)
        for key in gw.stages()[0]["evidence"]:
            self.run_cli("evidence", key, "e.md")
        self.assertEqual(self.run_cli("pass"), 1)

    def test_low_score_blocks(self):
        for stage in gw.stages():
            if stage["id"] == "polish":
                break
            self.complete(stage)
        low = dict(stage, scores={k: v - 1 for k, v in stage["scores"].items()})
        self.assertEqual(self.complete(low), 1)

    def test_rejects_missing_empty_and_outside_files(self):
        (self.root / "empty.md").touch()
        for bad in ("none.md", "empty.md", str(ROOT / "README.md")):
            with self.assertRaises(SystemExit):
                self.run_cli("evidence", "design", bad)

    def test_deleted_evidence_blocks(self):
        for key in gw.stages()[0]["evidence"]:
            self.run_cli("evidence", key, "e.md")
        self.run_cli("approve", "yes")
        (self.root / "e.md").unlink()
        self.assertEqual(self.run_cli("pass"), 1)

    def test_reopen_locks_later_stages(self):
        for stage in gw.stages():
            self.complete(stage)
        self.run_cli("reopen", "prototype")
        self.assertEqual(self.run_cli("require", "concept"), 0)
        self.assertEqual(self.run_cli("require", "release"), 1)

    def test_claude_and_codex_skills_match(self):
        claude = (ROOT / ".claude/skills/make-game/SKILL.md").read_text()
        self.assertEqual(claude, (ROOT / ".agents/skills/make-game/SKILL.md").read_text())


if __name__ == "__main__":
    unittest.main()
