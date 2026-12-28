ARM64 local observations only. Recheck from core after installing LeanCert and running python3 audit/artifacts.py. Do not run imported Lean source.

    python3 audit/leancert_check.py --replay "$(cat ../experiments/lean-v2/log2.json)"

Repeat for interval, root2, integral and tail. On x86_64 expect CROSS_PLATFORM_REVERIFIED under V3 (MISMATCH under the original V2 reader) with comparisons.semantic=true if the source and kernel audit agree but platform differs. Check local_trust and local_fingerprints. The semantic hash covers exact text and is not a test of mathematical equivalence.

On this phone 5/5 fixed goals passed, with fresh processes and uncontrolled OS cache. Memory totals are KiB. Swap was visible but its backing type was inaccessible. Proof concurrency was limited to one per installation. This is not a limit on RSS. Full artifact verification ran concurrently with part of the sample. No independent x86_64 result is claimed.
