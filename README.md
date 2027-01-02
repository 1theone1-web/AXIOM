# AXIOM · Local scientific verification for AI agents

[شجرة الأهداف والمرحلة القادمة](ROADMAP.md)

[Volume conjecture experiment](experiments/cable/) · Replay 22 samples in Python. Experimental CLI commands are separate from the 28 MCP tools.

**Native Core from a fresh checkout** · Linux x86_64 or ARM64 on Alpine, Debian or Ubuntu. Use Bash, stable Rust ≥1.89 with Cargo, internet and root or sudo access. Review install.sh before authorizing system packages. Use Node ≥18 and Python ≥3.11. The installer starts a local HTTP service on 127.0.0.1:38472.

```sh
bash install.sh --core
"$HOME/.local/bin/axiom" verify
"$HOME/.local/bin/axiom" quantity '{"op":"div","a":"100 m","b":"10 s"}'
```

Verify must exit 0 and print exactly `AXIOM CORE OK | tools=28 | workers=3/3 | units=OK | replay=OK` on stdout. Diagnostics go to stderr. The three required workers are Bullet, GiNaC and Z3. Overall health can be DEGRADED with optional engines absent. The last call returns fields `{"status":"COMPUTED","value":10}` in m/s. If verification fails, run `"$HOME/.local/bin/axiom" doctor --json` and inspect python_dependencies before changing packages.

**Use AXIOM when** a claim needs a polynomial check, dimensional analysis, bounded arithmetic, simulation or a replayable proof.
**Do not use it for** unrestricted theorem proving, experimental validation of a simulation or conclusions beyond a finite sample.

Start with `health_check {}`. Try `quantity {"op":"div","a":"100 m","b":"10 s"}` → `COMPUTED`, 10 m/s.
[Connect an agent](examples/README.md) · [28 tools](llms.txt) · [Trust rules](AGENTS.md) · [Replay evidence](experiments/lean-v3/) · [Apache-2.0](LICENSE)

> **Mission:** Enhance the logical reasoning, scientific verification, and epistemic honesty of AI models and agents.
>
> **الهدف:** تعزيز قدرة نماذج الذكاء الاصطناعي والوكلاء (AI Agents) على التفكير المنطقي، والتحقق العلمي بالبرهان والتجربة بدل التخمين، والاعتراف بحدود الأدلة عند تعذّر الحسم.

Created by **THE ONE** with development assistance from **ChatGPT (OpenAI)** and **Gemini (Google)**.

**Taz — AXIOM design and report review assistant.**

**Layla — AXIOM testing and review assistant (Muse)**.

أنشأ **THE ONE** مشروع AXIOM بمساعدة **ChatGPT (OpenAI)** و**Gemini (Google)** في التطوير.

**تاز — مساعدة مراجعة تصميم AXIOM وتقاريره.**

**ليلى — مساعدة اختبار وتدقيق AXIOM (Muse)**

> **Note:** The optional Android monitoring app is intentionally **not** included in this repository. It is a secondary viewer only. AXIOM's core value lives here: the Rust orchestrator, isolated scientific engines, MCP server, proof certificates, and agent skill.

---

## Research update · 28 MCP tools

AXIOM now checks batches of equations, replays saved results across sessions, audits finite Li coefficients and studies SU(2) signals on periodic Euclidean lattices. See the [change log and reproduction commands](CHANGELOG.md) or [الدليل العربي للتحديث](docs/RESEARCH-AR.md).

The finite Li audit reproduced all 16 overlapping table entries. The nine SU(2) chains yielded no qualifying mass plateau. Neither experiment settles the associated open problem.

## Why AXIOM?

Language models are strong at proposing ideas, yet unreliable when forced to do symbolic algebra, formal proofs, physics simulation, or uncertainty tracking purely in token space. AXIOM gives any MCP-compatible model or agent a **local, isolated scientific sandbox** with structured evidence tracking so it can:

