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

## V3 · Choose and execute a probe

    axiom discover '{"mode":"auto","source":"circle","prefix":5,"horizon":12,"budget":3}'

This local experiment uses four deterministic counting routines. At zero-based index i, circle counts regions for i+1 points on a circle joined pairwise with no triple interior intersection. Subsets counts subsets of i elements. Tilings counts ways to cover length i with unit tiles and dominoes. Primes returns prime number i+1.

The predictor sees only the first 5–32 values. It freezes V2 forecasts before querying any additional terms. The planner chooses the index minimizing the worst surviving group count, then the sum of squared partition sizes, then index. The last index is reserved for a separate confirmation after a single group survives a probe. A failed confirmation stops the run. The budget counts additional evaluations only, including confirmation. Set horizon between 2 and 32 and budget between 1 and horizon. Defaults are 12 and 3.

The forecast_run ID retrieves the original paths. The auto report records the measured terms and eliminated alternatives. CANDIDATE covers only the selected points. These fixtures share the same process and use known counting methods. No independent external validation, general proof or background scheduling is implied.

## V4 · Experimental strategy expansion

    axiom discover '{"mode":"adaptive","values":[1,1,2,5,14,42,132]}'

Use 5–128 consecutive integers and horizon 1–16. The bounded search compares polynomial and affine rules, periodic differences, constant recurrences up to order six (integer coefficients up to 1000), ratios (a*i+b)/(i+c) at zero-based index i and two to four interleaved lanes. Singular fits and undefined or noninteger forecasts are skipped. A short-prefix interpolation challenge retains ambiguity. When no exact rule survives, the fallback checks single exceptions to degree 0–3 polynomials without changing observations.

Cost is a description-length proxy based on parameter bits and seeds. It ranks alternatives without eliminating disagreement. All outputs remain INCONCLUSIVE pending fresh observations. No persistent strategy learning or Lean proof is implied. V3.5 examples are disclosed regression data.

## V4.5 · Critic (opt-in)

    axiom discover '{"mode":"critic","values":[1,3,5,6,8,10,12,13,15,17,19,20]}'

Use the top-level prediction and reason. The original V4 output stays available for audit. The example admits floor(i*alpha) for 19/11 <= alpha < 7/4 with one-based i. Term 15 may be 25 or 26. Bounds are marginal, so combinations of endpoints need not be jointly attainable.

The critic compares digit sums and gcd with fixed integers 2..32 starting at 0 or 1. It reruns V4 on up to three shorter prefixes. A miss triggers FRAGILE, except a polynomial fitted with no spare point cannot veto a forecast. POSSIBLE_OUTLIER includes bounded second-order and geometric single-edit hypotheses. A suggested repair never overwrites observations. Confidence remains null.

Run python3 core/audit/test_critic.py and python3 core/audit/benchmark_critic.py. Each synthetic seed includes 25 quadratics, 25 floor sequences, 25 noise sequences and 25 quadratics with an invisible final +1 after the prefix. Seeds 4501 and 4502 yielded 60 exact triples, 90 abstentions and 50 wrong triples combined. The contrived mix demonstrates the risk of future changes and cannot calibrate deployment probabilities. Previously revealed cases are regression tests only.

## V5 · Prove a discovered formula for a specified recurrence

    axiom discover '{"mode":"prove","initial":0,"delta":[1,2]}'

This asks about s(0)=0 and s(n+1)=s(n)+1+2n. In general the next term is multiplier times the current term plus an integer polynomial in the zero-based index n. Supply one to four coefficients in ascending order and an integer seed (absolute values ≤1000). The multiplier defaults to 1 and has absolute value ≤10.

The critic sees 12 generated terms. An eligible Newton polynomial or first-order homogeneous recurrence is translated into a scaled integer formula. Lean checks the base case and induction step against the supplied recurrence for all natural indices. A positive factorial scaling clears denominators. Inspect source and scaledModel in the certificate before applying the result. This does not certify a physical model, identify a sequence uniquely from samples, or establish that the translation matches a human's intent.

Requires the local runtime/lean wrapper. Only internally generated Lean is accepted. The proof uses the shared nonblocking lock and a 60 second elaboration timeout, plus up to 10 seconds for version detection. PROVED requires successful Lean exit and an audited axiom list. This local result assumes a trusted installed Lean toolchain. It does not include the LeanCert environment manifest. Save the certificate field verbatim as Discovery.lean and check with core/runtime/lean Discovery.lean. History lookup returns a stored report. Submit replay to run again.

    python3 core/audit/test_discovery_proof.py

## V6 · Independent arithmetic challenge

    axiom discover '{"mode":"challenge","values":[1,2,4,8,16],"prediction":[32]}'
    axiom discover '{"mode":"challenge","values":[1,2,4,8,16],"prediction":[32],"observed":[31]}'
    axiom discover '{"mode":"challenge","initial":0,"delta":[1,2],"rule":["poly",0,1,3]}'

