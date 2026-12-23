#!/usr/bin/env bash
# test-ratchet-facts.sh -- sb_clk_permille from the clk= field: a plain run, one that crosses midnight, no clock, a dead SB
set -u
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); trap 'rm -r "$T"' EXIT; bad=0
t() { # name clk want
    mkdir -p "$T/$1"
    echo "audio_vital_status=pcm=sb,underruns=0,pcm_irqs=1,mixed=1,inflight=0;midi=opl3,events=1,midi_tick=isr,late_writes=0,late_max_ms=0,clk=$2s," > "$T/$1/RUNMANI.LOG"
    got=$(python3 "$H/ratchet-facts.py" "$T/$1" | sed -n 's/^RATCHET sb_clk_permille=//p')
    if [ "$got" = "$3" ]; then echo "ok   $1 ($got)"; else echo "FAIL $1: got '$got', want $3"; bad=1; fi
}
t plain 162606/163 997
t midnight 213361/-86187 1001
t no-clock 213361/-1 NA
t dead-sb 45000/-86189 213
exit $bad
