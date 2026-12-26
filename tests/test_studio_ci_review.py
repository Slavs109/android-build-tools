import importlib.util,json,pathlib,tempfile,unittest
spec=importlib.util.spec_from_file_location("studio",pathlib.Path(__file__).parents[1]/"scripts/studio-ci-review.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class TestPacket(unittest.TestCase):
    def test_failure_and_passing_job_error_are_not_certified(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);e=root/"e";l=root/"l";e.mkdir();l.mkdir()
            (l/"123.log").write_text("ERROR: test lead\nPRIVATE_TOKEN=secret")
            (e/"game.apk").write_bytes(b"fake")
            p=m.build_packet("Slavs109/demo","dev","a"*40,123,2,"android",{"test":"success","build":"failure"},{"jobs":[{"name":"build","id":2,"conclusion":"failure","steps":[{"name":"export","conclusion":"failure"}]}]},{"artifacts":[]},e,l,"success")
            self.assertEqual(p["status"],"REVIEW_REQUIRED")
            self.assertEqual(p["review_key"],"Slavs109/demo:123:2")
            self.assertTrue(any(f["type"]=="failed_job" for f in p["findings"]))
            self.assertTrue(any(f["type"]=="log_error_marker" for f in p["findings"]))
            self.assertNotIn("PRIVATE_TOKEN",json.dumps(p))
            self.assertEqual(p["provider_status"]["claude"],"not_run_by_inventory")
    def test_empty_test_never_promoted(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);e=root/"e";l=root/"l";e.mkdir();l.mkdir()
            p=m.build_packet("Slavs109/demo","dev","a"*40,123,1,"test",{"test":"success"},{},{},e,l,"unavailable")
            self.assertEqual(p["status"],"REVIEW_REQUIRED")
            self.assertTrue(any(f["type"]=="missing_evidence" for f in p["findings"]))
if __name__=="__main__":unittest.main()
