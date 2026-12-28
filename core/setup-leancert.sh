#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tools=$PWD/runtime/lean-native/bin
[[ -x "$tools/lake" ]] || tools=$PWD/runtime/lean-4.37.1-linux_aarch64/bin
[[ -x "$tools/lake" ]] || { echo 'Install the full Lean runtime first.' >&2; exit 1; }
export PATH="$tools:$PATH"
export LEAN_NUM_THREADS="${LEAN_NUM_THREADS:-3}"
rev=66fb266a9535758fc14217abc16933aceec08546
mkdir -p extensions
if [[ ! -d extensions/leancert ]]; then
  git init -q extensions/leancert
  git -C extensions/leancert remote add origin https://github.com/alerad/leancert.git
fi
cd extensions/leancert
if ! git rev-parse --verify HEAD >/dev/null 2>&1; then
  git fetch --depth 1 origin "$rev"
  git checkout --detach "$rev"
fi
[[ $(git rev-parse HEAD) == "$rev" ]] || { echo 'LeanCert revision mismatch';exit 1; }
lake exe cache get
lake build LeanCert.Tactic
cd ../..
python3 audit/leancert_check.py log2 | python3 -c 'import json,sys; sys.exit(json.load(sys.stdin)["status"]!="PROVED")'
