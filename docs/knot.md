# Experimental native CLI only
Run from a fresh native installation. These commands do not change the 28 MCP schemas.

    axiom colored_jones '{"strands":3,"braid":[1,-2,1,-2],"N":3}'
    axiom knot_volume '{"pieces":["4_1","4_1","cable_space"]}'
    axiom tail_bound '{"C":5,"p":2,"epsilon":"1/100"}'
    axiom symbolic_check '{"identities":["(x-1)*y=x*y-y"]}'
    axiom counterexample_scan '{"values":[40,2,41,1,40,2],"tolerance":"1"}'

The first command uses signed Artin generators (one-based), a single-component closure, blackboard cabling, Chebyshev recursion, writhe correction and exact Laurent division by the colored unknot. Keys are exponents of q=A^-4. Limits include 8 expanded strands and 128 expanded crossings.

Supply the decomposition yourself. Each 4_1 contributes twice Clausen(pi/3) with rational rounding and telescoping tail bounds. 3_1, unknot and cable_space contribute zero. No JSJ recognition. The tail threshold assumes the supplied C/N^p envelope. Symbolic checks use the existing integer polynomial engine (x,y,z,t). The last example is synthetic, with consecutive indices starting at 1. A finite separation cannot establish distinct limits. Use integer or rational-string inputs for exact comparisons. No Lean certification.

Run python3 core/audit/test_knot.py. For the cable theorem see https://arxiv.org/abs/2611.09063

### Cable experiments
Optional Python dependency mpmath. Run python3 core/audit/test_cabling.py for derivative and perturbed-quotient checks.

    axiom jones_derivative '{"N":7,"color":2}'
    axiom morton_cable '{"N":41,"d":20,"w":2}'
    axiom cable_scan '{"first":20,"last":41,"d":20,"w":2,"tolerance":"1"}'

The derivative is with respect to theta at q=exp(i theta), theta=2π/N, for one figure-eight. The other commands use equations 3 and 7 of Hang for C(1,w) of d copies, w=2 or 3, d=1..64, N=2..128. Scans accept 3w to 40 consecutive samples. They test moduli 2 through w. Compare at 70 and 115 digits with tolerance 1e-18 times max(1, absolute value). Agreement is heuristic. CANDIDATE concerns finite separation only.
