# ASTRA PROOF protocol v1 (experimental)

CLAIM: a JSON object with schema "astra-proof-claim/v1", subject, revision, run_id, claims (a list of check IDs). Claim IDs must equal the independent policy set exactly. A producer cannot add, replace or omit a required criterion.

POLICY: schema "astra-proof-policy/v1", subject, revision, run_id, public_keys (dictionary of SHA-256 fingerprints of Ed25519 raw 32-byte public keys to base64 public keys), checks (array of objects). The caller must obtain this file through an independent trusted channel. Never accept a policy supplied solely by the producer as independent. IDs are restricted to ASCII letters, numbers, dot, underscore, colon and hyphen. Maximum 128 checks and 32 keys.

Example policy check: `{"id":"artifact","kind":"artifact","path":"result.txt","sha256":"<64 lowercase hex characters>"}`. For `junit`, use `min_passed` instead of `sha256`. For `attested_junit` include `min_passed`, `attestation_path`, `key_id`, `artifact_path`, and `artifact_sha256`.

EVIDENCE: a local directory containing ordinary bounded files. Paths are relative POSIX-style names set by the policy. Symlinks, path traversal, oversized files and XML DTDs are rejected. The verifier must run with a read-only/immutable evidence directory under the verifier's control: this implementation does not guarantee resistance to concurrent filesystem race attacks. All evidence inputs are 4 MiB maximum. JUnit parsing counts explicit unique testcase identifiers, not declared aggregate numbers, and denies failed, errored or skipped cases. JUnit scope is content only.

VERIFIER: the CLI/SDK consumes only data. For attested JUnit the evidence includes a JSON envelope with keys payload and signature. Payload keys:
```
schema: astra-proof-execution/v1
subject, revision, run_id, check_id
report_sha256, artifact_sha256
counts: {passed, failed, errors, skipped}
key_id
```
Canonical encoding uses Python json.dumps(sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False), then ASCII bytes. Signature is base64 Ed25519 over those bytes. The verifier independently checks report counts, expected digest, run identity and trusted key fingerprint. The observer signs only observations actually made; its private key must remain separate from the claimant. This protocol is not a standardized cross-language JSON canonicalization mechanism; future interoperability may use RFC 8785 after compatibility testing. Run identity must be unique and trusted; it is not an independently authenticated clock.

VERDICT: PASS means all checks passed within their stated scopes; FAIL means at least one check contradicts the supplied policy; PARTIAL means some checks passed and others lack evidence; UNVERIFIED means no check passed and no contradictory evidence was established, or CLI input was invalid. A malformed policy/claim cannot produce PASS.

RECEIPT: deterministic JSON with protocol version, verifier version, policy and claim hashes, context, checks and scoped verdicts. receipt_sha256 hashes the receipt payload without that field. A self-hash does not authenticate a verifier; verify-receipt must recompute using independently trusted input. Use an existing external signing/attestation service for distribution where authenticity is needed.

## Non-goals
No arbitrary execution, deployment permission, malicious content classification, legal or scientific truth, mathematical verification, hardware verification, or proof that a compromised observer is honest. Test count does not prove test coverage or correctness of the specification. A PASS only resolves the checks that the verifier was asked to perform. This deliberately does not automate trust decisions for safety-critical or harmful uses.
