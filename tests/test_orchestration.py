import contextlib, importlib.util, io, json, subprocess, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "studio" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tasks, dashboard, queue = (load(n) for n in ("tasks", "dashboard", "merge_queue"))


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def call(self, mod, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = mod.main([str(a) for a in args])
        return code, out.getvalue()


class TaskRecordTest(Base):
    def t(self, *args):
        return self.call(tasks, "--root", self.root, *args)

    def ok(self, *args):
        code, out = self.t(*args)
        self.assertEqual(code, 0, out)
        return out

    def get(self, key):
        return tasks.load(self.root)[key]

    def add(self, key, *extra):
        return self.ok("add", key, "--files", f"src/{key}", "--accept", "tests pass", *extra)

    def finish(self, key):
        self.ok("claim", key, "--agent", "claude:dev")
        self.ok("done", key, "--agent", "claude:dev", "--note", "built")

    def test_dependencies_must_be_verified_before_claim(self):
        self.add("a")
        self.add("b", "--depends", "a")
        claim = ("claim", "b", "--agent", "codex:dev")
        self.assertEqual(self.t(*claim)[0], 1)
        self.finish("a")
        self.assertEqual(self.t(*claim)[0], 1)
        self.ok("verify", "a", "--agent", "codex:qa", "--result", "pass", "--note", "ran tests")
        self.ok(*claim)

    def test_cycles_unknown_dependencies_and_duplicates_refused(self):
        self.add("a", "--depends", "b")
        self.assertEqual(self.t("claim", "a", "--agent", "x")[0], 1)
        self.assertEqual(self.t("add", "b", "--files", "f", "--accept", "x", "--depends", "a")[0], 1)
        self.assertEqual(self.t("add", "a", "--files", "f", "--accept", "x")[0], 1)
        self.assertEqual(self.t("claim", "new", "--agent", "x")[0], 1)

    def test_verifier_must_differ_even_after_handover(self):
        self.add("a")
        self.ok("claim", "a", "--agent", "claude:dev")
        self.ok("release", "a", "--agent", "claude:dev")
        self.ok("claim", "a", "--agent", "codex:dev")
        self.ok("done", "a", "--agent", "codex:dev", "--note", "n")
        for agent in ("codex:dev", " CODEX:Dev", "claude:dev"):
            self.assertEqual(self.t("verify", "a", "--agent", agent, "--result", "pass", "--note", "n")[0], 1)
        self.assertEqual(self.get("a")["status"], "done")

    def test_attempts_are_bounded_and_unblock_keeps_history(self):
        self.add("a", "--max-attempts", "2")
        self.finish("a")
        self.ok("verify", "a", "--agent", "codex:qa", "--result", "fail", "--note", "crash")
        self.assertEqual(self.get("a")["status"], "planned")
        self.ok("claim", "a", "--agent", "claude:dev")
        self.assertIn("blocked", self.ok("attempt", "a", "--agent", "claude:dev", "--note", "still crashes"))
        self.assertEqual(self.get("a")["status"], "blocked")
        self.assertEqual(self.t("claim", "a", "--agent", "claude:dev")[0], 1)
        self.ok("unblock", "a", "--agent", "claude:dev", "--note", "bisect instead")
        self.ok("claim", "a", "--agent", "claude:dev")
        self.ok("attempt", "a", "--agent", "claude:dev", "--note", "third")
        task = self.get("a")
        self.assertEqual((task["status"], len(task["attempts"])), ("claimed", 3))

    def test_handoff_graph_usage_and_dashboard_use_recorded_data(self):
        self.add("a", "--objective", "Build the <menu>")
        self.add("b", "--depends", "a")
        self.ok("claim", "a", "--agent", "claude:dev")
        self.ok("note", "a", "--agent", "claude:dev", "--decision", "use Control nodes",
                "--test", "unit 3/3", "--limitation", "no gamepad", "--blocker", "no font", "--next", "add font")
        text = self.ok("handoff", "a", "--to", "codex")
        for part in ("Build the <menu>", "tests pass", "src/a", "use Control nodes", "unit 3/3",
                     "no gamepad", "no font", "add font", "claim a --agent codex:ROLE"):
            self.assertIn(part, text)
        self.assertIn("unfinished dependencies a", self.ok("handoff", "b"))
        self.assertIn("t0 --> t1", self.ok("graph"))
        self.assertEqual(dashboard.board(self.root)["tasks"][0]["tokens"], "unknown")
        self.assertEqual(self.t("usage", "a", "--agent", "claude:dev")[0], 1)
        self.assertEqual(self.t("usage", "a", "--agent", "claude:dev", "--seconds", "nan")[0], 1)
        self.ok("usage", "a", "--agent", "claude:dev", "--tokens", "1200", "--seconds", "30.5")
        self.ok("usage", "a", "--agent", "codex:qa", "--tokens", "300")
        row = dashboard.board(self.root)["tasks"][0]
        self.assertEqual((row["tokens"], row["seconds"]), (1500, 30.5))
        page = dashboard.render(dashboard.collect(boards=[self.root]))
        self.assertIn("1500", page)
        self.assertNotIn("<menu>", page)
        (self.root / tasks.BOARD).write_text("{broken")
        self.assertIn("unreadable", dashboard.board(self.root)["error"])

    def test_old_board_records_still_work(self):
        (self.root / tasks.BOARD).write_text(json.dumps({"tasks": {"old": {
            "status": "claimed", "agent": "claude:ui", "paths": ["src"], "accept": "x", "attempts": ["1"]}}}))
        self.assertIn("claimed", self.ok("list"))
        self.ok("handoff", "old")
        self.ok("done", "old", "--agent", "claude:ui", "--note", "n")


class MergeQueueTest(Base):
    def git(self, *args):
        return subprocess.run(["git", "-C", self.root, *args], check=True, capture_output=True, text=True).stdout

    def commit(self, name, text):
        (self.root / name).write_text(text)
        self.git("add", name)
        self.git("commit", "-qm", name)

    def setUp(self):
        super().setUp()
        self.git("init", "-q", "-b", "main")
        for k, v in (("user.email", "t@example.invalid"), ("user.name", "t"), ("commit.gpgsign", "false"),
                     ("core.hooksPath", "/dev/null")):
            self.git("config", k, v)
        self.commit("shared.txt", "base\n")
        self.git("branch", "integration")
        for branch, name, text in (("good", "good.txt", "ok\n"), ("breaks", "bad.txt", "bad\n"),
                                   ("one", "shared.txt", "one\n"), ("two", "shared.txt", "two\n")):
            self.git("checkout", "-qb", branch, "main")
            self.commit(name, text)
        self.git("checkout", "-q", "integration")

    def merge(self, *branches, test="echo junk > junk.txt; echo dirt >> shared.txt; test ! -e bad.txt", extra=()):
        return self.call(queue, "--repo", self.root, "--test", test, *extra, *branches)

    def test_conflicts_and_failures_roll_back_and_queue_continues(self):
        code, out = self.merge("one", "breaks", "two", "nope", "good")
        self.assertEqual(code, 1, out)
        self.assertEqual(out.splitlines(), ["one: merged", "breaks: tests failed", "two: conflict in shared.txt",
                                            "nope: missing", "good: merged"])
        self.assertEqual((self.root / "shared.txt").read_text(), "one\n")
        self.assertTrue((self.root / "good.txt").exists())
        self.assertFalse((self.root / "bad.txt").exists())
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.merge("good"), (0, "good: already merged\n"))

    def test_timeout_and_test_that_commits_are_rolled_back(self):
        head = self.git("rev-parse", "HEAD")
        self.assertIn("tests failed", self.merge("good", test="sleep 30", extra=("--timeout", "0.5"))[1])
        self.assertIn("tests failed", self.merge(
            "good", test="git checkout -q main && echo x > x && git add x && git commit -qm x; false")[1])
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.assertEqual(self.git("symbolic-ref", "--short", "HEAD"), "integration\n")

    def test_refuses_main_detached_and_dirty_without_touching_anything(self):
        (self.root / "mine.txt").write_text("keep")
        self.assertEqual(self.merge("good")[0], 2)
        self.assertEqual((self.root / "mine.txt").read_text(), "keep")
        (self.root / "mine.txt").unlink()
        self.git("checkout", "-q", "--detach")
        self.assertEqual(self.merge("good")[0], 2)
        self.git("checkout", "-q", "main")
        head = self.git("rev-parse", "HEAD")
        code, out = self.merge("good")
        self.assertEqual((code, "refusing to target main" in out), (2, True))
        self.assertEqual(self.git("rev-parse", "HEAD"), head)


if __name__ == "__main__":
    unittest.main()
