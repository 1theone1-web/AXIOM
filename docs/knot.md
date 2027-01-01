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
