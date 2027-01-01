## Knot experiments (native CLI)

Eight experimental commands, a reproducible cable scan, derivative checks and numerical scope notes. MCP tool count unchanged.

## Agent startup checks (unreleased)

Native verify command, Python dependency diagnostics, independent smoke cases, tool selection and retry rules, and executable llms.txt examples. Docker and hosted CI remain unverified.

## Agent Discovery packaging follow-up (unreleased)

Experimental multi-stage Docker build and release worker routing, general-purpose installation paths, historical benchmark labels, 28 example inputs and a schema checker. CI and GHCR publishing remain templates pending authorization and live testing.

## Agent Discovery V1

Added agent instructions and trust semantics, a tool index, six MCP examples with replay, six client templates, experimental Docker profiles, an OCI registry draft, an optional CI template, citation and Apache-2.0 licensing. Credits include Taz for design and report review. The MCP tool count remains 28.

## Replay v3

Separate proof completion from measurement equality, distinguish cross-architecture verification, return structured proof timeouts and exchange untrusted reviewer bundles offline. Certificate v2 remains readable.

## LeanCert v2

Separate claim, platform and execution fingerprints. Serialize proof workers, check selected files twice and terminate HTTP worker groups on timeout.

## Reproducibility update

Pinned proof budgets, recorded Lean artifacts and report fingerprints, negative trust tests and explicit unit limitations. No additional MCP tools.

## Research diagnostics · 28 MCP tools

Added live health probes, finite sensitivity and robustness scans, plot data export and agent troubleshooting guidance.

## Units and certified tables · 24 MCP tools

Added quantity, check_dimensions and leancert_check with replay, pinned ucon, a bundled LeanCert table checker and optional full tactics. See README for proof scope.

# Research update

Compared with the [initial release](https://github.com/1theone1-web/AXIOM/commit/d1f0acbc6faafc09d003b159db6669ceb85d33b8), the core exposes 19 MCP tools, up from 10. The Android application remains separate. [تفاصيل التحديث بالعربية](docs/RESEARCH-AR.md)

## Nine new tools

- **Reproducibility** — `replay_run` re-executes a deterministic scientific engine, free fall or equilibrium calculation from its evidence object. Saved evidence includes stable parameters, result type, available version information and an Arabic explanation. The session ledger is `evidence.jsonl`. `replay_lab` compares whole reports for polynomial batches, convergence and lattice analyses. Matching reports establish reproducibility within the recorded setup. The ledger is unsigned.
- **Mathematics** — `audit_identities` checks up to 24 explicit polynomial equalities and evaluates both sides at proposed counterexamples. `analyze_convergence` distinguishes agreement among the last four measurements from agreement with a supplied target. It estimates order and Richardson extrapolation only under documented conditions. Finite agreement cannot establish an infinite limit.
- **Li coefficients** — `audit_li` computes 100 intervals using FLINT/Arb with 384-bit precision. All 16 overlapping entries in the Maślanka table matched at printed precision. The rows at 500, 1000 and 2000 lie outside this audit. `verify_li` uses a second formula at 512 bits with the same library. Lean checks positivity of the integer numerators and denominators of the computed lower bounds. The analytic enclosure calculation remains outside Lean. This does not prove the Riemann hypothesis.
- **Lattice gauge theory** — `su2_lattice` simulates periodic Wilson SU(2) on small 3+1 dimensional Euclidean lattices. `su2_signal` compares raw operators with four spatial APE steps. `su2_gevp` runs a two-operator variational analysis with block jackknife checks. Nine chains at a single coupling yielded no qualifying adjacent mass plateau. Physical volumes were not matched, and no continuum extrapolation or physical mass-gap claim follows. [Arabic results](experiments/results/research/SU2-ar.txt)

## Changes to existing tools

- `prove_identity` retains the original single-variable Lean route and adds bounded integer expansion for x, y, z and t through degree 32. Use explicit multiplication. `replay_certificate` supports both paths. Extended expansion returns `lean=false`.
- JSON replay handles integral floats such as 2.0 serialized as 2. Stable fields are compared without a numerical tolerance. Failed executions provide no successful evidence.
- Lean worker timeout increased to 35 seconds. The local MCP response timer is 240 seconds. Clients may need longer timeouts for lattice runs.
- The Alpine ARM64 installer includes Python, NumPy and FLINT development files. Existing users should update the checkout inside their installed AXIOM-Buddy directory and run `bash install.sh` there. Review local changes first. Existing skill copies are preserved. Restart the MCP listener after updating.

## Reproduce the checks

Run from the repository root after installing dependencies. Initial release benchmarks remain in their original files.

```sh
cd core
cargo build --locked
cargo test --locked
node smoke.mjs
node proof-test.mjs
node stress.mjs
node lab-test.mjs
python3 audit/test_poly.py
python3 audit/test_gevp.py
python3 audit/run.py
python3 audit/test_verify.py
```

Pass the printed audit directory basename to `node verify-li-test.mjs RUN_ID`. To repeat the GEVP analysis on the archived measurements, use a fresh checkout. The archive contains numeric data, metadata and reference outputs. The Python report script checks exact agreement, which may vary with numerical library versions.

```sh
cd core
unzip -n ../experiments/results/research/su2-data.zip
python3 audit/gevp_report.py
node gevp-test.mjs
```

To generate new measurements instead, use a separate clean working directory under a fresh installation. Run the following in order from `core`. The longer chains can take several minutes.

```sh
node su2-test.mjs
node signal-test.mjs
python3 audit/signal_followup.py
python3 audit/gevp_chains.py
node gevp-test.mjs
python3 audit/gevp_report.py
```

## Validation on Alpine ARM64

A separate build using the locked dependencies and installed scientific runtime passed 17 Rust tests, 82 stress checks, 18 lab cases and 16 extended polynomial cases. The MCP smoke, proof and worker fault suites passed. The Li verifier rejected four altered samples. GEVP reproduced all nine archived reports and passed the synthetic mass and basis-change checks. A fresh runtime download was not tested.

## Platform installer

- Detect Linux distribution and 64-bit CPU before copying files. Added a read-only preview and explicit core, full and Docker choices.
- Kept Alpine ARM64 workers. Added experimental Debian/Ubuntu workers using native Lean and an isolated Python environment. The Rust adapter records package versions for reproducibility.
- Handle split Arb/FLINT headers and Bullet libraries with a double-precision suffix. Added Docker build instructions and installer routing tests.

## Worker diagnostics

Added `axiom doctor` with eight local engine probes, individual and core-only checks, Arabic status labels, JSON output and suggested next steps. The installer adds a shortcut under ~/.local/bin when the name is free. Existing commands are preserved. Diagnostic tests exercise missing components, invalid results, worker failures and timeouts.

## Interval verification · 20 MCP tools

Added interval_verify and replay_lab support for six operations with maryada 0.3.1 and optional FLINT/Arb cross-checks. The full installer requires the Arb helper. Minimum Rust is now 1.89. Includes 20 MCP cases plus unit tests for overlap, conflict and invalid domains.

## Independent Li verification · 21 MCP tools

Added [verify_li_mpfr](docs/LI-MPFR.md) for exact containment comparisons against saved decimal bounds. Uses MPFR, GMP and integer intervals with an explicit Euler–Maclaurin tail bound. Includes regressions for sub-binary64 displacements, partial overlaps and reversed bounds. Existing maryada and Arb checks remain available.
