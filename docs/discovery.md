# Sequence discovery v1

Native CLI only. No network or language model required. In a checkout use python3 core/audit/discover.py in place of axiom discover.

    axiom discover '{"values":[0,1,1,2,3,5,8,13,21,34,55,89],"budget":64}'
    axiom discover '{"run_id":1}'

Use the ID returned locally. The first example predicts 144 under the candidate recurrence with coefficients 1,1. Replace 89 by 90 to observe HOLDOUT_REFUTED at zero-based index 11. A retrieved report is historical evidence. Pass its replay object to run again.

Supply 12–256 consecutive integers of magnitude up to 10^40. The first floor(n/2) terms seed candidates. Up to floor(3n/4) terms are available for criticism. Only the first survivor sees the remaining suffix. This is a software split of supplied data, not an independent blind experiment. A mismatch ends final evaluation. Supply fresh data for independent validation.

Search order uses Newton forward differences (coefficients of binomial(i,k), degree ≤4), repeating blocks of length 2–6, an integer affine update a*x[i-1]+b and small integer recurrences a*x[i-1]+b*x[i-2]. At most 64 candidate checks. CANDIDATE means exact agreement on the finite prefix only. INCONCLUSIVE includes an exhausted search, budget or failed holdout. No uniqueness or proof of a general rule.

Local unencrypted SQLite stores inputs, reports and failed development witnesses under XDG_STATE_HOME/axiom/discovery.sqlite3 (default ~/.local/state/axiom/discovery.sqlite3). Use non-sensitive inputs. Matching development prefixes reuse verified witness positions. Final failures are logged separately and never tune selection. No model weights are trained.

    python3 core/audit/test_discover.py
