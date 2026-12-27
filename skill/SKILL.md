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
