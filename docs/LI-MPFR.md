# Independent Li interval check

Run `audit_li`, then pass the last component of its output directory as `query` to `verify_li_mpfr`. From the installed core directory:

```sh
A="$HOME/.agents/skills/axiom/scripts/axiom"
"$A" audit_li
# Replace RUN_ID with the directory basename, 64 hex digits.
"$A" verify_li_mpfr '{"query":"RUN_ID"}'
python3 audit/test_li_mpfr.py RUN_ID
node verify-li-test.mjs RUN_ID
```

The initial report requires the existing Arb and Lean setup. The independent check of a saved report needs Python 3, GCC, MPFR and GMP development packages. The worker compiles a fixed C helper in a temporary directory. It reads the selected report, checks its SHA-256 against its directory name and writes `mpfr.json` beside it. Integer endpoints in that file are multiplied by 2⁻⁶⁴⁰. The digest binds the input bytes to the supplied ID, not to an author.

## Arithmetic and error budget

- Constants are bounded with MPFR at 704 bits using downward and upward rounding, then rounded out to a grid of 640 fractional bits. Polynomial coefficients use integer endpoints, rational scaling and outward division. The comparison parses the saved decimal strings as exact rationals.
- For t = s − 1, expand z(t) = t ζ(1+t) through degree 100. Sum n from 1 to 127 explicitly and use [Euler–Maclaurin](https://dlmf.nist.gov/25.2) from N = 128 with M = 48 corrections. Bernoulli numbers and rising factorials are computed exactly.
- On |t| = 1, Re(s) ≥ 0 and the absolute rising factorial of length 2M is at most (2M+1)!. The [periodic Bernoulli Fourier bound](https://dlmf.nist.gov/24.8) after division by (2M)! is at most 4/6^(2M). Integrating x^(-2M) from N to infinity bounds the remainder by 4(2M+1)! / [6^(2M)(2M−1) N^(2M−1)]. Cauchy's estimate on the unit circle gives this same bound for each Taylor coefficient. The removable constant term is exactly one.
- Compute the logarithmic derivative from z′ = z (log z)′. Add the contributions from log(1+t), log Γ((1+t)/2) and −t log(π)/2. The gamma contribution uses the [log-gamma expansion](https://dlmf.nist.gov/5.7) and duplication formula. If d[k] is k times the resulting coefficient at degree k, the nth Li coefficient is the sum of binomial(n,k) d[k] over k=1..n. Higher powers cannot affect that sum.

## Interpretation

CONTAINED means every recomputed enclosure lies inside its corresponding saved interval. CONFLICT identifies disjoint intervals. Partial overlap yields INCONCLUSIVE. The positive count concerns the independent lower bounds. A needlessly wide input may still pass. This checks numerical containment, not optimal width, the Lean file, or the derivation itself. The two methods still share the mathematical definition and coefficient identities. This is finite numerical evidence only.

## بالعربي

أداة verify_li_mpfr تحسب أول ١٠٠ معامل لي من جديد بمسار مستقل عن Arb وmaryada، وتقارنها بالحدود العشرية المحفوظة من دون تحويلها إلى f64. شغّل verify_li أيضاً لفحص الشهادة والجدول. نتيجة الاحتواء لا تعني أن عرض الفاصل هو الأفضل، ولا تحسم فرضية ريمان. اختبار الإزاحة المتعمّدة بمقدار 10⁻³⁰ يفحص قدرة الأداة على كشف فرق لا يظهر عند التحويل إلى binary64 قرب المعامل الأول.
