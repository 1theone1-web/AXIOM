# Sequence discovery v1

Native CLI only. No network or language model required. In a checkout use python3 core/audit/discover.py in place of axiom discover.

    axiom discover '{"values":[0,1,1,2,3,5,8,13,21,34,55,89],"budget":64}'
    axiom discover '{"run_id":1}'

Use the ID returned locally. The first example predicts 144 under the candidate recurrence with coefficients 1,1. Replace 89 by 90 to observe HOLDOUT_REFUTED at zero-based index 11. A retrieved report is historical evidence. Pass its replay object to run again.

Supply 12–256 consecutive integers of magnitude up to 10^40. The first floor(n/2) terms seed candidates. Up to floor(3n/4) terms are available for criticism. Only the first survivor sees the remaining suffix. This is a software split of supplied data, not an independent blind experiment. A mismatch ends final evaluation. Supply fresh data for independent validation.

Search order uses Newton forward differences (coefficients of binomial(i,k), degree ≤4), repeating blocks of length 2–6, an integer affine update a*x[i-1]+b and small integer recurrences a*x[i-1]+b*x[i-2]. At most 64 candidate checks. CANDIDATE means exact agreement on the finite prefix only. INCONCLUSIVE includes an exhausted search, budget or failed holdout. No uniqueness or proof of a general rule.

Local unencrypted SQLite stores inputs, reports and failed development witnesses under XDG_STATE_HOME/axiom/discovery.sqlite3 (default ~/.local/state/axiom/discovery.sqlite3). Use non-sensitive inputs. Matching development prefixes reuse verified witness positions. Final failures are logged separately and never tune selection. No model weights are trained.

    python3 core/audit/test_discover.py

## V2 · Compare competing forecasts

    axiom discover '{"mode":"compare","values":[1,2,4,8,16]}'
    axiom discover '{"mode":"compare","values":[1,2,4,8,16],"holdout":[31,57]}'

Give 5–256 consecutive integers and an optional horizon (1–32, default 12). All prefix terms are development data. An extra degree-four interpolant challenges simple patterns on short prefixes. Each fitting model generates its entire forecast without feeding back observed test terms. Models predicting identical paths over this horizon share a group. Each run records a forecast digest independent of holdout. Compare the digest with the saved first run before interpreting fresh observations. It is not proof of when the data became known.

The example splits at zero-based index 5. Doubling predicts 32 and polynomial continuation predicts 31. With no fresh terms the result is INCONCLUSIVE. Supplying 31 and 57 leaves one prediction group and gives CANDIDATE. Supplying 33 rejects all groups. Group indices are zero-based. The first disagreement always refers to the original forecasts. No result proves uniqueness outside the tested family or horizon.

The original V1 command and its failure cache remain available. V2 stores reports in the same history and recomputes the full candidate pool on each comparison.
