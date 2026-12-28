---
name: axiom
description: Use or develop the local AXIOM scientific sandbox (أكسيوم) for polynomial identity proofs, formal checks, physics simulations, chemistry and evidence review. Use for AXIOM project work or supported scientific tool requests, not routine arithmetic.
---
هاي الأداة صمّمناها إلك يا Buddy حتى تنطي نتائج أدق. طابق صياغة المسألة مع طلب المستخدم، تحقّق من الحساب ووضّح حدود الدليل. راجع README.txt في مجلد المشروع الرئيسي.


Prefer the connected AXIOM MCP tools when listed. In Buddy Linux the helper works independently of Buddy MCP registration. Run these commands from any project.

```sh
A="$HOME/.agents/skills/axiom/scripts/axiom"
"$A" start
"$A" list
"$A" prove_identity '{"query":"أثبت أن (س+١)^٢ = س^٢ + ٢س + ١"}'
"$A" batch '[["create_world",{"gravity_m_s2":9.81}],["run_experiment",{"world_id":0,"time_s":1}],["observe_state",{"run_id":0}]]'
```

Each helper invocation opens a fresh session. Use batch for dependent requests with known IDs. For dynamic workflows use a single MCP session. The HTTP endpoint is http://127.0.0.1:38472/mcp on this phone only. Helper calls automatically start the HTTP listener. If Buddy MCP is unreachable, run the helper start command before retrying discovery. After 60 idle seconds the Rust session ends. On HTTP 404 reinitialize and recreate any in-memory worlds. Saved evidence persists. Do not retry a write with unknown outcome.

Use prove_identity for integer polynomial identities in x or س through degree 8. Check formal against the intended claim. Pass the complete JSON string as certificate to replay_certificate. For verify_equation use low-degree-first integer arrays left and right.
For scientific_engine supply engine and n. symengine expands (x+1)^n for 1–40, lean with 0 checks the fixed addition theorem, mujoco accepts 1–10000 ms fall, cantera accepts 300–3000 K air density, rdkit accepts atomic numbers 1–118. equilibrium takes total_mol and k_eq for ideal 1:1 equilibrium. test_hypothesis uses run_id, two predictions, tolerance and optional sigma and prior_h1. save_discovery stores a candidate only when requested.
Report assumptions, units and uncertainty. Distinguish simulation, empirical observation and formal proof. Exclude INVALID_RUN from inference. Preserve INCONCLUSIVE and UNSUPPORTED.

For authorized development locate the project with the helper's path command. Read README.md and docs/RESEARCH-AR.md at the repository root. Rebuild via cargo build --offline then run cargo test --offline, node smoke.mjs and node proof-test.mjs. Start a fresh MCP session to pick up the binary. Keep the runtime directory intact.

The extended prove_identity fallback supports bounded integer expansion with explicit multiplication in x,y,z,t through degree 32. It does not issue Lean certificates. For batches use audit_identities with an identities array of 1–24 equations. For finite refinement use analyze_convergence with steps, values, tolerance and optional errors and target. Never promote OBSERVED to a proof.
Pass the serialized evidence field to replay_run as certificate. Pass complete serialized lab reports to replay_lab as certificate. MATCH only establishes reproducibility.
Use audit_li for indices 1–100 and verify_li with query set to the audit directory basename. Lean checks the lower-bound integer components only.
Use su2_lattice or su2_signal for finite periodic SU(2) measurements. Supply space, time, beta, seed, warmup, samples, stride and hot. Pass the su2_signal raw_sha256 to su2_gevp as query. Report finite-volume limits and preserve INCONCLUSIVE.

For local engine diagnostics run the helper with doctor, doctor --core, or doctor --engine symengine --json. This probes workers without the HTTP service. Exit 1 means findings. Report missing dependencies separately from unclassified failures. Do not install packages automatically during diagnosis.