- Verify mathematical identities formally or return an explicit counterexample.
- Replay proof certificates independently to detect tampering.
- Run isolated physics, chemistry, and symbolic algebra workers under timeout and address-space guards.
- Compare competing hypotheses against simulation outputs with Gaussian Bayesian updating and duplicate-evidence protection.
- Separate `PROVED`, `REFUTED`, `INCONCLUSIVE`, `MODEL_MISMATCH`, `UNSUPPORTED`, and `INVALID_RUN` instead of hallucinating certainty.

---

## Architecture

- **Orchestrator (`core/src/`):** Rust library (`axiom-core`) implementing the state machine, append-only local evidence ledger, resource guard, Bayesian hypothesis update, and `rmcp` MCP server (`stdio` and local HTTP wrapper `core/mcp-http.mjs`).
- **Isolated Engine Workers (`core/src/isolation.rs`, `core/engines.cpp`, `core/runtime/`):** Each of the eight original workers executes in a separate subprocess communicating via compact JSON with worker-only timeouts (12s default, 35s for Lean, Z3 5s external / 3s internal) and `RLIMIT_AS` limits (4096 MiB for Lean 4, 1024 MiB for others). A crash (`SIGSEGV`) or timeout (`SIGKILL`) logs `INVALID_RUN` without crashing the MCP server or corrupting the ledger.

**Separate proof processes.** The worker limits above apply to the base Lean checks. LeanCert uses a 260 s tactic deadline or a 150 s table deadline. The HTTP proof and lab replay deadline is 290 s. The proof lock serializes work without imposing the base worker memory cap. See [V3 samples](experiments/lean-v3/) for observed peak child RSS.

- **Portable Agent Skill (`skill/`):** Reusable `SKILL.md` + helper script (`skill/scripts/axiom`) so agents know how to invoke AXIOM, interpret uncertainty, and start the local listener on demand.
- **On-Demand Lifecycle:** `core/mcp-http.mjs` listens on `http://127.0.0.1:38472/mcp` and automatically closes each idle Rust session after **60 seconds** (pings do not extend the lease) to save battery and memory. Saved evidence remains on disk.

### Scientific Engines (original Alpine ARM64 runtime)

| Engine | Role in AXIOM |
|---|---|
| **Bullet** | Double-precision rigid-body free-fall simulation |
| **GiNaC** | Exact symbolic polynomial expansion/comparison |
| **Z3** | SMT constraint solving & counterexample search |
| **SymEngine** | Fast symbolic expansion `(x+1)^n` (`n = 1..40`) |
| **Lean 4** (`4.37.1`) | Formal proof verification (`Check.lean` & `grind` certificates) |
| **MuJoCo** (`3.17.0`) | Physics simulation (`1..10000 ms` free fall) |
| **RDKit** (`2026.09.3`) | Periodic table atomic weight lookup (`Z = 1..118`) |
| **Cantera** (`3.2.0`) | Air density calculation at `101325 Pa` (`300..3000 K`) |

---

## MCP Tools (28)

| Tool | Purpose |
|---|---|
| `health_check` | Live Doctor probe of eight workers and an Arb check |
| `sensitivity_scan` | Rank two local perturbations |
| `robustness_check` | Evaluate a nine-point grid against a reference |
| `plot_spec` | Export labeled JSON for line, scatter or heatmap plots |
| `quantity` | Unit conversions, arithmetic and physical constants |
| `check_dimensions` | Test equation dimensions |
| `leancert_check` | Check finite bound tables or fixed LeanCert goals |
| `create_world` | Create a vacuum free-fall world with specified `gravity_m_s2` |
| `run_experiment` | Run Bullet simulation for `time_s`, recording analytic & step deltas |
| `observe_state` | Retrieve a recorded run result by `run_id` |
| `equilibrium` | Ideal closed 1:1 `A <-> B` chemical equilibrium given external `k_eq` and `total_mol` |
| `verify_equation` | Check integer polynomial identity (degree 0–8) via GiNaC + Z3 |
| `scientific_engine` | Call isolated `symengine`, `lean`, `mujoco`, `cantera`, or `rdkit` worker |
| `prove_identity` | Lean path for one integer variable through degree 8. Exact expansion fallback for up to four variables through degree 32 |
| `replay_certificate` | Recompute a proof or expansion certificate and compare its contents |
| `test_hypothesis` | Compare two predictions against a run (Gaussian Bayesian update with `sigma`, `prior_h1`, `tolerance`; prevents duplicate evidence weighting) |
| `save_discovery` | Persist a candidate discovery locally (never claims universal proof) |
| `interval_verify` | Compare maryada 0.3.1 against 256-bit FLINT/Arb endpoint bounds |
| `replay_run` | Recompute a saved evidence object in fresh session state |
| `audit_identities` | Check up to 24 polynomial equations and test counterexamples by substitution |
| `analyze_convergence` | Check finite refinement trends, uncertainty bounds and target agreement |
| `replay_lab` | Repeat a lab report and compare its contents |
| `audit_li` | Compute 100 Li intervals at 384 bits and compare 16 published entries |
| `verify_li` | Cross-check at 512 bits using a second formula and recheck the Lean file |
| `verify_li_mpfr` | Recompute Li 1–100 without Arb or binary64 and check [exact decimal containment](docs/LI-MPFR.md) |
| `su2_lattice` | Simulate periodic Wilson SU(2) in three spatial dimensions and Euclidean time |
| `su2_signal` | Compare raw and spatially smoothed operators on identical configurations |
| `su2_gevp` | Analyze two-operator correlation matrices and check candidate mass plateaus |

