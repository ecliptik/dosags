#!/usr/bin/env bash
# gate-pack24.sh [OUT] -- does a 32-bit game show the same picture in the card's 24-bit mode (ags 0392, SDL 0210)?
# A: SDL_DOS_PACK24=0 (32-bit mode). D: the port's default (24-bit mode). Emulated screen, fixed cycles, shot by shot.
# The conf offers both modes; the usual confs have no 24-bit mode, and there A and D are the same run. So a row
# counts only if D's log says "pack24 engaged" and A's doesn't (else VOID). Uses $AGS_EXE like run-dosbox.sh.
# Rows: shards and 5days at 2x (whole screen each frame), 5days at 1x with clicks (only what changed).
set -u
H="$(cd "$(dirname "$0")" && pwd)"; O="${1:-$(mktemp -d)}"; mkdir -p "$O"; O="$(cd "$O" && pwd)"; cd "$H" || exit 2
bad=0
log() { cat "$(cat "$1/stage")/STDOUT.TXT" | tr -d '\r'; }
one() { # dir pkg env...
  local d=$1 p=$2 e=() x=() v; shift 2; mkdir -p "$d/cfg"; cp games/shards/ACSETUP-OFF.CFG "$d/cfg/ACSETUP.CFG"
  [[ $p == 5days ]] && x=(--ags-arg --startr --ags-arg 3)
  for v in "$@"; do e+=(--env "$v"); done
  ./run-dosbox.sh "$p" --no-host-input --env DOSAGS_FIXED_TIMESTEP=0 --include-extra "$d/cfg/ACSETUP.CFG" \
    --env DOSAGS_FORCE_COLOR_DEPTH=32 --env DOSAGS_TAS_AUTO_EXIT_TICK=1000 "${e[@]}" \
    --conf "$H/confs/dosbox-x-fixed40k-both24-32.conf" "${x[@]}" --freeze-capture "$d" --timeout 1500 > "$d/run.log" 2>&1
}
row() { # label pkg min env...
  local l=$1 p=$2 min=$3 v=ok; shift 3
  one "$O/$l/A" "$p" SDL_DOS_PACK24=0 "$@"; one "$O/$l/D" "$p" "$@"
  python3 screen-equal.py "$O/$l/D" "$O/$l/A" --min "$min" > "$O/$l/equal.txt" 2>&1 || v=FAIL
  log "$O/$l/D" | grep -q "pack24 engaged" || v="VOID (24-bit mode not used in D)"
  if log "$O/$l/A" | grep -q "pack24 engaged"; then v="VOID (24-bit mode used in A)"; fi
  [[ $v == ok ]] || bad=1
  echo "$l: $v | $(tail -1 "$O/$l/equal.txt") | $(log "$O/$l/D" | grep -ao 'pack24 active.*')"
}
row shards-2x shards 5 DOSAGS_FREEZE_TICKS=10,40,80,200,500,900
row 5days-2x 5days 5 DOSAGS_FREEZE_TICKS=10,40,80,200,500,900
row 5days-1x-walk 5days 9 DOSAGS_FREEZE_TICKS=20,201,225,301,325,451,475,601,751,900 DOSAGS_MAX_SCALE=1 DOSAGS_TICKCLICKS=200,50,12
exit $bad
