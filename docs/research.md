# Local research pilot

The native helper accepts the following JSON tasks. From a checkout substitute python3 core/audit/autolab.py for axiom research. Use Python 3.11+. The Li task also needs GCC and MPFR/GMP development libraries.

    axiom research '{"task":"bench","seed":8164,"count":600,"seconds":300}'
    axiom research '{"task":"learn","seed":12091,"count":120}'
    axiom research '{"task":"li"}'
    python3 core/audit/test_autolab.py

Budgets range from 1 to 600 seconds (default 120) and 6 to 3000 cases per split. On timeout the supervisor kills the worker process group and returns INCONCLUSIVE. Successful reports are stored locally under XDG_STATE_HOME/axiom/research.sqlite3 (default ~/.local/state/axiom). Pass {"id":"<report_digest>"} to retrieve the stored payload. Pass its replay arguments for a fresh run. For library reports, adding a values array of 12–128 integers also tests matching templates on that prefix. Proposals remain unverified. No code from the database is executed. The library is opt-in and cannot change the frozen Round 4 rules.

## What the pilot measured

- The benchmark evaluates V7 and V8 on identical synthetic prefixes with three unseen terms. In 600 cases V7 had 200 exact, 79 wrong and 321 abstentions. V8 had 400 exact, 79 wrong and 121 abstentions. The extra 200 are shifted products and sixth powers, both targeted by the generator design. All 79 misses came from the final term of intentionally changed linear sequences. This mix cannot estimate generalization.
- The library learns which bounded expression trees to reuse. x and y are the prior two values, z is the zero-based index. Mining requires exact triples for at least two different seed pairs. Validation requires two or more successes and zero misses per template. Freeze selected templates before generating the last split. All three splits use the same synthetic distribution with disjoint prefixes. Seven templates qualified in the example. Scores may overlap and should not be added. No automatic promotion or claim of mathematical novelty.
- The Li task scans forward differences of orders 1–6 of lambda(n)/n^p for p=0..3. Choose direction on 1–40, validate on 41–70 and test on 71–100. Finally check every window including partition boundaries. Li coefficients are recomputed via the existing 640-bit fixed-point enclosure code. An optional arb_run argument names the SHA-256 of a local audit/runs/<digest>/report.json. The second check requires containment of all 100 recomputed intervals and expands differences as exact binomial sums on that saved table. It shares the mathematical definitions. It is not independent formal verification.

The pilot passed 10 of 12 shortlisted sign tests on all windows. The second difference of lambda(n)/n first violated the negative sign at n=85. The third difference of lambda(n)/n² first violated the positive sign at n=70, a boundary window. These are finite observations conditional on the enclosures, with no conclusion about the Riemann hypothesis.
