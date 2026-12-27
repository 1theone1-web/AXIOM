# Source with bash. Only the caller detects the host, so the decision table is testable.
select_platform() {
 local kernel=$1 cpu=$2 distro=$3 mode=$4
 case "$cpu" in
  aarch64|arm64) arch=arm64 ;;
  x86_64|amd64) arch=amd64 ;;
  *) echo "Unsupported CPU: $cpu (need 64-bit ARM or x86)" >&2; return 2 ;;
 esac
 if [[ $mode == docker ]]; then backend=docker; return; fi
 if [[ $kernel != Linux ]]; then echo 'Use Linux, WSL2, or --docker.' >&2; return 2; fi
 case "$distro" in
  alpine) backend=alpine ;;
  debian|ubuntu) backend=debian ;;
  *) echo "Unsupported distribution: $distro. Try --docker." >&2; return 2 ;;
 esac
 if [[ $mode == core ]]; then backend=$backend-core
 elif [[ $backend == alpine && $arch == amd64 ]]; then
  if [[ $mode == full ]]; then echo 'Alpine amd64 full mode needs --docker.' >&2; return 2; fi
  backend=alpine-core
 fi
}
