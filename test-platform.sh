#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ./platform.sh
check(){
 local expected=$1
 shift
 select_platform "$@"
 [[ "$arch/$backend" == "$expected" ]] || { echo "Failed $*";exit 1; }
}
reject(){ if select_platform "$@" 2>/dev/null; then exit 1;fi; }
check arm64/alpine Linux aarch64 alpine auto
check amd64/alpine-core Linux x86_64 alpine auto
check arm64/alpine-core Linux arm64 alpine core
check amd64/debian Linux amd64 debian full
check arm64/debian Linux aarch64 ubuntu auto
check amd64/debian Linux x86_64 ubuntu auto
check amd64/debian-core Linux x86_64 debian core
check arm64/docker Darwin arm64 unknown docker
check amd64/docker Linux x86_64 alpine docker
reject Linux x86_64 alpine full
reject Linux armv7l debian auto
reject Linux x86_64 unknown auto
reject Darwin arm64 unknown auto
if bash install.sh --full --core --dry-run 2>/dev/null;then exit 1;fi
if bash install.sh --unknown --dry-run 2>/dev/null;then exit 1;fi
echo '15 platform checks passed'
