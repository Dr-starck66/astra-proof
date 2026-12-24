# ASTRA PROOF Ω

**Don't trust AI. Verify it.**

An offline, vendor-neutral Python verifier for narrowly scoped claims about work produced by AI systems. Give it a policy controlled by the verifier, a claim, and the evidence directory. It returns a reproducible receipt, not a confidence score.

```text
Independent policy + claim + local artifacts
                     │
            ASTRA PROOF (data-only)
                     │
  PASS / PARTIAL / FAIL / UNVERIFIED
       + evidence hashes + checked scope
```

## Watch the 30-second experiment

[Download the short demo (MP4)](docs/ASTRA-PROOF-30s.mp4) · [Take the public reproducibility challenge](https://github.com/Dr-starck66/astra-proof/issues/1)

Four actual CLI runs on a synthetic fixture: intact evidence → missing report → modified report → restored bytes. Reproduce with `python examples/evidence_challenge.py` after installation. [Recorded output](docs/evidence-challenge-results.txt). This checks evidence scope, not semantic correctness; the demo observer is not an external authority.

## Quick start

Python 3.10+ and a normal package installation environment.

```sh
python -m pip install .
astra-proof demo
```

The demo actually runs three small local checks, produces a JUnit report and a demo-only Ed25519 attestation, and verifies both. The temporary key is not a trusted external identity. No API key, account or model is required.

For your own evidence, use:

```sh
astra-proof verify --policy policy.json --claim claim.json --evidence ./evidence > receipt.json
astra-proof verify-receipt --policy policy.json --claim claim.json --evidence ./evidence --receipt receipt.json
```

The first command exits 0 for PASS, 1 for FAIL, 2 for PARTIAL, and 3 for UNVERIFIED. The second recomputes the receipt and exits 0 only for an exact match.

## What makes the protocol useful

A model saying "I ran all the tests" is not a test result. A file hash proves identity, not execution. A JUnit report proves what the file says, not who produced it. A trusted observer's signed, scoped attestation supports an execution claim, but only to the extent that the observer is genuinely independent and trustworthy.

ASTRA PROOF consequently distinguishes:
- **Artifact identity:** compare actual bytes to an independently pinned digest.
- **Report content:** count test cases directly from a bounded JUnit XML report.
- **Trusted observer attestation:** check an Ed25519 signature from a key explicitly trusted by policy and bind the report, artifact, check ID and run identity.

It does not execute programs, arbitrary commands, network requests or model prompts from a claim. It is not a sandbox, an LLM evaluator, or a formal proof checker.

## Reproducible benchmark

The test suite includes 24 unit tests. The synthetic benchmark uses eleven fixed scenarios repeated 30 times, including missing evidence, mutated artifacts, invalid signatures, incorrect counts, replay against a distinct run, and an empty report falsely declaring success.

```sh
python -m unittest discover -s tests -v
PYTHONPATH=. python tests/benchmark.py
```

The recorded run has 330/330 correct expected verdicts. There were no false accepts or false rejects **within these fixtures**. A hash-only comparator accepted 240 of 300 non-PASS execution claims because it deliberately checks only the artifact. This is a scope comparison, not a claim that the hash algorithm is broken or an external tool is inferior. Repeated fixtures are not independent samples. See [benchmark results](docs/benchmark.json) for all rows, latency and limits.

## Beta testers: reproduce the exact documented experiment

For comparison with the recorded replay, use the public revision
[`4abd1531622160502cb526227c6188073d1f629c`](https://github.com/Dr-starck66/astra-proof/tree/4abd1531622160502cb526227c6188073d1f629c).
Clone and checkout setup, and dependency installation, are separate from
the offline experiment.

```sh
git clone https://github.com/Dr-starck66/astra-proof.git
cd astra-proof
git checkout 4abd1531622160502cb526227c6188073d1f629c
python -m pip install .
```

The following commands were re-executed successfully on 24 December 2026
using Python 3.12.16 and an already-installed cryptography 50.0.0.
The package installation itself was not re-tested in that replay. These
are POSIX-shell commands; adjust the environment setup for your shell.

```sh
python -m astra_proof demo
python -m unittest discover -s tests -v
PYTHONPATH=. python tests/benchmark.py
PYTHONPATH=. python examples/evidence_challenge.py
```

Expected results: 24 passing unit tests; 330 matching expected verdicts
across eleven repeated synthetic scenarios; and four evidence-challenge
verdicts in order PASS, PARTIAL, FAIL, PASS (CLI exit codes 0, 2, 1, 0).
The benchmark writes a local `docs/benchmark.json` result. Timing will
vary by device. No AI service or account is required for the verifier.

These fixtures do not establish correctness for all real-world claims,
scientific truth, or independent certification. The demo uses a temporary
observer key. Please report your operating system, Python version,
commands, exit codes, unexpected behavior and a minimal synthetic
reproduction in [the public reproducibility challenge](https://github.com/Dr-starck66/astra-proof/issues/1).
Negative results are welcome. Never include secret keys, private files,
personal data or production evidence in an issue.

## For reproducibility

- [Protocol and trust boundary](docs/PROTOCOL.md)
- [Benchmark method and results](docs/benchmark.json)
- [Peer project snapshot](docs/competitors.json)
- [Research note](docs/RESEARCH.md)
- [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Roadmap](ROADMAP.md)

Version 0.1.0, experimental. No claim of production certification, independent peer review, or scientific truth. Project developed within ASTRA Ω, an independent research initiative. See the [license](LICENSE).
