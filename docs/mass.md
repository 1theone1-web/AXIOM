# Local OEIS pilot

Data attribution: The OEIS Foundation Inc., The On-Line Encyclopedia of Integer Sequences, https://oeis.org/stripped.gz, [download information](https://oeis.org/wiki/Download), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Local transformations include filtering, grouping prefix shapes and splitting into prefix and continuation. Keep data and derived tables separate from the Apache-licensed code. No source data is included in this repository.

From the root, use a private directory outside the checkout. Both commands use Python standard library and local AXIOM modules.

    python3 core/audit/mass.py /path/to/fresh-run /path/to/stripped.gz
    python3 core/audit/mass_agent.py score /path/to/fresh-run

Repeat the first command with the same files after interruption. Each 200 completed rows commit together. Changed source or engine requires a new directory. The second command updates the local agent index under XDG_STATE_HOME/axiom/oeis (default ~/.local/state/axiom/oeis). Use a different state directory to preserve parallel experiments.

    axiom mass
    axiom mass '{"values":[1,4,9,16,25,36,49,64,81,100,121,144]}'

The CLI also accepts an OEIS ID as the sole field id to retrieve a recorded forecast and verdict. Treat suggestions as unverified and null as abstention. The CLI is not registered as an MCP tool.

## Protocol

Require 15 integer terms of magnitude at most 10^40 and a nonconstant first 12. Group by the first 11 differences divided by their signed gcd. Retain the first entry per shape and order by SHA-256 of the normalized tuple. Pick 10,000 distinct shapes. Related OEIS entries can remain, so the split is not an independent external evaluation.

Worker processes receive 12 values only. Score all three following terms exactly. Compare V7 with additional methods on NO_FIT (skip 1–3 terms, periodic tails, periodic differences). Abstain on disagreement. Freeze forecasts before scoring, learn eligibility on 6,000 entries with at least five exact and at least 80% precision, require at least two exact and zero wrong on 2,000 validation entries, then evaluate on the last 2,000. No neural weights or production defaults change. A successful forecast does not prove a law.

The first held-out block scored 120 exact, 4 wrong, 1,876 abstentions for V7. Expansion gave 133 exact, 23 wrong and 1,844 abstentions. Filtering gave 27 exact, 1 wrong and 1,972 abstentions. Keep V7 primary. The comparison field reports aggregate counts, never a probability for the requested example.
