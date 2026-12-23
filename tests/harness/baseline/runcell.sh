#!/usr/bin/env bash
# runcell.sh NAME TAG SECS -- run C:\AGSBASE\NAME.BAT on the Gateway as one camera-witnessed vcctrl-cell --batch.
# Uses build/ws/baseline/vcctrl-NAME.yaml (a copy of vcctrl.yaml with our own profile). Start it detached.
set -u
G="$(cd "$(dirname "$0")/../../.." && pwd)/build/ws/baseline"
cd ~/git/vcctrl || exit 2
date "+start %F %T"
VCCTRL_CONFIG="$G/vcctrl-$1.yaml" python3 harness/vcctrl-cell "$2" --card mach64 --witness camera --batch "$3"
rc=$?
date "+end %F %T rc=$rc"
exit $rc