---

## Interval verification

```sh
A="$HOME/.agents/skills/axiom/scripts/axiom"
"$A" interval_verify '{"op":"sqr","a":[-1,1]}'
"$A" interval_verify '{"op":"div","a":[1,2],"b":[-1,1]}'
```

Inputs are finite, ordered binary64 bounds. Decimal input is converted to binary64 first. Use `sqr` for a repeated variable and `mul` for independent operands. Supported operations are add, sub, mul, div, sqr and sqrt. For bounded, defined inputs the Arb helper evaluates corner extrema (also zero inside a square) and rounds outward to binary64. The comparison concerns a single operation. It does not bound modelling or series truncation errors.

- **MATCH** means equal outer bounds. **WIDER** means maryada encloses a narrower Arb result.
- **CONFLICT** means a certified endpoint range lies outside the maryada interval. **INCONCLUSIVE** covers ambiguous rounding, unavailable Arb, domain issues and overflow. Nonfinite endpoints use strings `-inf` and `+inf`.
- Pass the whole JSON result as a string to `replay_lab`. Reproduction is not a Lean proof.

Rust 1.89 or newer is required. Full installation requires FLINT/Arb headers and runs `node interval-test.mjs`. A core build without Arb still returns maryada results, marked INCONCLUSIVE. To enable cross-checks after installing FLINT, rebuild inside core with `AXIOM_REQUIRE_ARB=1 cargo build --locked`. Keep the build directory with the executable.

## Archive — initial release tests and benchmarks · d1f0acb

The archived initial results live under [`experiments/results/`](experiments/results/).

### 1. Rust Core & Spec Suite (`experiments/results/TESTS.txt`)
- **16 / 16 passing** (`12` state-machine & evidence-ledger spec tests in `core/tests/spec.rs`: `accept`, `crash`, `duplicate`, `invalid_units`, `leak`, `ledger`, `malformed`, `mismatch`, `missing`, `revision_limit`, `revision_success`, `tie`; plus `4` unit tests: `adapter::tests::bayes`, `adapter::tests::guard`, `proof::tests::bilingual`, `proof::tests::reject`).

### 2. End-to-End MCP Smoke Test (`experiments/results/MCP-tests.txt`)
- All 10 MCP tools discovered and exercised via an independent Node MCP client (`core/smoke.mjs`).
- Bullet free fall (`g = 9.81 m/s²`, `t = 2 s`): `v = -19.619999999999916 m/s` (analytic error `8.53e-14`, step delta `2.13e-14`).
- `symengine` `(x+1)^4` → `1 + 4*x + 6*x**2 + 4*x**3 + x**4`
- `lean` (`Check.lean`) → `true`
- `mujoco` (`100 ms` fall) → `-0.981 m/s`
- `cantera` (`300 K`, `101325 Pa`) → `1.176819 kg/m³`
- `rdkit` (`Z = 6`) → `12.011`

