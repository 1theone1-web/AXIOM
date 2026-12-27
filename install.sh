#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
src=$PWD
dest=$HOME/.buddy/work/AXIOM-Buddy
skill=$HOME/.agents/skills/axiom
[[ $(uname -m) == aarch64 && -f /etc/alpine-release ]] || { echo 'Requires Buddy Linux Alpine ARM64'; exit 1; }
if [[ "$src" != "$dest" ]]; then
 if [[ -e "$dest" ]];then echo "Existing installation. Resume with bash $dest/install.sh";exit 1;fi
 mkdir -p "$HOME/.buddy/work"
 cp -R "$src" "$dest"
 exec bash "$dest/install.sh"
fi
if [[ -e "$skill" && ! -f "$skill/.axiom-buddy-v1" ]];then echo 'Existing AXIOM skill preserved. Review it before installing.';exit 1;fi
if ! apk info -e cargo gcc g++ musl-dev bullet-dev ginac-dev cln-dev z3 nodejs curl zstd unzip xz binutils boost-dev util-linux-misc python3 py3-numpy flint-dev >/dev/null;then
 apk add cargo gcc g++ musl-dev bullet-dev ginac-dev cln-dev z3 nodejs curl zstd unzip xz binutils boost-dev util-linux-misc python3 py3-numpy flint-dev
fi
cd core
cargo build --locked -j 3
cargo test --locked -j 3
(cd runtime && bash setup)
node smoke.mjs
node proof-test.mjs
node lab-test.mjs
python3 audit/test_poly.py
python3 audit/test_gevp.py
mkdir -p "$HOME/.agents/skills" "$HOME/.claude/skills"
if [[ ! -e "$skill" ]]; then cp -R "$dest/skill" "$skill"; touch "$skill/.axiom-buddy-v1";fi
chmod +x "$skill/scripts/axiom"
if [[ ! -e "$HOME/.claude/skills/axiom" && ! -L "$HOME/.claude/skills/axiom" ]];then ln -s "$skill" "$HOME/.claude/skills/axiom";fi
"$skill/scripts/axiom" list
echo "Ready. MCP http://127.0.0.1:38472/mcp"
