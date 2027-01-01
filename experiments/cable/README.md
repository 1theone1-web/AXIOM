# How AXIOM detected a split in the volume conjecture experiment

**CANDIDATE · 22 finite samples.** The mathematical counterexample comes from [Haibin Hang, Theorem 1, arXiv:2611.09063](https://arxiv.org/abs/2611.09063). AXIOM reproduced the predicted separation numerically. It did not discover or formally prove the theorem.

The all-knot claim predicts that R(N) = (2π/N) log |J_N(K, exp(2πi/N))| tends to the total hyperbolic volume. The reduced invariant equals 1 on the unknot. Take the winding-two cable C(1,2) of the connected sum of 20 figure-eight knots. Write V ≈ 2.02988321 for one exterior's volume. The target is 20V ≈ 40.59766426.

## Why the full limit fails

In Hang's signed Morton sum, companion colors are n = 1 + 4k, where k runs from −(N−1)/2 to (N−1)/2 in unit steps. For even N these colors are odd and cannot be multiples of N. For odd N a color ±N occurs. The theorem gives an odd limit of 20V and an even limsup at most V. Since V is positive, both subsequences cannot converge to 20V. The derivative bounds needed for this conclusion come from the paper. Finite sampling cannot supply them.

## What ran

The direct braid exceeded the eight-strand budget. The specialized routine uses equations (3) and (7) of the paper. It propagates each figure-eight product and its θ derivative together, raises the reduced invariant to power 20, and differentiates the signed sum at the removable zero of sin(Nθ/2). It drops a common phase of modulus one. It compares 70 and 115 decimal digit runs before grouping by parity.

| N from 20 through 41 | Count | Minimum R | Maximum R |
|---|---:|---:|---:|
| Even | 11 | 6.149 | 10.296 |
| Odd | 11 | 56.872 | 66.452 |

The minimum odd value exceeds the maximum even value by about 46.576, above the chosen threshold 1. Neither range estimates a limit. Precision agreement gives no rigorous enclosure. The decomposition is supplied. No Lean certificate is claimed.

## Replay from the repository root

Use Python 3.11+ with mpmath 1.3.0. These checks need no Rust build.

    python3 core/audit/test_knot.py
    python3 core/audit/test_cabling.py
    python3 experiments/cable/reproduce.py

Expected final line

    MATCH | 22 samples | CANDIDATE | finite evidence only

[Raw data](scan.json) · [CLI commands](../../docs/knot.md) · [Source](../../core/audit/cabling.py)

## خلاصة بالعراقي

أكسيوم حسب نفس العقدة عند ٢٢ قيمة متتالية. كل نتائج الأعداد الفردية أعلى من كل نتائج الزوجية بهالعينة. البرهان العام على اختلاف المسارين بهاي العائلة موجود ببحث هانغ. دور أكسيوم هنا إعادة الحساب وكشف الفرق عددياً.
