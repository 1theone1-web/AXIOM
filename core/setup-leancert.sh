#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tools=$PWD/runtime/lean-native/bin
[[ -x "$tools/lake" ]] || tools=$PWD/runtime/lean-4.37.1-linux_aarch64/bin
[[ -x "$tools/lake" ]] || { echo 'Install the full Lean runtime first.' >&2; exit 1; }
export PATH="$tools:$PATH"
export LEAN_NUM_THREADS="${LEAN_NUM_THREADS:-1}"
rev=66fb266a9535758fc14217abc16933aceec08546
mkdir -p extensions
if [[ ! -d extensions/leancert ]]; then
  git init -q extensions/leancert
  git -C extensions/leancert remote add origin https://github.com/alerad/leancert.git
fi
if [[ -f /etc/alpine-release ]]; then
  mkdir -p extensions/lean-host-bin
  for tool in curl git tar zstd; do
    printf '#!/bin/sh\nunset LD_LIBRARY_PATH\nexec "%s" "$@"\n' "$(PATH=/usr/bin:/bin command -v "$tool")" >"extensions/lean-host-bin/$tool"
    chmod +x "extensions/lean-host-bin/$tool"
  done
  export PATH="$PWD/extensions/lean-host-bin:$PATH"
fi
cd extensions/leancert
if ! git rev-parse --verify HEAD >/dev/null 2>&1; then
  git fetch --depth 1 origin "$rev"
  git checkout --detach "$rev"
fi
[[ $(git rev-parse HEAD) == "$rev" ]] || { echo 'LeanCert revision mismatch';exit 1; }
lake exe cache get
[[ $(git -C .lake/packages/mathlib rev-parse HEAD) == 58f6e1abecd1dd1ec62c854c5c1d0aa266502bcf ]] || exit 1
lake build Showcase
cd ../..
python3 audit/artifacts.py --record
python3 audit/leancert_check.py log2 | python3 -c 'import json,sys; sys.exit(json.load(sys.stdin)["status"]!="PROVED")'
