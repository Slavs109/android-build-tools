import importlib.util
import pathlib
import tempfile
import unittest
spec=importlib.util.spec_from_file_location("passport",pathlib.Path(__file__).parents[1]/"scripts"/"studio-release-quality.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class QualityTests(unittest.TestCase):
    def passport(self,apk):
        return {"schema_version":1,"repository":"Slavs109/game","source_commit":"a"*40,"run_id":123,"attempt":1,
            "release_class":"production","branch":"dev","version":"1.0","reviewer":"test fixture","reviewed_at":"2026-12-26T00:00:00Z",
            "artifact":{"filename":apk.name,"sha256":m.digest(apk),"bytes":apk.stat().st_size},
            "signing":{"certificate_sha256":"b"*64,"expected_certificate_sha256":"b"*64,"production_identity":True},
            "gates":{g:{"status":"pass","evidence":"synthetic test fixture","source_commit":"a"*40,"run_id":123,"attempt":1} for g in m.GATES},
            "findings":[],"actual_visual_review":True,"preview_or_deferred_tests":False}
    def check(self,p,apk):
        return m.validate_passport(p,apk,"Slavs109/game","a"*40,123,1)
    def test_exact_candidate_and_tampered_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            apk=pathlib.Path(d)/"fixture.apk";apk.write_bytes(b"fixture not real APK")
            p=self.passport(apk);self.assertEqual(self.check(p,apk),[])
            apk.write_bytes(b"changed bytes")
            self.assertIn("APK bytes do not match passport",self.check(p,apk))
    def test_preview_missing_visual_and_stale_gate_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            apk=pathlib.Path(d)/"fixture.apk";apk.write_bytes(b"fixture")
            p=self.passport(apk);p["release_class"]="preview";p["actual_visual_review"]=False
            p["gates"]["maestro"]["attempt"]=2;p["gates"]["visual_gameplay_review"]["status"]="unknown"
            self.assertGreaterEqual(len(self.check(p,apk)),4)
    def test_open_critical_and_wrong_cert_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            apk=pathlib.Path(d)/"fixture.apk";apk.write_bytes(b"fixture")
            p=self.passport(apk);p["findings"]=[{"priority":"P0","status":"open"}];p["signing"]["expected_certificate_sha256"]="c"*64
            e=self.check(p,apk);self.assertIn("unresolved blocking finding 0",e);self.assertIn("signing certificate continuity mismatch",e)
    def test_missing_gate_blocks(self):
        with tempfile.TemporaryDirectory() as d:
            apk=pathlib.Path(d)/"fixture.apk";apk.write_bytes(b"fixture")
            p=self.passport(apk);del p["gates"]["emulator_install_launch"]
            self.assertIn("missing mandatory gate: emulator_install_launch",self.check(p,apk))
    def test_compare_requires_equivalent_conditions_and_flags_regression(self):
        base={k:"same" for k in m.CONDITIONS};base.update(repository="Slavs109/game",commit="a"*40,evidence="baseline",metrics={"fps":60,"apk_bytes":100})
        cur=dict(base,commit="b"*40,evidence="candidate",metrics={"fps":45,"apk_bytes":106})
        r=m.compare(base,cur);self.assertEqual(r["status"],"review_required");self.assertEqual(sum(x["status"]=="regression_lead" for x in r["metrics"]),2)
        self.assertEqual(m.compare(base,dict(cur,device="different"))["status"],"unknown")
    def test_fingerprint_stable_and_separates_defects(self):
        a=m.fingerprint("Slavs109/game"," Combat ","Pillar","Emitter leak")
        self.assertEqual(a,m.fingerprint("slavs109/game","combat","pillar","emitter  leak"))
        self.assertNotEqual(a,m.fingerprint("slavs109/game","combat","pillar","different"))
if __name__=="__main__":unittest.main()
