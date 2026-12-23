#!/usr/bin/env bash
# xrun.sh <tag> <exe> <mode: clicks|mouse> [extra KEY=VAL env...] -- one DOSBox-X GUS cell via dosags tools/dosbox-run.sh $LIVEFLAG "${LOCKARGS[@]}"
set -uo pipefail
TAG="$1"; EXE="$2"; MODE="$3"; shift 3
G=$HOME/git/dosags/build/ws/gusbisect; OUT="$G/xout/$TAG"; mkdir -p "$OUT" "$G/xtmp"
B="$OUT/bin"; mkdir -p "$B"; cp "$EXE" "$B/AGS.EXE"; sha256sum "$EXE" > "$OUT/EXE-SHA256.txt"
cp $HOME/git/dosags/build/ws/roundR4/S32P-ACSETUP-ON.CFG "$B/ACSETUP.CFG"
INC=(--include $HOME/git/dosags/tests/harness/games/5days/5DAYS.ags --include "$B/ACSETUP.CFG")
for p in "$G"/pats/*.PAT; do INC+=(--include "$p"); done
ENVS=(DOSAGS_LOG_TAG=$TAG DOS_PORT_LOG_TAG=$TAG DOSAGS_FIXED_TIMESTEP=1 SDL_DOS_ALLOW_DIRECT_FRAMEBUFFER=1 DOSAGS_MAX_SCALE=1
      SDL_HINT_DOS_AUDIO_BACKEND=${GUSLAB_BACKEND:-gus} ULTRASND=240,3,3,7,7 'ULTRADIR=C:\' DOS_PORT_LOG=1)
if [[ "$MODE" == clicks ]]; then ENVS+=(DOSAGS_TICKCLICKS=200,40,60 DOSAGS_TAS_AUTO_EXIT_TICK=3000); else ENVS+=(DOSAGS_TAS_AUTO_EXIT_TICK=5000); fi
ENVS+=("$@")
EA=(); for e in "${ENVS[@]}"; do EA+=(--env "$e"); done
printf '%s\n' "${ENVS[@]}" > "$OUT/ENV.txt"
parec --device=gusbisect.monitor --file-format=wav --channels=2 --rate=44100 "$OUT/$TAG.wav" & REC=$!
cd $HOME/git/dosags
LIVEFLAG=--sb-live
# in-guest input (DOSAGS_TICKCLICKS) only -> the tool's shared lock is legitimate; host mouse (xdrive) -> exclusive
LOCKARGS=(--lock shared --no-host-input); [[ "$MODE" == mouse ]] && LOCKARGS=(--lock exclusive)
[[ "$MODE" == mouse ]] && { "$G/xdrive.sh" "$OUT" & }
"$G/xmove.sh" > "$OUT/xmove.out" 2>&1 &
TMPDIR="$G/xtmp" SDL_AUDIODRIVER=pulseaudio PULSE_SINK=gusbisect DOSBOX_DISPLAY="${DOSBOX_DISPLAY:-:392}" \
  tools/dosbox-run.sh $LIVEFLAG "${LOCKARGS[@]}" --conf "$G/dosbox-x-gus.conf" --exe "$B/AGS.EXE" \
  --args '5DAYS.AGS --test --log-stdout=+mgs:all --user-data-dir C:\ --startr 3' "${INC[@]}" "${EA[@]}" \
  --stdout "$OUT/STDOUT.TXT" --keep-stage --stage-file "$OUT/stage.path" > "$OUT/dosbox-run.out" 2>&1
echo "dosbox-run rc=$?" >> "$OUT/dosbox-run.out"
kill -INT $REC 2>/dev/null; sleep 1
S=$(cat "$OUT/stage.path" 2>/dev/null)
[[ -n "$S" && -d "$S" ]] && { cp "$S"/*.LOG "$OUT/" 2>/dev/null; cp -r "$S"/LOGS "$OUT/" 2>/dev/null; }
tail -3 "$OUT/dosbox-run.out"
