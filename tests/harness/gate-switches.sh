#!/usr/bin/env bash
# gate-switches.sh OUT "OFF=0 OFF2=0" ["CONTROL=x"] [ROW...] -- do the nine baseline scenes show the same picture with a speed
# patch on (D, the defaults) as with it off (A)? Emulated screen, fixed cycles, every tick drawn, shot by shot at fixed ticks.
# CONTROL: settings that plant a fault (run K); at least one row of GATE_CTL_ROWS (default: sh16 mmdp aq) must then
# differ, or the gate can't see. Rows that run only when named: sr16 and sr32, Shards in room 6
# (stays covered in black: finds pushes that show what is under a cover), sn16 and sn32, Shards through New Game (needs ags 0399).
# The scenes, clicks, setup files and saved games are those of baseline/mkbatch.py. $AGS_EXE as in run-dosbox.sh;
# GATE_DATA: a directory made by mkbatch.py (setup files, saved games); GATE_CONF: the DOSBox-X conf.
set -u
H="$(cd "$(dirname "$0")" && pwd)"; O=${1:?out dir}; OFF=${2:?settings that turn the patch off}; CTL=${3:-}; shift $(( $# > 3 ? 3 : $# ))
mkdir -p "$O"; O="$(cd "$O" && pwd)"; cd "$H" || exit 2; Q="${GATE_DATA:?directory made by mkbatch.py}"
CONF="${GATE_CONF:-$H/confs/dosbox-x-fixed40k-both24-32.conf}"; bad=0; seen=0
one() { # outdir row settings...
  local d=$1 r=$2 p c t x="" s="" a=() e=() v; shift 2; mkdir -p "$d/cfg"
  case $r in
    sh16) p=shards; c=COFF; t=10,40,80,200,350,500; s="DOSAGS_FORCE_COLOR_DEPTH=16";;
    sh32) p=shards; c=COFF; t=10,40,80,200,350,500;;
    sr16) p=shards; c=COFF; t=20,60,100,150,250,400; s="DOSAGS_FORCE_COLOR_DEPTH=16 DOSAGS_MSGSKIP=1"; x="--startr 6";;
    sr32) p=shards; c=COFF; t=20,60,100,150,250,400; s="DOSAGS_MSGSKIP=1"; x="--startr 6";;
    sn16) p=shards; c=COFF; t=600,1000,1400,1500,1700,1900; s="DOSAGS_FORCE_COLOR_DEPTH=16 DOSAGS_MSGSKIP=1 DOSAGS_TICKCLICKS=150,30,2,160,119";;
    sn32) p=shards; c=COFF; t=600,1000,1400,1500,1700,1900; s="DOSAGS_MSGSKIP=1 DOSAGS_TICKCLICKS=150,30,2,160,119";;
    5d16) p=5days; c=C512; t=20,201,285,365,451,601; s="DOSAGS_TICKCLICKS=200,80,59"; x="--startr 3";;
    5d32) p=5days; c=CFULL; t=20,201,285,365,451,601; x="--startr 3"
          s="DOSAGS_TICKCLICKS=200,80,59 DOSAGS_FORCE_COLOR_DEPTH=32 DOSAGS_MAX_SCALE=1";;
    mmdp) p=mmd; c=C512; t=5440,5560,5640,5800,5950; s="DOSAGS_TICKCLICKS=5556,80,60"; x="--loadsavedgame 7"; v=AGSSAVE.007;;
    mmdc) p=mmd; c=C512; t=20,150,300,450,600;;
    tn8)  p=trilbysnotes; c=C512; t=20,201,285,365,451,601; s="DOSAGS_TICKCLICKS=200,80,59 DOSAGS_MSGSKIP=1"; x="--startr 35";;
    7d16) p=7days; c=C512; t=7160,7265,7345,7450,7600; s="DOSAGS_TICKCLICKS=7263,80,60"; x="--loadsavedgame 71"; v=AGSSAVE.071;;
    aq)   p=agsquest; c=CAQ; t=60,200,400,700,1000,1300;;
    *) echo "unknown row $r"; exit 2;; esac
  cp "$Q/$c.CFG" "$d/cfg/ACSETUP.CFG"; a=(--include-extra "$d/cfg/ACSETUP.CFG")
  [[ -n ${v:-} ]] && a+=(--include-extra "$Q/$v")
  for v in $x; do a+=(--ags-arg "$v"); done
  for v in $s "$@"; do e+=(--env "$v"); done
  ./run-dosbox.sh "$p" --no-host-input --env DOSAGS_FIXED_TIMESTEP=0 --env DOSAGS_FREEZE_TICKS=$t \
    --env DOSAGS_TAS_AUTO_EXIT_TICK=$(( ${t##*,} + 20 )) "${e[@]}" "${a[@]}" --conf "$CONF" --freeze-capture "$d" \
    --timeout 900 > "$d/run.log" 2>&1
}
fin() { cat "$(cat "$1/stage" 2>/dev/null)"/{STDOUT.TXT,RUNMANI.LOG} 2>/dev/null | tr -d '\r' | grep -aoE "exit_code=[0-9]+|objstill_final.*|visbox_final.*|scale2 .*" | sort -u | paste -sd' ' | cut -c1-240; }
[[ $# -gt 0 ]] || set -- sh16 sh32 5d16 5d32 mmdp mmdc tn8 7d16 aq
for r; do
  # shellcheck disable=SC2086
  one "$O/$r/A" "$r" $OFF; one "$O/$r/D" "$r"
  v=ok; python3 screen-equal.py "$O/$r/D" "$O/$r/A" --min 5 > "$O/$r/equal.txt" 2>&1 || { v=FAIL; bad=1; }
  echo "$(date +%T) $r: $v | $(tail -1 "$O/$r/equal.txt") | $(fin "$O/$r/D")"
  case " ${GATE_CTL_ROWS:-sh16 mmdp aq} " in *" $r "*) if [[ -n $CTL ]]; then
    # shellcheck disable=SC2086
    one "$O/$r/K" "$r" $CTL; python3 screen-equal.py "$O/$r/K" "$O/$r/A" --min 5 > "$O/$r/control.txt" 2>&1 || { grep -q DIFFERS "$O/$r/control.txt" && seen=1; }
    echo "$(date +%T) $r control: $(tail -1 "$O/$r/control.txt")"; fi;; esac
done
if [[ -n $CTL && $seen = 0 ]]; then echo "the planted fault was never seen: the gate proves nothing"; bad=1; fi
echo "gate-switches: $([[ $bad = 0 ]] && echo PASS || echo FAIL)"; exit $bad