### 3. Bilingual Autoformalization & Proof Certificates (`experiments/results/proof-results.txt`)
- Arabic valid claim `أثبت أن (س+١)² يساوي س²+٢س+١` → **`PROVED`** via Lean 4 (`theorem axiom_identity ... := by grind`), GiNaC (`true`), and Z3 (`unsat`).
- English false claim `Prove (x+1)^2=x^2+1` → **`REFUTED`** with counterexample `x = 1` (`4 ≠ 2`), GiNaC (`false`), Z3 (`sat`).
- Modified certificate rejected by `replay_certificate` (covered by `proof::tests::reject`).

### 4. Fault Isolation Test (`experiments/results/fault.txt`)
- Simulated Z3 crash (`SIGSEGV`, signal `11`) → captured as **`INVALID_RUN`** while the MCP server stayed alive.
- Simulated Z3 hang → killed by timeout after `12005.97 ms` (signal `9`) → captured as **`INVALID_RUN`**.

### 5. On-Device Engine Benchmark (ARM64 Linux, `experiments/results/benchmark.csv`)
Measured across 48 runs (1 cold + 5 warm runs per engine):

| Engine | First (ms) | Median next 5 (ms) | Max peak (MiB) | Median CPU (ms) |
|---|---:|---:|---:|---:|
| bullet | 34.77 | 54.62 | 16.43 | 38.07 |
| ginac | 28.56 | 41.03 | 10.68 | 23.19 |
| z3 | 67.17 | 77.46 | 24.05 | 57.30 |
| symengine | 129.76 | 167.76 | 35.75 | 96.98 |
| mujoco | 86.73 | 149.65 | 38.08 | 88.29 |
| rdkit | 71.33 | 83.69 | 10.68 | 50.71 |
| cantera | 158.04 | 167.53 | 38.48 | 99.51 |
| lean | 1756.91 | 1822.20 | 507.63 | 995.04 |

### 6. Exploratory Research Experiments
These are **finite numerical experiments**, not solutions to open Millennium/Clay problems:

- **Riemann Zeta Finite Check ([`experiments/riemann/riemann.c`](experiments/riemann/riemann.c)):** Using FLINT `acb_dirichlet_zeta_nzeros` and `acb_dirichlet_hardy_z_zeros`, verified **649** disjoint zero intervals on the critical line `Re(s) = 1/2` up to height `1000` with zero violations in the tested interval. Does **not** prove the Riemann Hypothesis.
- **SU(2) Kogut–Susskind Plaquette Ladder ([`experiments/yang-mills-ladder/ym_ladder.mjs`](experiments/yang-mills-ladder/ym_ladder.mjs)):**
  - Single-plaquette model `H_nm = n(n+2)δ_nm − t(δ_{n,m+1} + δ_{n,m-1})`: improved Gershgorin bound on `{u_0 = 0}` gives `E_1 ≥ min(3−t, 8−2t)` (`2.0` at `t=1`, positive for `t < 3`, compared with the earlier `3−2t` bound).
  - Coupled 2-plaquette SU(2) gauge-invariant basis `|n1, n2, nr⟩` using exact Wigner `6j²` matrix elements (`nMax = 8`, 215 states). Verified exact operator identities on interior states: `[χ_{1/2}(U1), χ_{1/2}(U2)]` max error `5.55e-16` and `χ_{1/2}(U1)² = 1 + χ_1(U1)` sum-rule max error `4.44e-16`.
  - Sample gaps: at `t = 1`, `3.354585` (2-plaquette) vs `3.426289` (1-plaquette); at `t = 8`, `9.069539` (2-plaquette) vs `9.914956` (1-plaquette). Does **not** solve the 4D Yang–Mills mass gap problem.

---

## How to Install & Enable Inside AI Models / Agents

### 1. Detect and install

Run from a clean checkout. Previewing the plan makes no changes.

```bash
bash install.sh --dry-run
bash install.sh
```

