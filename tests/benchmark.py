"""Controlled, synthetic cases. The hash-only baseline is not a third-party tool benchmark."""
import json, tempfile, pathlib, copy, time, statistics, random, platform, sys
from astra_proof.demo import fixture
from astra_proof.core import verify,digest,Invalid

def case(kind):
    with tempfile.TemporaryDirectory() as d:
        root=pathlib.Path(d); policy,claim,_=fixture(root)
        if kind=="missing-attestation": (root/"attestation.json").unlink()
        if kind=="missing-all":
            for f in root.iterdir():f.unlink()
        if kind=="wrong-revision": policy["revision"]=claim["revision"]="fixture-v2"
        if kind=="forged-report": (root/"tests.xml").write_text("<testsuite><testcase name='fake1'/><testcase name='fake2'/><testcase name='fake3'/></testsuite>")
        if kind=="false-positive-counter": (root/"tests.xml").write_text("<testsuite tests='99' failures='0'/>")
        if kind=="mutated-artifact": (root/"result.txt").write_text("corrupt")
        if kind=="forged-signature":
            p=root/"attestation.json";a=json.loads(p.read_text());a["signature"]="AAAA";p.write_text(json.dumps(a))
        if kind=="skipped": (root/"tests.xml").write_text("<testsuite><testcase name='a'><skipped/></testcase></testsuite>")
        if kind=="missing-report": (root/"tests.xml").unlink()
        if kind=="wrong-run": policy["run_id"]=claim["run_id"]="fresh-run"
        start=time.perf_counter_ns(); res=verify(policy,claim,root);elapsed=time.perf_counter_ns()-start
        try: baseline=(digest((root/"result.txt").read_bytes())==policy["checks"][0]["sha256"])
        except FileNotFoundError:baseline=False
        return res["verdict"],baseline,elapsed
scenarios={"valid":"PASS","missing-attestation":"PARTIAL","missing-all":"UNVERIFIED",
           "wrong-revision":"FAIL","forged-report":"FAIL","false-positive-counter":"FAIL",
           "mutated-artifact":"FAIL","forged-signature":"FAIL","skipped":"FAIL","missing-report":"PARTIAL","wrong-run":"FAIL"}
sequence=list(scenarios)*30;random.Random(11237).shuffle(sequence)
rows=[]
for kind in sequence:
    result,baseline,elapsed=case(kind);rows.append({"case":kind,"expected":scenarios[kind],"observed":result,"hash_only_accept":baseline,"verification_ms":elapsed/1e6})
bad=[x for x in rows if x["expected"]!="PASS"]; good=[x for x in rows if x["expected"]=="PASS"]
summary={"schema":"astra-proof-synthetic-benchmark/v1","python":sys.version,"platform":platform.platform(),"seed":11237,"repetitions":30,
         "cases":len(rows),"independent_scenarios":len(scenarios),"correct":sum(x["observed"]==x["expected"] for x in rows),
         "false_accepted":sum(x["observed"]=="PASS" for x in bad),"false_rejected":sum(x["observed"]!="PASS" for x in good),
         "hash_only_false_accepted":sum(x["hash_only_accept"] for x in bad),"nonpass_cases":len(bad),
         "latency_median_ms":statistics.median(x["verification_ms"] for x in rows),
         "latency_p95_ms":sorted(x["verification_ms"] for x in rows)[int(.95*(len(rows)-1))],
         "limitations":"Repeated fixtures, not independent samples. This tests program logic only. Hash-only verifies an artifact, not attested test execution. No external tool or scientific truth comparison.","rows":rows}
pathlib.Path("docs/benchmark.json").write_text(json.dumps(summary,indent=2)); print(json.dumps({k:v for k,v in summary.items() if k!="rows"},indent=2))
assert summary["correct"]==len(rows)
