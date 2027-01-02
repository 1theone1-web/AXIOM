# Exact sign counts for the single-plaquette truncation at t=1

For every finite dimension N ≥ 8 the gap between the two smallest eigenvalues satisfies

    3.426288565733 < E1 − E0 < 3.426288565735.

The matrix in ../yang-mills-ladder/ym_ladder.mjs has diagonal n(n+2), n=0,...,N−1, and both off-diagonals −1. This fixes t=1. No claim about the continuum Yang–Mills problem, infinite matrices or novelty follows.

## Argument

Let Q = 10^12, x = p/Q and D_n be Q^n times the determinant of the leading n by n block of H−xI. Expansion along the last row gives D_0=1, D_1=−p and

    D_(n+1) = (n(n+2)Q−p)D_n − Q²D_(n−1).

Use a dummy D_(-1)=0. The four p values in Gap.lean yield sign change counts 0,1,1,2 respectively. Lean checks nonzero determinants through dimension 8 and the invariant that D_N has the same sign as D_(N−1) with at least Q times its magnitude. The inductive step uses n(n+2)Q−p ≥ 2Q.

The following spectral step is an external mathematical argument. All pivots exist and equal D_j/(Q D_(j−1)). By congruence invariance of inertia the number of negative pivots equals the number of eigenvalues strictly below x. See [LAPACK Working Note 172](https://www.netlib.org/lapack/lawnspdf/lawn172.pdf). No endpoint is an eigenvalue. Therefore

    −0.313279743202 < E0 < −0.313279743201
     3.113008822532 < E1 <  3.113008822533

Subtract opposite endpoints to obtain the stated interval. This improves the crude lower bounds 1 and 2 at this coupling only.

## Audit

Run python3 search.py for the exact integer bisection, then lean Gap.lean with Lean 4.37.1. The formal theorem gapCounts covers the recurrence and its sign counts. The identification with matrix determinants, the spectral theorem and the subtraction above remain outside Lean. The search and proof template were written for this experiment, not autonomously learned by AXIOM.

## Second arithmetic check

Run `python3 independent.py`. This implementation neither imports search.py nor uses the forward determinant recurrence. For any shift x among the four endpoints, eliminate from the highest index down. For n ≥ 8 each backward pivot is greater than 75 by induction since n(n+2) ≥ 80, x < 4 and the correction from the next pivot is between 0 and 1. Thus the inverse pivot entering row 7 is in [0,1/75], including 0 when N=8. Propagate these intervals using exact rational arithmetic. Each interval excludes zero and the four negative counts are 0,1,1,2.

This checks the computation by another algorithm on the same host. Both arguments use the same spectral inertia theorem externally. Run `python3 verify.py /absolute/path/to/lean` from this directory in the checkout for the forward Lean certificate.
