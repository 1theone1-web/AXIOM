#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
src=$PWD
source ./platform.sh
mode=auto
dry=0
for opt in "$@"; do
 case "$opt" in
  --dry-run) dry=1 ;;
  --core|--full|--docker)
   [[ $mode == auto ]] || { echo 'Choose one installation mode.' >&2; exit 2; }
   mode=${opt#--} ;;
  --help|-h) echo 'bash install.sh [--core | --full | --docker] [--dry-run]'; exit ;;
  *) echo "Unknown option $opt" >&2; exit 2 ;;
 esac
done
distro=unknown
if [[ -r /etc/os-release ]]; then distro=$(source /etc/os-release; echo "${ID:-unknown}"); fi
select_platform "$(uname -s)" "$(uname -m)" "$distro" "$mode"
printf 'OS=%s CPU=%s backend=%s\n' "$distro" "$arch" "$backend"
if [[ $backend == *-core ]]; then
 echo 'Core only. No optional Lean, Li audit, SymEngine, MuJoCo, Cantera or RDKit setup. For full Alpine x86 use --docker.'
fi
if ((dry)); then exit 0; fi
if [[ $backend == docker ]]; then
 docker build --platform "linux/$arch" -t axiom:local .
 echo 'Start MCP with docker run --rm -i axiom:local'
 exit
fi
dest=$HOME/.local/share/axiom
skill=$HOME/.agents/skills/axiom
if [[ ${AXIOM_IMAGE_BUILD:-0} != 1 ]]; then
 if [[ "$src" != "$dest" ]]; then
  if [[ -e "$dest" ]];then echo "Existing installation. Run bash $dest/install.sh $*";exit 1;fi
  mkdir -p "$HOME/.local/share"
  cp -R "$src" "$dest"
  exec bash "$dest/install.sh" "$@"
 fi
 if [[ -e "$skill" && ! -f "$skill/.axiom-managed-v1" ]];then echo 'Existing AXIOM skill preserved. Review it before installing.';exit 1;fi
fi
admin=()
if ((EUID!=0)); then admin=(sudo); fi
if [[ $backend == alpine* ]]; then
 packages=(git py3-pip cargo gcc g++ musl-dev bullet-dev ginac-dev cln-dev z3 nodejs curl zstd unzip xz binutils boost-dev util-linux-misc python3 py3-numpy)
 if [[ $backend == alpine ]];then packages+=(flint-dev mpfr-dev gmp-dev);fi
 if ! apk info -e "${packages[@]}" >/dev/null;then "${admin[@]}" apk add "${packages[@]}";fi
else
 "${admin[@]}" apt-get update
 packages=(git python3-pip build-essential libbullet-dev libginac-dev libcln-dev z3 nodejs curl ca-certificates util-linux python3 python3-numpy)
 if [[ $backend == debian ]];then
  packages+=(zstd python3-venv libflint-dev libmpfr-dev libgmp-dev libgl1)
  if apt-cache show libglib2.0-0t64 >/dev/null 2>&1; then packages+=(libglib2.0-0t64); else packages+=(libglib2.0-0); fi
  if apt-cache show libflint-arb-dev >/dev/null 2>&1; then packages+=(libflint-arb-dev);fi
 fi
 "${admin[@]}" apt-get install -y --no-install-recommends "${packages[@]}"
fi
if ! command -v cargo >/dev/null || ! rustc --version | awk -F'[ .]' '{exit !($2>1 || ($2==1 && $3>=89))}';then
 echo 'Install current stable Rust (>=1.89) from https://rustup.rs and rerun, or use --docker.' >&2
 exit 1
fi
cd core
export AXIOM_BUILD_PROFILE=debug
python3 -m pip install --upgrade --target extensions/python --require-hashes --only-binary=:all: -r ucon-requirements.txt
if [[ $backend != *-core ]];then export AXIOM_REQUIRE_ARB=1;fi
cargo build --locked -j 3
cargo test --locked -j 3
if [[ $backend != *-core ]]; then
 if [[ $backend == alpine ]];then (cd runtime && bash setup)
 else (cd runtime && bash setup-native "$arch");fi
 if [[ ${AXIOM_SCIENCE_ONLY:-0} != 1 ]]; then
 node smoke.mjs
 node proof-test.mjs
 fi
 node interval-test.mjs
 python3 audit/test_li_mpfr.py
fi
node lab-test.mjs
node units-test.mjs
node research-test.mjs
if [[ ${AXIOM_IMAGE_BUILD:-0} != 1 ]]; then node ../examples/run.mjs "$PWD/target/debug/axiom-core"; fi
python3 audit/test_trust.py
if [[ ${AXIOM_LEANCERT:-0} == 1 ]]; then bash setup-leancert.sh; fi
python3 test_doctor.py
python3 audit/test_poly.py
python3 audit/test_gevp.py
if [[ ${AXIOM_IMAGE_BUILD:-0} == 1 ]];then exit;fi
mkdir -p "$HOME/.agents/skills" "$HOME/.claude/skills"
if [[ ! -e "$skill" ]]; then cp -R "$dest/skill" "$skill"; touch "$skill/.axiom-managed-v1";fi
chmod +x "$skill/scripts/axiom"
mkdir -p "$HOME/.local/bin"
if [[ ! -e "$HOME/.local/bin/axiom" && ! -L "$HOME/.local/bin/axiom" ]];then ln -s "$dest/skill/scripts/axiom" "$HOME/.local/bin/axiom";fi
if [[ ! -e "$HOME/.claude/skills/axiom" && ! -L "$HOME/.claude/skills/axiom" ]];then ln -s "$skill" "$HOME/.claude/skills/axiom";fi
"$skill/scripts/axiom" list
echo "Ready. MCP http://127.0.0.1:38472/mcp"
