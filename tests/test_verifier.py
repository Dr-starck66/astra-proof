import copy, json, pathlib, tempfile, time, unittest
from astra_proof.core import verify, verify_receipt, Invalid, loads, digest, canonical
from astra_proof.demo import fixture

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.temp.name)
        self.policy,self.claim,self.key=fixture(self.root)
    def tearDown(self): self.temp.cleanup()
    def result(self): return verify(self.policy,self.claim,self.root)
    def rewrite(self,name,fn):
        p=self.root/name;v=json.loads(p.read_text());fn(v);p.write_text(json.dumps(v))
    def test_valid(self): self.assertEqual(self.result()["verdict"],"PASS")
    def test_replay_receipt(self):
        r=self.result();self.assertTrue(verify_receipt(r,self.policy,self.claim,self.root))
        r["checks"][0]["scope"]="PROOF_OF_TRUTH";r["receipt_sha256"]=digest(canonical({k:v for k,v in r.items() if k!="receipt_sha256"}))
        self.assertFalse(verify_receipt(r,self.policy,self.claim,self.root))
    def test_receipt_not_replayable_after_change(self):
        r=self.result();(self.root/"result.txt").write_text("different")
        self.assertFalse(verify_receipt(r,self.policy,self.claim,self.root))
    def test_missing_attestation(self):
        (self.root/"attestation.json").unlink();self.assertEqual(self.result()["verdict"],"PARTIAL")
    def test_all_missing(self):
        for f in self.root.iterdir():f.unlink()
        self.assertEqual(self.result()["verdict"],"UNVERIFIED")
    def test_unrelated_report(self):
        self.policy["run_id"]=self.claim["run_id"]="new";self.assertEqual(self.result()["verdict"],"FAIL")
    def test_wrong_signature(self):
        self.rewrite("attestation.json",lambda a:a.update(signature="AAAA"))
        self.assertEqual(self.result()["verdict"],"FAIL")
    def test_changed_artifact(self):
        (self.root/"result.txt").write_bytes(b"edited");self.assertEqual(self.result()["verdict"],"FAIL")
    def test_false_counts(self):
        self.rewrite("attestation.json",lambda a:a["payload"]["counts"].update(passed=400))
        self.assertEqual(self.result()["verdict"],"FAIL")
    def test_report_changed(self):
        (self.root/"tests.xml").write_text("<testsuite><testcase name='a'/><testcase name='b'/><testcase name='c'/></testsuite>")
        self.assertEqual(self.result()["verdict"],"FAIL")
    def test_empty_report(self):
        (self.root/"tests.xml").write_text("<testsuite tests='99' failures='0'/>")
        self.assertEqual(self.result()["verdict"],"FAIL")
    def test_failed_test(self):
        (self.root/"tests.xml").write_text("<testsuite><testcase name='a'><failure/></testcase></testsuite>")
        self.assertEqual(self.result()["verdict"],"FAIL")
    def test_skipped_test(self):
        (self.root/"tests.xml").write_text("<testsuite><testcase name='a'><skipped/></testcase></testsuite>")
        self.assertEqual(self.result()["verdict"],"FAIL")
    def test_wrong_key(self):
        k=self.policy["checks"][1]["key_id"];self.policy["public_keys"][k]="AA=="
        self.assertEqual(self.result()["verdict"],"FAIL")
    def test_path_escape(self):
        for p in ["../secret","/etc/passwd","test/../x","C:\\x","foo//bar"]:
            with self.subTest(p=p):
                self.policy["checks"][0]["path"]=p;self.assertEqual(self.result()["verdict"],"FAIL")
    def test_symlink(self):
        self.root.joinpath("result.txt").unlink()
        self.root.joinpath("result.txt").symlink_to("/dev/null")
        self.assertEqual(self.result()["verdict"],"FAIL")
    def test_duplicate_json(self):
        with self.assertRaises(Invalid):loads(b'{"x":1,"x":2}')
    def test_claim_omits_required_check(self):
        self.claim["claims"]=["tests"]
        with self.assertRaises(Invalid):self.result()
    def test_duplicate_claim_id(self):
        self.claim["claims"]=["artifact","artifact"]
        with self.assertRaises(Invalid):self.result()
    def test_unknown_claim(self):
        self.claim["claims"]=["artifact","not-trusted"]
        with self.assertRaises(Invalid):self.result()
    def test_dtd(self):
        (self.root/"tests.xml").write_text("<!DOCTYPE a><testsuite><testcase name='a'/></testsuite>")
        self.assertEqual(self.result()["verdict"],"FAIL")
    def test_duplicate_testcase(self):
        (self.root/"tests.xml").write_text("<testsuite><testcase name='a'/><testcase name='a'/><testcase name='a'/></testsuite>")
        self.assertEqual(self.result()["verdict"],"FAIL")
    def test_report_only_does_not_claim_execution(self):
        self.policy["checks"][1]={"id":"tests","kind":"junit","path":"tests.xml","min_passed":3}
        r=self.result();self.assertEqual(r["verdict"],"PASS");self.assertEqual(r["checks"][1]["scope"],"REPORT_CONTENT_ONLY")
    def test_unknown_kind(self):
        self.policy["checks"][1]["kind"]="execute-anything"
        with self.assertRaises(Invalid):self.result()

if __name__=="__main__":unittest.main()
