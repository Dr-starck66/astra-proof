# Research note: Policy-bound evidence verification for AI-generated work

**Status:** implementation and synthetic evaluation, not peer-reviewed.

**Hypothesis.** Separating a trusted expected claim, local evidence and a trusted observer's attestation prevents some evidence substitution and replay mistakes that an artifact-identity-only gate cannot detect.

**Method.** The protocol checks artifact identity, JUnit report content and a context-bound Ed25519 attestation. In the demo the observer key is ephemeral, so the demo is not external authentication. Eleven deterministic controlled fault scenarios are repeated 30 times with a fixed shuffle. The benchmark separately records the SHA-256 identity-only comparator. All cases remain in benchmark.json.

**Results.** 330 expected verdicts matched 330 observations, including 300 non-PASS trials and 30 positive trials. The artifact digest comparator accepted 240 of the non-PASS execution-claim trials. The latter comparator was designed for a different scope; its acceptance of intact artifacts is not an error in SHA-256. No claims are made about unseen attacks or real-world software. No independent review or third-party benchmark has occurred.

**Prior work.** This implementation is an isolated Python port of policy/evidence binding and fail-closed semantics inspired by the ASTRA MYTHOS evidence-adapter and signed receipt experiments. Prior private implementation and data are not bundled. Comparable tools include test/eval frameworks (e.g. Inspect AI, MLflow, Promptfoo), provenance systems (in-toto, SLSA, Sigstore), and theorem provers (Lean, Dafny, Z3/cvc5). These tools solve distinct problems; this narrow verifier is not a replacement for them.

**Future validation.** Freeze a held-out corpus of independent CI receipts; have independent maintainers prepare adversarial and positive cases. Adopt interoperable provenance and canonicalization formats after comparison to the exact official specifications. Evaluate version binding, observer compromise, policy provenance, escaping and filesystem races. Publish negative results. No DOI or publication is claimed.
