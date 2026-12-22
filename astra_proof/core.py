"""Data-only verification. This module never executes or downloads claim-supplied code."""
import base64
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

MAX_BYTES = 4 * 1024 * 1024
HEX64 = re.compile(r"[a-f0-9]{64}\Z")
ID = re.compile(r"[a-zA-Z0-9._:-]{1,128}\Z")
CONTEXT = {"subject", "revision", "run_id"}

class Invalid(ValueError): pass
class Missing(ValueError): pass

def digest(data):
    return hashlib.sha256(data).hexdigest()

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")

def strict_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise Invalid("DUPLICATE_JSON_KEY")
        out[key] = value
    return out

def reject_constant(_):
    raise Invalid("NONFINITE_JSON")

def loads(raw):
    try:
        return json.loads(raw, object_pairs_hook=strict_object, parse_constant=reject_constant)
    except (ValueError, UnicodeError, RecursionError) as e:
        raise Invalid("INVALID_JSON") from e

def require(condition, reason):
    if not condition: raise Invalid(reason)

def exact_keys(obj, keys):
    require(type(obj) is dict and set(obj) == keys, "INVALID_FIELDS")

def valid_id(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None

def valid_hash(value):
    return isinstance(value, str) and HEX64.fullmatch(value) is not None

def safe_read(root, name):
    require(isinstance(name, str) and 0 < len(name) <= 512 and "\\" not in name
            and "\x00" not in name, "INVALID_EVIDENCE_PATH")
    p = PurePosixPath(name)
    require(not p.is_absolute() and p.parts and all(x not in (".", "..") for x in p.parts)
            and str(p) == name and ":" not in name, "INVALID_EVIDENCE_PATH")
    root = Path(root).resolve(strict=True)
    file = root
    for part in p.parts:
        file = file / part
        require(not file.is_symlink(), "SYMLINK_REJECTED")
    try:
        resolved = file.resolve(strict=True)
        require(resolved.is_relative_to(root) and resolved.is_file(), "NONREGULAR_EVIDENCE")
        with resolved.open("rb") as f: content = f.read(MAX_BYTES + 1)
    except FileNotFoundError as e: raise Missing("EVIDENCE_MISSING") from e
    except OSError as e: raise Missing("EVIDENCE_UNAVAILABLE") from e
    require(len(content) <= MAX_BYTES, "EVIDENCE_TOO_LARGE")
    return content

def inspect_junit(raw):
    require(b"<!DOCTYPE" not in raw.upper() and b"<!ENTITY" not in raw.upper(), "XML_DTD_REJECTED")
    # UTF-8 only; alternate encodings could obscure a DTD marker.
    try: doc = raw.decode("utf-8")
    except UnicodeError as e: raise Invalid("INVALID_XML_ENCODING") from e
    require("\x00" not in doc and not re.search(r"encoding\s*=\s*['\"](?!utf-8['\"])", doc[:200],re.I), "INVALID_XML_ENCODING")
    try: xml = ET.fromstring(doc)
    except ET.ParseError as e: raise Invalid("INVALID_XML") from e
    require(xml.tag in ("testsuite", "testsuites"), "WRONG_REPORT_TYPE")
    cases = list(xml.iter("testcase"))
    require(0 < len(cases) <= 50000, "NO_TEST_CASES_OR_LIMIT")
    seen=set(); counts={"passed":0,"failed":0,"errors":0,"skipped":0}
    allowed={"failure","error","skipped","system-out","system-err","properties"}
    for case in cases:
        key=(case.get("classname",""),case.get("name",""))
        require(bool(key[1]) and key not in seen, "DUPLICATE_OR_MISSING_TEST_ID")
        seen.add(key)
        require(all(c.tag in allowed for c in case), "UNKNOWN_TEST_RESULT")
        flags=[c.tag for c in case if c.tag in ("failure","error","skipped")]
        require(len(flags)<=1, "AMBIGUOUS_TEST_RESULT")
        counts[{"failure":"failed","error":"errors","skipped":"skipped"}.get(flags[0] if flags else "", "passed")]+=1
    return counts

def validate_policy(policy):
    exact_keys(policy, CONTEXT | {"schema","checks", "public_keys"})
    require(policy["schema"]=="astra-proof-policy/v1" and all(valid_id(policy[k]) for k in CONTEXT),"INVALID_POLICY_CONTEXT")
    require(type(policy["public_keys"]) is dict and len(policy["public_keys"])<=32,"INVALID_TRUST_STORE")
    require(type(policy["checks"]) is list and 0 < len(policy["checks"])<=128,"INVALID_CHECKS")
    ids=set()
    for c in policy["checks"]:
        require(type(c) is dict,"INVALID_CHECK")
        kind=c.get("kind")
        keys={"id","kind","path"}
        if kind=="artifact": keys|={"sha256"}
        elif kind=="junit": keys|={"min_passed"}
        elif kind=="attested_junit": keys|={"min_passed","attestation_path","key_id","artifact_path","artifact_sha256"}
        else: raise Invalid("UNKNOWN_CHECK_KIND")
        exact_keys(c,keys)
        require(valid_id(c["id"]) and c["id"] not in ids, "DUPLICATE_OR_BAD_CHECK_ID")
        ids.add(c["id"])
        if kind=="artifact": require(valid_hash(c["sha256"]),"INVALID_EXPECTED_DIGEST")
        if kind!="artifact": require(type(c["min_passed"]) is int and 0<c["min_passed"]<=50000,"INVALID_TEST_REQUIREMENT")
        if kind=="attested_junit":
            require(c["key_id"] in policy["public_keys"] and valid_hash(c["artifact_sha256"]), "UNKNOWN_KEY_OR_ARTIFACT")
    return ids

def attestation(policy, c, root, report_hash, counts):
    artifact_hash=digest(safe_read(root,c["artifact_path"]))
    require(artifact_hash==c["artifact_sha256"],"ARTIFACT_DIGEST_MISMATCH")
    att=loads(safe_read(root,c["attestation_path"]))
    exact_keys(att, {"payload","signature"})
    payload=att["payload"]
    expected={"schema":"astra-proof-execution/v1",**{k:policy[k] for k in CONTEXT},
              "check_id":c["id"],"report_sha256":report_hash,"artifact_sha256":artifact_hash,
              "counts":counts,"key_id":c["key_id"]}
    require(canonical(payload)==canonical(expected),"ATTESTATION_SCOPE_OR_RESULT_MISMATCH")
    try:
        pub=base64.b64decode(policy["public_keys"][c["key_id"]],validate=True)
        signature=base64.b64decode(att["signature"],validate=True)
        require(digest(pub)==c["key_id"],"KEY_FINGERPRINT_MISMATCH")
        Ed25519PublicKey.from_public_bytes(pub).verify(signature,canonical(payload))
    except Exception as e: raise Invalid("ATTESTATION_SIGNATURE_INVALID") from e
    return artifact_hash

def verify(policy, claim, evidence_root):
    """Policy is independently supplied. The claim and evidence are untrusted data."""
    ids=validate_policy(policy)
    exact_keys(claim,CONTEXT|{"schema","claims"})
    require(claim["schema"]=="astra-proof-claim/v1" and all(claim[k]==policy[k] for k in CONTEXT),"CLAIM_CONTEXT_MISMATCH")
    require(type(claim["claims"]) is list and all(valid_id(x) for x in claim["claims"]),"INVALID_CLAIM_IDS")
    require(len(claim["claims"])==len(ids) and set(claim["claims"])==ids,"CLAIM_SET_MISMATCH")
    results=[]
    for c in policy["checks"]:
        kind=c["kind"]; result={"id":c["id"],"kind":kind}
        try:
            raw=safe_read(evidence_root,c["path"]); h=digest(raw); result["evidence_sha256"]=h
            if kind=="artifact": require(h==c["sha256"],"ARTIFACT_DIGEST_MISMATCH")
            else:
                counts=inspect_junit(raw); result["counts"]=counts
                require(counts["passed"]>=c["min_passed"] and counts["failed"]==counts["errors"]==counts["skipped"]==0,"TEST_REQUIREMENT_NOT_MET")
                if kind=="attested_junit":
                    result["artifact_sha256"]=attestation(policy,c,evidence_root,h,counts)
            result.update(verdict="PASS",scope={"artifact":"ARTIFACT_IDENTITY_ONLY","junit":"REPORT_CONTENT_ONLY","attested_junit":"TRUSTED_OBSERVER_ATTESTATION_ONLY"}[kind])
        except Missing as e: result.update(verdict="UNVERIFIED",reason=str(e))
        except (Invalid,TypeError,KeyError,ValueError,RecursionError) as e:result.update(verdict="FAIL",reason=str(e) if isinstance(e,Invalid) else "INVALID_EVIDENCE")
        results.append(result)
    verdicts={x["verdict"] for x in results}
    verdict="FAIL" if "FAIL" in verdicts else "PASS" if verdicts=={"PASS"} else "PARTIAL" if "PASS" in verdicts else "UNVERIFIED"
    payload={"schema":"astra-proof-receipt/v1","verifier":"astra-proof/0.1.0", "policy_sha256":digest(canonical(policy)),
             "claim_sha256":digest(canonical(claim)), "context":{k:policy[k] for k in sorted(CONTEXT)},
             "verdict":verdict,"checks":results,"limitation":"Evidence checks are not a proof of semantic correctness or independent execution beyond the trusted observer."}
    return {**payload,"receipt_sha256":digest(canonical(payload))}

def verify_receipt(receipt, policy, claim, evidence_root):
    """Recompute, do not trust a receipt's self-hash."""
    try: return canonical(receipt)==canonical(verify(policy,claim,evidence_root))
    except (Invalid,Missing,TypeError,ValueError,OSError): return False
