#!/usr/bin/env bash
# gate-normal-size.sh [OUT] -- does Shards show the same picture at normal size as at its default double size?
# Two ways to set it: cfg = ACSETUP.CFG (fullscreen=512x384, game_scale_fs=round), max = DOSAGS_MAX_SCALE=1 at 640x480.
# 16- and 32-bit, emulated screen, fixed cycles, shot by shot (normal-size-equal.py). A row counts only if the logs name
# the expected modes. DOSBox-X has no 512x384 mode above 16-bit colour, so 32-cfg is checked on 5-6-5 rounded colours,
# and only while the log says the screen is RGB565. Uses $AGS_EXE.
set -u
H="$(cd "$(dirname "$0")" && pwd)"; O="${1:-$(mktemp -d)}"; mkdir -p "$O"; O="$(cd "$O" && pwd)"; cd "$H" || exit 2
bad=0
one() { # dir cfg depth env...
  local e=() v; for v in "${@:4}"; do e+=(--env "$v"); done
  mkdir -p "$1/cfg"; cp "$2" "$1/cfg/ACSETUP.CFG"
  ./run-dosbox.sh shards --no-host-input --env DOSAGS_FIXED_TIMESTEP=0 --include-extra "$1/cfg/ACSETUP.CFG" \
    --env DOSAGS_FORCE_COLOR_DEPTH="$3" --env DOSAGS_TAS_AUTO_EXIT_TICK=1000 --env DOSAGS_FREEZE_TICKS=10,40,80,200,500,900 \
    "${e[@]}" --conf "$H/confs/dosbox-x-fixed40k-both24-32.conf" --freeze-capture "$1" --timeout 1500 > "$1/run.log" 2>&1
}
mode() { tr -d '\r' < "$(cat "$1/stage")/STDOUT.TXT" | grep -ao 'Graphics mode set: [0-9]* x [0-9]* ([0-9]*-bit)' | tail -1; }
fmt() { tr -d '\r' < "$(cat "$1/stage")/STDOUT.TXT" | grep -ao 'surface pixel format: [A-Z_0-9a-z]*' | tail -1; }
row() { # depth way
  local d=$1 w=$2 o="$O/$1" v=ok s b f x=() m
  if [[ $w == cfg ]]; then m="512 x 384"; one "$o/cfg" baseline/C512OFF.CFG $d
  else m="640 x 480"; x=(--at 640x480); one "$o/max" games/shards/ACSETUP-OFF.CFG $d DOSAGS_MAX_SCALE=1; fi
  s=$(mode "$o/$w") b=$(mode "$o/big") f=$(fmt "$o/$w")
  [[ $d$w == 32cfg && $f == *RGB565 ]] && x+=(--round565)
  python3 normal-size-equal.py "$o/$w" "$o/big" --min 6 "${x[@]}" > "$o/$w-equal.txt" 2>&1 || v=FAIL
  [[ $s == *"$m ($d-bit)" && $b == *"640 x 480 ($d-bit)" ]] || v="VOID (modes: $s / $b)"
  [[ $v == ok ]] || bad=1
  echo "$d-bit $w: $v | $(tail -1 "$o/$w-equal.txt") | $s, $f"
}
for d in 16 32; do
  one "$O/$d/big" games/shards/ACSETUP-OFF.CFG $d
  row $d cfg; row $d max
done
exit $bad
