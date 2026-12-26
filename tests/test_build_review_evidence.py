import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("build_review", Path(__file__).parents[1] / "scripts" / "build-review-evidence.py")
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)

class InventoryTest(unittest.TestCase):
    def test_empty_is_not_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            result = review.inspect(Path(directory))
            self.assertEqual(result["status"], "REVIEW_REQUIRED")
            self.assertIn("tests", result["missing_categories"])
            self.assertIn("apk", result["missing_categories"])

    def test_failed_junit_and_crash_are_leads(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "test-results.xml").write_text('<testsuite><testcase name="okay"/><testcase name="bad"><failure>secret</failure></testcase></testsuite>')
            (root / "logcat.txt").write_text("FATAL EXCEPTION: main\nsecret")
            (root / "screen.png").write_bytes(b"not an actual screenshot")
            (root / "game.apk").write_bytes(b"123")
            result = review.inspect(root)
            self.assertEqual(result["status"], "REVIEW_REQUIRED")
            self.assertTrue(any(x["kind"] == "junit_observation" and x["failed"] == 1 for x in result["observations"]))
            self.assertTrue(any(x["kind"] == "crash_or_anr_marker" for x in result["observations"]))
            self.assertEqual(result["inventory"]["apk"][0]["bytes"], 3)
            self.assertNotIn("secret", str(result))

    def test_dtd_xml_not_parsed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "junit.xml").write_text('<!DOCTYPE testsuite><testsuite/>')
            result = review.inspect(root)
            self.assertEqual(result["observations"][0]["kind"], "unreadable_test_xml")
            self.assertEqual(result["status"], "REVIEW_REQUIRED")

if __name__ == "__main__":
    unittest.main()
