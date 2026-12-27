import datetime, json, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "studio"))
import knowledge, monitor

NOW = datetime.datetime(2026, 12, 26, tzinfo=datetime.timezone.utc)


class Knowledge(unittest.TestCase):
    def test_seeded_entries_are_valid_and_found(self):
        entries = json.loads((knowledge.ROOT / "game-knowledge/entries.json").read_text())
        self.assertEqual([], [p for e in entries for p in knowledge.problems(e)])
        self.assertEqual("godot-json-parse-logs-error", knowledge.search(entries, ["godot", "save"])[0]["id"])
        self.assertEqual([], knowledge.search(entries, ["zzzz"]))

    def test_add_rejects_secrets_and_unproven_claims(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "game-knowledge").mkdir()
            entry = root / "e.json"
            good = {"id": "a", "kind": "lesson", "title": "t", "tags": ["x"], "status": "observed", "source": "s", "solution": "y"}
            for bad in ({**good, "solution": "ghp_" + "a" * 30}, {**good, "status": "verified"}):
                entry.write_text(json.dumps(bad))
                self.assertEqual(1, knowledge.main(["--root", tmp, "add", str(entry)]))
            entry.write_text(json.dumps(good))
            self.assertEqual(0, knowledge.main(["--root", tmp, "add", str(entry)]))
            self.assertEqual(1, knowledge.main(["--root", tmp, "add", str(entry)]))


class Monitor(unittest.TestCase):
    def test_ranking_and_unknown_is_never_healthy(self):
        projects = [{"repo": "a/game", "priority": 1}, {"repo": "a/hidden", "priority": 0}]
        run = lambda conclusion: {"name": "Build", "head_branch": "main", "conclusion": conclusion, "html_url": "u"}
        data = {"a/game": {"runs": [run("failure"), run("success")],
                           "pulls": [{"number": 1, "updated_at": "2026-11-01T00:00:00Z", "html_url": "p"}]}, "a/hidden": None}
        kinds = [r["kind"] for r in monitor.report(projects, data, NOW)]
        self.assertEqual(["build-failed", "stalled", "unknown"], kinds)

    def test_fixed_build_is_not_reported(self):
        run = lambda conclusion: {"name": "Build", "head_branch": "main", "conclusion": conclusion, "html_url": "u"}
        self.assertEqual([], monitor.findings("a/b", {"runs": [run("success"), run("failure")], "pulls": []}, NOW))


if __name__ == "__main__":
    unittest.main()
