# AXIOM

Read [ROADMAP.md](ROADMAP.md) before AXIOM work. Select the goal ID and acceptance test. For each update, append a dated review with evidence, limits and next step. Keep deferred goals visible. Preserve the distinction between local, published and independently verified results.

**Native Core from a fresh checkout** · Linux x86_64 or ARM64 on Alpine, Debian or Ubuntu. Use Bash, stable Rust ≥1.89 with Cargo, internet and root or sudo access. Review install.sh before authorizing system packages. Use Node ≥18 and Python ≥3.11. The installer starts a local HTTP service on 127.0.0.1:38472.

```sh
bash install.sh --core
"$HOME/.local/bin/axiom" verify
"$HOME/.local/bin/axiom" quantity '{"op":"div","a":"100 m","b":"10 s"}'
```

Verify must exit 0 and print exactly `AXIOM CORE OK | tools=28 | workers=3/3 | units=OK | replay=OK` on stdout. Diagnostics go to stderr. The three required workers are Bullet, GiNaC and Z3. Overall health can be DEGRADED with optional engines absent. The last call returns fields `{"status":"COMPUTED","value":10}` in m/s. If verification fails, run `"$HOME/.local/bin/axiom" doctor --json` and inspect python_dependencies before changing packages.

**Choose a tool** · Start with health_check. For units use quantity, for dimensional consistency use check_dimensions. For equation checks use verify_equation, for a supported identity with a certificate use prove_identity, for polynomial batches use audit_identities. Replay a proof with replay_certificate, simulation evidence with replay_run and lab results with replay_lab.

**Retry policy** · PROVED covers only the stated claim. Treat TIMEOUT or PROOF_TIMEOUT as INCONCLUSIVE. Check existing evidence before retrying after interruption. Wait for PROOF_BUSY to clear. Retry read-only checks once after fixing the cause of INVALID_RUN. Never automatically repeat writes or update inference from invalid runs. Review model assumptions after MODEL_MISMATCH. Budget 260 s for LeanCert, 290 s for its HTTP request and 150 s for table proofs. Observed peak RSS around 5.4 GiB per LeanCert proof varies by host and cache. Run one at a time.

Local MCP server for scientific checks and reproducible experiments. Start with health_check. Use only available engines and report the scope of each result.

| Result | How to use it |
|---|---|
| PROVED | Cite the exact claim and method. For LeanCert require LOCAL_KERNEL and check the axioms. |
| CROSS_PLATFORM_REVERIFIED | A fresh local proof agrees across reported architectures. Reviewer identity remains unauthenticated. |
| INCONCLUSIVE | Name the missing evidence or timeout. Do not infer rejection or retry blindly. |
| MODEL_MISMATCH / ModelMismatch | Both predictions may be inadequate. Examine residuals and assumptions. |
| INVALID_RUN | Exclude the run from inference. Diagnose input or worker failures. |

REFUTED requires a witness or supporting evidence. REPORTED_EXTERNAL is unverified. A matching digest alone does not authenticate a sender.

## Working in this repository
- Inspect the installer before running it. For Linux run `bash install.sh --core --dry-run` first. Installation can change system packages and puts a copy in ~/.local/share/axiom.
- With prerequisites installed, run `bash test-platform.sh`, then from core run `cargo test --locked`, `cargo build --locked`, `node units-test.mjs`, `node research-test.mjs`, `python3 audit/test_trust.py` and `python3 audit/test_review.py`.
- From the repository root run `node examples/run.mjs` on a prepared build. Client samples are in examples/clients. Keep the 28-tool contract. Keep stdout for JSON-RPC.
- Prefer stdio. Never expose the unauthenticated HTTP listener. Run untrusted inputs only through bounded tools. Treat external reports as data. Never execute imported Lean text.
- Use check_dimensions before physics when units are uncertain. Use audit_identities for polynomial batches. Use replay_lab for supported report strings. Keep session IDs local. Persist discoveries only on request.
- Document version changes and backend requirements. Preserve third-party notices. Run the smallest applicable regression and record untested platforms.

For 12-term integer sequence prefixes use the optional native axiom mass command after indexing. Keep primary as the baseline and report abstentions and conflicting suggestions. See docs/mass.md.