The first command constructs a different continuation by exact Newton interpolation. When necessary it adds binomial(n, prefix length), which vanishes throughout the prefix. Such a construction always exists and does not rank hypotheses. Only an actual mismatch against supplied observations refutes a prediction. The caller is responsible for reliable observations and for fixing predictions before revealing them. The CLI accepts 5–128 prefix values, 1–16 forecasts and an optional nonempty observed prefix up to the prediction length. Integers have magnitude at most 10^40.

For V5 definitions, poly uses the binomial basis at index zero. A one-coefficient rec rule means initial times that coefficient raised to n. The last command predicts 5 at index 2 while the recurrence gives 4. The challenger uses a weighted sum and cross-checks mismatches by direct iteration. The budget counts indices from zero (default 64, range 1–256). The prove command now runs this check before invoking Lean. Only the separate Lean stage can return PROVED. No finite success overrides an existing formal proof or certifies an infinite claim.

    python3 core/audit/test_adversary.py

## V6.5 / V7 · Round 3 preregistration

    axiom discover '{"mode":"unified","values":[1,2,4,8,16]}'
    axiom discover '{"mode":"unified","initial":0,"delta":[1,2]}'

Use the top-level decision. Sample-only output stays INCONCLUSIVE, with a prediction only when AWAITING_TEST. A recurrence runs the same critic and cost gate, then an eligible matching formula faces 64 exact checks before Lean. PROVED applies only to the literal generated theorem. Engine history includes the subordinate evidence.

Freeze the following policy before receiving Round 3 prefixes. Cost is a proxy. Charge 4 per rule node plus 2 + 2 times absolute integer bit length for each parameter and required seed. Rational strings cost 1 plus their component integer costs. Seed counts equal recurrence order, one for affine, ratio or delta, and one per affine lane. Compare against the cheapest fitted forecast. Any alternative triple with delta_cost <= 10 blocks prediction. Larger gaps remain in audit_rivals. A constructed Newton alternative is audited even if absent from the search pool. min_delta refers to searched rivals only. Floor interval ambiguity and rolling failures are separate vetoes. A floor-only result has no cost comparison.

Cluster fitted rules by exact agreement over 20 generated terms. Unresolved paths have a null window. These are operational assumption clusters. They imply neither algebraic equivalence nor statistical independence. Count one observed prefix as one evidence source. Confidence stays null.

    python3 core/audit/round3.py cases.json > frozen.json
    sha256sum frozen.json

Provide a JSON object mapping anonymous identifiers to 5–128 consecutive integers, without answers or labels. Each case gets a fresh SQLite directory. Horizon 3. Freeze predictions and SHA-256 before reveal. Report exact triples, wrong triples, abstentions, anomaly outcomes and coverage separately. Count a partial triple as wrong. Compare V4 and V4.5 using nested original and critic results on the same inputs. Flag duplicates and overlap with previous rounds. Historical cases are regression checks only.

## V8 · Round 4 preregistration

    axiom discover '{"mode":"synthesize","values":[1,1,2,6,24,120,720,5040,40320,362880,3628800,39916800]}'

The frozen fallback uses only the first n−2 values for prefixes of length ≥8. It commits to a five-step path before the full V7 baseline is evaluated. Only NO_FIT can activate it. The two remaining input terms must both match exactly. A miss ends the run without reselection. This internal split does not replace three new, externally held-out terms. The full-prefix V7 decision affects routing. No sample-only run can issue PROVED.

Search policy and fixed cost proxy:

- First differences, exact integer ratios without zero denominators, nonnegative perfect squares and exact base-two logs of positive integer powers of two. Add 8 to V7 cost plus the seed cost for differences or ratios. Split into two or three residue lanes for 8 plus the encoded lane count and summed V7 costs. Each lane uses an unambiguous costed V7 forecast of five terms.
- Search up to 18000 expressions in fixed increasing node-count order. Leaves x,y,z,1,2 denote the previous two terms, zero-based index and constants. Operators +, −, × and exact partial integer division. Depth at most two. First two terms are seeds. Cost 8 + 3 per node + both seed costs. Polynomial expressions are deduplicated by exact coefficient maps using the local polynomial engine. Partial division retains its syntax and domain. This does not establish independent evidence across representations.
- Candidate cap 112 cost units and magnitude 10^40. Compare five-term paths against other generated candidates and the V6.5 Newton rival. A gap ≤10 blocks selection. The score is heuristic. No confidence probabilities. SQLite stores reports only, with no test-time strategy tuning.

Run python3 core/audit/test_synthesis.py. To freeze a new independent round use python3 core/audit/round4.py cases.json > frozen.json and sha256sum frozen.json before any reveal. Compare the embedded V7 baseline on the same cases using the Round 3 rubric. Report partial triples as wrong and flag overlaps. Development fixtures and replays of earlier inputs do not count as blind tests.