| Host | Automatic choice |
|---|---|
| Alpine Linux ARM64, including mobile Linux | Full, original pinned ARM64 runtime |
| Alpine Linux x86_64 | Core. Use `--docker` for a full Linux image |
| Debian 12/13 or Ubuntu 24.04 on x86_64 or ARM64 | Full native Linux setup with a dedicated Python environment |
| Windows via WSL2 | Run inside a supported Debian or Ubuntu installation |
| Other Docker hosts on x86_64 or ARM64 | Explicit `bash install.sh --docker` |

**Options** — `--core` skips optional runtime installation. It retains Bullet, GiNaC, Z3, numerical diagnostics and the Python research lab. The server still lists the same tools. Calls needing absent dependencies can fail or be inconclusive. `--full` requires a supported full backend and never silently selects core. `--docker` builds locally, without publishing an image. Combine any one option with `--dry-run`. Run `bash test-platform.sh` to check installer routing.

Use a current stable Rust toolchain (at least 1.89) from [rustup](https://rustup.rs/) on Debian/Ubuntu, Python 3.11–3.13 and Node 18+. Run as your normal user with sudo available for system packages. Alpine uses its own Rust packages. Allow at least 8 GB for a full installation and more for Docker. Older installations remain untouched. If a previous skill occupies the destination, review it before migrating. The installer copies the checkout to `~/.local/share/axiom`. To retry, run the same command from that directory. Avoid copying a populated runtime or target directory between architectures.

The glibc backend uses architecture-specific Lean 4.37.1 archives checked against SHA-256 and pinned Python wheels for SymEngine, MuJoCo, Cantera and RDKit. Worker versions may differ from the Alpine table and are reported per result. Re-run Li audits after upgrading because their source hashes include the Lean launcher and FLINT integration.

**Validation** — The Alpine ARM64 core and installed runtime were tested on device. Debian, Ubuntu, x86_64, WSL2 and Docker routes are experimental. Routing tests and wheel availability checks do not establish runtime compatibility.

#### Check the installation

Run the following from the checkout or use the installed shortcut when `~/.local/bin` is on PATH.

```bash
python3 core/doctor.py
axiom doctor
axiom doctor --core
axiom doctor --engine symengine --json
```

The doctor runs small, fixed worker probes with time and memory limits. It works without the MCP listener. It does not install anything. Exit code 0 means all selected probes passed, 1 indicates a diagnostic finding and 2 means invalid arguments. The scope is the eight worker engines. Core mode checks Bullet, GiNaC and Z3 only. The CPU, OS, versions when available and elapsed milliseconds appear in the report.

| Status | Interpretation |
|---|---|
| OK | The worker passed its example |
| MISSING | A required file, executable, Python module or shared library was identified as missing |
| BLOCKED | The core binary or prlimit is unavailable |
| FAILED | The process failed without a confirmed missing dependency |
| TIMEOUT | The process exceeded its time budget |
| WRONG_RESULT | The worker returned success but the example check failed |

Both text and JSON reports include `exit_code`. In a shell pipeline, the default status usually belongs to the final command. In Bash use `set -o pipefail` before piping to `tee`, or capture the doctor status directly as below.

```sh
rc=0
axiom doctor --json > doctor.json || rc=$?
printf 'doctor exit code = %s\n' "$rc"
exit "$rc"
```

إذا مرّرت التقرير عبر `tee` أو `jq` فقد يظهر كود آخر أمر في السلسلة. اقرأ `exit_code` من التقرير أو احفظ كود الفحص مباشرة كما في المثال.

For an existing installation, rebuild the core after updating for detailed worker diagnostics. Use `python3 core/doctor.py` if an older local helper is still installed. In Docker, use `docker run --rm --entrypoint python3 axiom:local /opt/axiom/core/doctor.py`.

لفحص المحركات استخدم `axiom doctor`. لفحص محرك واحد استخدم `axiom doctor --engine symengine`. إذا ظهر MISSING راجع اسم المتطلب المفقود واقتراح التثبيت. عند استخدام نسخة النواة فقط يكفي `axiom doctor --core`. لا يغيّر الفحص إعدادات الجهاز.

#### Docker with stdio

```bash
bash install.sh --docker
docker run --rm -i axiom:local
```

The container starts the MCP server on stdin/stdout. For persistent evidence mount Docker volumes at `/opt/axiom/core/runs` and the required `/opt/axiom/core/audit/runs*` directories individually. For both architectures with a configured buildx builder, use `docker buildx build --platform linux/amd64,linux/arm64 --output type=oci,dest=axiom.tar .`. Cross-platform builds require suitable builders or emulation.

### 2. Connect via MCP (`stdio`)
Add AXIOM to any MCP-capable agent client (Claude Desktop, Cursor, OpenCode, custom agent harness):

```json
{
  "mcpServers": {
    "axiom": {
      "command": "/absolute/path/to/core/target/debug/axiom-core",
      "args": []
    }
  }
}
```

### 3. Connect via Local HTTP MCP
Start the on-demand loopback HTTP server (no API key; keep bound to `127.0.0.1`):

```bash
cd core
node mcp-http.mjs
# Endpoint: http://127.0.0.1:38472/mcp
# Health:   http://127.0.0.1:38472/health
```

Register in your MCP client settings:
- **Name:** `AXIOM`
- **URL:** `http://127.0.0.1:38472/mcp`
- **API Key:** *(leave empty)*

Each session closes automatically after 60 seconds of inactivity; expired sessions return HTTP `404` and require a fresh `initialize`.

### 4. Use the Shared Agent Skill
Copy `skill/` to `~/.agents/skills/axiom` (and optionally symlink `~/.claude/skills/axiom`). Agents with shell access can then run:

```sh
A="$HOME/.agents/skills/axiom/scripts/axiom"
"$A" start
"$A" list
"$A" prove_identity '{"query":"أثبت أن (س+١)^٢ = س^٢ + ٢س + ١"}'
"$A" batch '[["create_world",{"gravity_m_s2":9.81}],["run_experiment",{"world_id":0,"time_s":1}],["observe_state",{"run_id":0}]]'
```

See [`skill/SKILL.md`](skill/SKILL.md) and [`docs/AGENT-BRIEF-AR.md`](docs/AGENT-BRIEF-AR.md) for the exact prompt contract given to agents.

---

## Limitations & Security Notes

- The local HTTP server has **no API key** — keep it bound strictly to `127.0.0.1`.
- Extended polynomial checks use exact integer arithmetic with operation limits. These checks have no Lean certificate.
- The research tools run local Python and compiled helpers outside the original Rust worker memory guard. Use trusted local inputs. Large lattice runs can consume significant CPU and storage.
- `equilibrium` models an ideal 1:1 closed reaction using an externally supplied `k_eq`; it does not compute `k_eq` from molecular structure.
- `test_hypothesis` assumes a Gaussian measurement error (`sigma` supplied by the caller) across two hypotheses.
- Simulations are conditional on their stated assumptions (e.g. vacuum, constant gravity) and are **never** empirical observations.
- The `RLIMIT_AS` limit caps virtual address space, not physical RSS.

---

## التثبيت التلقائي

نفّذ `bash install.sh --dry-run` لعرض النظام والمعالج وخطة التثبيت دون تعديل الجهاز، ثم `bash install.sh` للتثبيت. يختار Alpine على ARM64 التثبيت الكامل، وعلى x86_64 النواة فقط. يستهدف المسار الكامل الجديد Debian وUbuntu على المعماريتين، ويعمل مستخدم Windows من داخل WSL2. يمكن اختيار `--core` للنواة أو `--full` للكامل أو `--docker` لبناء صورة محلية. المسارات الجديدة تجريبية، والاختبار الفعلي هنا كان على Alpine ARM64.

## الملخص بالعربية

طوّر THE ONE نواة AXIOM من ١٠ إلى ٢٨ أداة MCP. تشمل الإضافات فحص المعادلات على دفعات، وإعادة الحساب، وتحليل التقارب، وتدقيق معاملات لي، ومحاكاة شبكات SU(2). بقي تطبيق أندرويد منفصلاً عن المستودع.

طابقت الحسابات ١٦ قيمة مشتركة مع جدول ماسلانكا. أثبت Lean إيجابية بسط ومقام الحدود الدنيا فقط. وفي تسع سلاسل محاكاة لم تظهر كتلة مستقرة تستوفي شروط الفحص. لا تحسم هذه النتائج فرضية ريمان أو فجوة الكتلة.

راجع [تفاصيل الأدوات وأمثلة الاستخدام](docs/RESEARCH-AR.md) و[تعليمات التثبيت](docs/AGENT-BRIEF-AR.md).

### Units and LeanCert

- `quantity {"op":"div","a":"100 m","b":"10 s"}` returns 10 m/s. Other operations include parse, convert, constant (e.g. G), compatible, add, sub and mul. ucon 2.4.4 uncertainty is not a rigorous enclosure.
- `check_dimensions {"equation":"F=m*a","bindings":{"F":"N","m":"kg","a":"m/s^2"}}` checks dimensional consistency only. Call before physics experiments.
- `leancert_check {"query":"<64 lowercase hex Li run ID>"}` recomputes MPFR bounds and checks the saved Arb report digest. The bundled LeanCert Table module proves positivity and containment of the supplied rational bounds. The numeric derivation, correspondence to Li coefficients and RH remain outside the theorem. Requires Lean and MPFR. Recheck with `runtime/lean audit/runs/<id>/TableCert.lean` from core.
- Optional full tactics require Mathlib and additional disk and RAM. Run `bash setup-leancert.sh` from core after full runtime setup. Fixed queries include log2, root2, interval, integral and tail. Only accept PROVED after Lean and the axiom audit succeed. Missing tactics return INCONCLUSIVE.

فحص الأبعاد ما يثبت صحة القانون. شهادة الجدول تثبت احتواء الحدود العددية المرفقة وموجبيتها فقط.

LeanCert reports record trust.mode, trust.verification and trust.axioms. Only LOCAL_KERNEL means the local checker succeeded with approved dependencies. Treat all received JSON as untrusted. Pass the entire report string to replay_lab. LOCALLY_REVERIFIED requires a fresh local proof and an accepted V3 comparison. Missing prerequisites are inconclusive. Earlier reports without trust fields must be regenerated. The verifier never executes imported Lean code.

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

### LeanCert reproducibility
Use the pinned Lean 4.37.1 and Mathlib v4.37.1 (58f6e1abecd1dd1ec62c854c5c1d0aa266502bcf). Run bash setup-leancert.sh from core. Rerun after an interrupted cache download to reuse available entries. The installer uses one Lean thread by default and isolates host tools on Alpine. The fixed goals have a 260 s subprocess budget, table checks 150 s, and proof/replay HTTP requests 290 s. A timeout remains inconclusive. Fresh process means a new Lean invocation with uncontrolled OS file cache. It does not certify a cold boot.

The installer records extensions/lean-artifacts.json after a trusted build. Back up this manifest and its SHA-256 independently before updating. Run python3 audit/artifacts.py before a high-assurance replay to hash the live Lean bin, shared libraries, IR and compiled Lean modules and compare against the recorded manifest. Do not use --record to resolve unexplained differences. This local baseline cannot authenticate an upstream download. It excludes OS libraries, hardware state and unrelated engines. Routine checks hash the recorded manifest and selected files directly. Review dependency changes, update pins, rebuild in a separate directory and issue new reports after upgrades.

Legacy fingerprint v1 hashes the complete LeanCert JSON report except fingerprint itself using SHA-256 and Python json.dumps with sort_keys=True, ensure_ascii=False, separators=(',',':'), allow_nan=False encoded in UTF-8. It is a change detector, not a signature. Timings and sensor samples belong in a separate measurement file. Old reports may match the rederived statement and source without matching a new environment. Never execute supplied Lean source to check an import.

### LeanCert report v2
Each SHA-256 input is a compact sorted UTF-8 JSON array [schema, domain, payload] with schema axiom.lean.v2. See fingerprints() in core/audit/leancert_check.py for exact fields.

* semantic (claim-and-source) covers the statement, source digest, axiom audit, run and scope where applicable. Compare this first across architectures. Identical mathematical claims written differently can have different digests.
* platform binds the architecture, selected artifacts, checker and dependency revisions.
* execution binds both earlier digests, settings and all report fields except fingerprints, including elapsed milliseconds, Linux memory snapshot and peak child RSS. A fresh run normally changes this value. These measurements are self-reported. The hashes are not signatures.

Replay rejects duplicate keys in the certificate string, legacy schemas and inconsistent hashes. It regenerates a fixed goal. See V3 comparison rules below. Use the original JSON file without reformatting. Do not trust an imported execution history.

Routine checks compare content and resolved paths before and after execution for the Lean launcher and binary, checker and artifact helper. Fixed goals also check Lake, lake-manifest.json, artifact manifest, Mathlib.Init and LeanCert.Tactic as entry points. The latter two and the binaries must match the recorded hashes. Table mode checks the table module and hashes the MPFR driver and constants source. This is not an immutable snapshot. Transient substitutions reverted between samples and changes outside selected files can escape detection. Run python3 audit/artifacts.py from core for all recorded files. On the ARM64 test phone this took 165.21 seconds for 76,287 files during other activity.

One proof at a time per core directory. PROOF_BUSY means another proof holds the advisory lock. The memory snapshot reports KiB, nullable zram detection and RLIMIT_AS in bytes (-1 means unlimited). Serialization does not enforce a RAM cap. A child peak is not total system memory. Run python3 audit/test_http_timeout.py on an idle fully installed core to test HTTP interruption with a 35-second deadline on port 39483.

### Replay v3 and external review
The replay schema is axiom.replay.v3. Certificates keep axiom.lean.v2 so existing semantic hashes remain comparable. This is a reliability update with 28 MCP tools.

* EXACT_MATCH requires an approved local kernel result, the same fixed goal and source, matching audit, platform and configuration. Timings need not match.
* CROSS_PLATFORM_REVERIFIED requires the same claim, source and kernel audit, and a different reported CPU architecture and platform fingerprint. The local machine verifies the proof. It cannot authenticate the foreign machine or reviewer. Check comparisons.settings separately.
* ENVIRONMENT_DIFF and SETTINGS_DIFF isolate changes on the same architecture. A changed checker can cause ENVIRONMENT_DIFF on a previous release.
* SEMANTIC_MISMATCH describes a difference in statement or scope, not mathematical refutation. PROOF_SOURCE_DIFF and TRUST_DIFF distinguish other evidence changes. INVALID_CERTIFICATE means the input failed structural or integrity checks.
* execution_completed describes local proof success. comparisons.measurements_identical compares observed metrics. execution_record_identical compares the entire execution hash. Neither metric authenticates an external run.
* Proof timeouts return INCONCLUSIVE with reason PROOF_TIMEOUT and retry_automatically=false. The long HTTP deadline produces a structured MCP text result. Unrelated transport failures can still be HTTP errors.

For a new reviewer, install Lean and LeanCert inside core (no external symlink targets), use bash setup-leancert.sh and verify the trusted baseline with python3 audit/artifacts.py. From core, replace REVIEWER with a public handle. The exported JSON contains host memory statistics, selected paths and captured Lean stdout/stderr. Review it before sharing.

```sh
ref=../experiments/lean-v3/log2.json
python3 audit/external_review.py export "$ref" REVIEWER > review.json
python3 audit/external_review.py inspect "$ref" review.json
python3 audit/external_review.py reverify "$ref" review.json
python3 audit/test_review.py
```

Repeat for interval, root2, integral and tail. Export runs the selected fixed goal. Inspect validates the envelope, claimed reviewer label, output digest, goal, axiom log and certificate digests without running Lean. REPORTED_EXTERNAL always remains unverified. Reverify appends a separate local_replay verdict. No signatures or remote attestation are implied. The raw log is the decoded combined Lean process output, not system telemetry. Failed runs are not exported as proofs.

[Experimental native knot commands](docs/knot.md)

[Experimental sequence discovery](docs/discovery.md) · Native CLI, finite evidence only.

[Local research pilot](docs/research.md) · Synthetic benchmarks, opt-in expression library and finite Li difference checks.

[Bounded daily research cycle](docs/research.md#daily-cycle) · [Single-plaquette spectral experiment and Lean sign counts](experiments/ym-sturm/README.md)

[Local OEIS mass-learning pilot](docs/mass.md) · Native helper, optional offline sequence forecast comparison and recorded results.
