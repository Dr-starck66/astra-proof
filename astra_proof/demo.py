"""A self-contained benign demo. Its key is ephemeral, not an external authority."""
import base64, json, tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from .core import canonical,digest,inspect_junit,verify

def fixture(root):
    root=Path(root)
    artifact=b"version=1\n"; (root/"result.txt").write_bytes(artifact)
    # Execute three simple checks before assembling the observation.
    observations=[("arithmetic",2+2==4),("sorting",sorted([3,1,2])==[1,2,3]),("text","astra".upper()=="ASTRA")]
    report=("<testsuite>"+"".join('<testcase name="%s">%s</testcase>'%(name,"" if ok else "<failure/>") for name,ok in observations)+"</testsuite>").encode()
    (root/"tests.xml").write_bytes(report)
    private=Ed25519PrivateKey.generate()
    public=private.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw); key_id=digest(public)
    context={"subject":"demo","revision":"fixture-v1","run_id":"example-run"}
    policy={"schema":"astra-proof-policy/v1",**context,"public_keys":{key_id:base64.b64encode(public).decode()},
            "checks":[{"id":"artifact","kind":"artifact","path":"result.txt","sha256":digest(artifact)},
                      {"id":"tests","kind":"attested_junit","min_passed":3,"path":"tests.xml","attestation_path":"attestation.json","key_id":key_id,"artifact_path":"result.txt","artifact_sha256":digest(artifact)}]}
    claim={"schema":"astra-proof-claim/v1",**context,"claims":["artifact","tests"]}
    payload={"schema":"astra-proof-execution/v1",**context,"check_id":"tests","report_sha256":digest(report),
             "artifact_sha256":digest(artifact),"counts":inspect_junit(report),"key_id":key_id}
    (root/"attestation.json").write_text(json.dumps({"payload":payload,"signature":base64.b64encode(private.sign(canonical(payload))).decode()}))
    return policy,claim,private

def demo():
    with tempfile.TemporaryDirectory() as d:
        policy,claim,_=fixture(d)
        return verify(policy,claim,d)
