import contextlib, hashlib, importlib.util, io, json, struct, subprocess, sys, tempfile, tomllib, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "studio" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tasks, score, perf, assets, gen = (load(n) for n in ("tasks", "score", "perf_gate", "assets", "gen_agents"))


def quiet(fn, *args):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*args)


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)


class TaskTest(Base):
    def claim(self, key, agent, *paths):
        return quiet(tasks.main, ["--root", str(self.root), "claim", key, "--agent", agent,
                                  "--accept", "tests pass", "--paths", *paths])

    def test_overlapping_claims_are_refused(self):
        self.assertEqual(self.claim("a", "claude:ui", "src/ui"), 0)
        self.assertEqual(self.claim("b", "codex:ui", "src/ui/hud.gd"), 1)
        self.assertEqual(self.claim("c", "codex:ai", "src/**"), 1)
        self.assertEqual(self.claim("a", "codex:ui", "art"), 1)
        self.assertEqual(self.claim("d", "codex:ai", "src/ui_kit"), 0)

    def test_done_frees_paths_and_only_the_holder_can_finish(self):
        self.claim("a", "claude:ui", "src")
        args = ["--root", str(self.root), "done", "a", "--note", "n", "--agent"]
        self.assertEqual(quiet(tasks.main, args + ["codex:ui"]), 1)
        self.assertEqual(quiet(tasks.main, args + ["claude:ui"]), 0)
        self.assertEqual(self.claim("b", "codex:ui", "src"), 0)

    def test_parallel_processes_cannot_both_claim(self):
        procs = [subprocess.Popen([sys.executable, ROOT / "studio/tasks.py", "--root", self.root, "claim",
                                   f"t{i}", "--agent", f"a{i}", "--accept", "x", "--paths", "src"],
                                  stdout=subprocess.DEVNULL) for i in range(8)]
        self.assertEqual(sorted(p.wait() for p in procs), [0] + [1] * 7)


class ScoreTest(Base):
    def card(self):
        (self.root / "shot.png").write_text("x")
        return {"build_sha256": "a", "builder": "x", "reviewer": "y", "human_playtest": "n", "defects": [],
                "categories": {k: {"points": v, "reason": "r", "evidence": ["shot.png"]}
                               for k, v in score.WEIGHTS.items()}}

    def test_weights_total_100(self):
        self.assertEqual(sum(score.WEIGHTS.values()), 100)

    def test_full_card_passes(self):
        self.assertEqual(score.problems(self.card(), self.root), (100, []))

    def test_each_blocker(self):
        cases = {
            "critical": lambda c: c["defects"].append({"severity": "P0", "status": "open"}),
            "self review": lambda c: c.update(reviewer="x"),
            "no evidence": lambda c: c["categories"]["audio"].update(evidence=[]),
            "fake evidence": lambda c: c["categories"]["audio"].update(evidence=["nope.png"]),
            "low": lambda c: c["categories"]["graphics_art"].update(points=9),
            "over weight": lambda c: c["categories"]["audio"].update(points=50),
            "wrong apk": lambda c: c.update(apk="shot.png"),
        }
        for name, change in cases.items():
            card = self.card()
            change(card)
            self.assertTrue(score.problems(card, self.root)[1], name)

    def test_template_is_not_a_pass(self):
        card = json.loads((ROOT / "templates/SCORECARD.json").read_text())
        self.assertTrue(score.problems(card, self.root)[1])


class PerfTest(Base):
    def write(self, frames=900):
        (self.root / "g-rendering.txt").write_text(
            f"Total frames rendered: {frames}\nJanky frames: 9 (1.00%)\n95th percentile: 14ms\n")
        (self.root / "g-memory.txt").write_text("        TOTAL PSS:   204800            TOTAL RSS: 1\n")
        (self.root / "g-launch.txt").write_text("Status: ok\nTotalTime: 1200\n")
        (self.root / "g-permissions.txt").write_text("uses-permission: name='android.permission.INTERNET'\n")

    def test_measures_and_fails_over_budget(self):
        self.write()
        measured, found = perf.evaluate(self.root, {"max_pss_mb": 250, "max_launch_ms": 1000,
                                                    "max_frame_p95_ms": 17, "max_janky_percent": 5})
        self.assertEqual(measured["max_pss_mb"], 200.0)
        self.assertEqual(found, ["max_launch_ms: 1200.0 over budget 1000"])

    def test_missing_or_thin_data_never_passes(self):
        self.assertTrue(perf.evaluate(self.root, {"max_pss_mb": 1})[1])
        self.write(frames=3)
        self.assertTrue(perf.evaluate(self.root, {"max_frame_p95_ms": 17})[1])

    def test_unapproved_permission(self):
        self.write()
        self.assertEqual(len(perf.permissions(self.root, [])), 1)


class AssetTest(Base):
    def test_license_integrity_and_duplicates(self):
        pack = self.root / "p"
        pack.mkdir()
        png = b"\x89PNG\r\n\x1a\n" + b"\0\0\0\rIHDR" + struct.pack(">II", 4, 8)
        (pack / "a.png").write_bytes(png)
        (pack / "b.png").write_bytes(png)
        self.assertEqual(len(assets.build(self.root)[1]), 2)
        (pack / "pack.json").write_text(json.dumps({"name": "p", "license": "CC0-1.0", "source": "s"}))
        found, errors = assets.build(self.root)
        self.assertEqual(errors, [])
        self.assertEqual((found[0]["width"], found[1]["duplicate_of"]), (4, "p/a.png"))
        (pack / "c.glb").write_bytes(b"version https://git-lfs.github.com/spec/v1")
        self.assertEqual(len(assets.build(self.root)[1]), 1)


class InfrastructureTest(Base):
    def test_no_drift_and_codex_files_parse(self):
        self.assertEqual(quiet(gen.main, ["--check"]), 0)
        for path in (ROOT / ".codex").rglob("*.toml"):
            tomllib.loads(path.read_text())

    def test_every_requested_role_exists(self):
        data = json.loads((ROOT / "studio/roles.json").read_text())
        self.assertEqual(len(data["roles"]) + len(data["covered_by_existing"]), 29)
        for name in data["covered_by_existing"].values():
            self.assertTrue((ROOT / f".claude/agents/{name}.md").exists(), name)

    def test_instructions_fit_codex_default_limit(self):
        self.assertLess((ROOT / "AGENTS.md").stat().st_size, 32 * 1024)

    def test_hooks_block_keys_and_main(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        (self.root / "release.jks").write_text("x")
        subprocess.run(["git", "-C", self.root, "add", "-f", "release.jks"], check=True)
        self.assertEqual(subprocess.run([ROOT / ".githooks/pre-commit"], cwd=self.root,
                                        capture_output=True).returncode, 1)
        push = lambda ref: subprocess.run([ROOT / ".githooks/pre-push"], input=f"a 1 {ref} 2\n",
                                          text=True, capture_output=True).returncode
        self.assertEqual((push("refs/heads/main"), push("refs/heads/claude/x")), (1, 0))

    def test_new_game_is_wired_up(self):
        target = self.root / "game"
        subprocess.run([sys.executable, ROOT / "studio/new_game.py", target, "--name", "Test"],
                       check=True, capture_output=True)
        for path in ("project.godot", ".claude/agents/game-designer.md", ".codex/config.toml",
                     ".agents/skills/game-discovery/SKILL.md", "studio/tasks.py", "game-workflow.json"):
            self.assertTrue((target / path).is_file(), path)


if __name__ == "__main__":
    unittest.main()