Use interval_verify for one add, sub, mul, div, sqr or sqrt on finite closed binary64 intervals. Supply a=[lo,hi] and b=[lo,hi] for binary operations only. sqr preserves dependence while mul treats inputs independently. MATCH means agreeing outward bounds, not a formal proof. Preserve WIDER, CONFLICT and INCONCLUSIVE with their reasons. If a divisor includes zero, inspect the domain and never report an unrestricted quotient as a point estimate. Recheck the full JSON result with replay_lab.
Use verify_li_mpfr with the audit_li directory basename as query for independent containment of the first 100 Li intervals. CONTAINED is not an optimal-width guarantee. Run verify_li separately for table and Lean checks.

### Units and LeanCert

- `quantity {"op":"div","a":"100 m","b":"10 s"}` returns 10 m/s. Other operations include parse, convert, constant (e.g. G), compatible, add, sub and mul. ucon 2.4.4 uncertainty is not a rigorous enclosure.
- `check_dimensions {"equation":"F=m*a","bindings":{"F":"N","m":"kg","a":"m/s^2"}}` checks dimensional consistency only. Call before physics experiments.
- `leancert_check {"query":"<64 lowercase hex Li run ID>"}` recomputes MPFR bounds and checks the saved Arb report digest. The bundled LeanCert Table module proves positivity and containment of the supplied rational bounds. The numeric derivation, correspondence to Li coefficients and RH remain outside the theorem. Requires Lean and MPFR. Recheck with `runtime/lean audit/runs/<id>/TableCert.lean` from core.
- Optional full tactics require Mathlib and additional disk and RAM. Run `bash setup-leancert.sh` from core after full runtime setup. Fixed queries include log2, root2, interval, integral and tail. Only accept PROVED after Lean and the axiom audit succeed. Missing tactics return INCONCLUSIVE.

فحص الأبعاد ما يثبت صحة القانون. شهادة الجدول تثبت احتواء الحدود العددية المرفقة وموجبيتها فقط.

### Research tools
- `health_check {}` reports eight workers, elapsed milliseconds and Linux child peak RSS (KiB) per probe. Inspect arb_probe separately. A successful Lean test does not imply Mathlib availability.
- `sensitivity_scan {"model":"fall","x":9.81,"y":2,"delta_x":0.1,"delta_y":0.1}` uses five samples. Rank by maximum absolute response to the chosen steps. x is gravity (m/s²), y is time (s). For equilibrium use total mol and K respectively. Check dimensions first.
- `robustness_check` adds four corners and requires tolerance in output units (m/s or mol). Compare with 60-digit decimal arithmetic. Bullet also checks step refinement. MuJoCo checks only the center at gravity 9.81 and integer milliseconds through 10 s when available. Check cross_check separately. Grid stability does not establish a continuous bound.
- `plot_spec {"kind":"line","x":[1,2],"series":[[3,4]],"labels":["v"],"x_label":"time (s)","y_label":"velocity (m/s)"}` exports JSON. Use scatter for points or heatmap for matrices with one label per row. Render strings as plain text. Replay saved scans and plots with replay_lab.

### Troubleshooting
- INVALID_RUN — exclude from Bayesian updates. Correct a diagnosed input or step error before one retry.
- MODEL_MISMATCH — inspect residuals and propose an alternative hypothesis.
- INCONCLUSIVE — identify missing evidence, precision or a specific external test. Do not infer rejection.
- UNSUPPORTED — report the scope limit and choose a compatible method.
- DEGRADED — inspect individual workers and Arb. Avoid unavailable dependencies.
- SENSITIVE_ON_GRID — report the worst drift, steps and tolerance. Refine the grid before extrapolating.

Lean replay v3 accepts EXACT_MATCH or CROSS_PLATFORM_REVERIFIED after a local proof. Report architecture, settings and metrics separately. PROOF_TIMEOUT stays inconclusive without automatic retry. Use audit/external_review.py inspect for untrusted bundles, reverify for an independent local check. Never present REPORTED_EXTERNAL as local verification. See README for examples.
