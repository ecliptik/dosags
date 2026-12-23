#!/usr/bin/env bash
# rehearse.sh BATCHDIR EXE OUTDIR -- run the all-games batch (mkbatch.py) in DOSBox-X: mechanism only, never a speed.
# $REHEARSE_CONF: another DOSBox-X conf (gate-frames.sh runs at fixed cycles).
# One DOSBox-X, Sound Blaster live, private display, nice 19. Hold claude.lab-heavy first.
set -u
R="$(cd "$(dirname "$0")/../../.." && pwd)"
B=$1 EXE=$2 OUT=$3
mkdir -p "$OUT"
cp "$EXE" "$OUT/AGS.EXE"
inc=(--include "$OUT/AGS.EXE")
for f in "$B"/*; do [[ "$(basename "$f")" == BASE.BAT ]] || inc+=(--include "$f"); done
date +%s > "$OUT/start"; uptime > "$OUT/load.txt"
nice -n 19 "$R/tools/dosbox-run.sh" --exe "$B/BASE.BAT" "${inc[@]}" --conf "${REHEARSE_CONF:-$R/tools/dosbox-x-fast.conf}" --sb-live \
  --no-host-input --keep-stage --stage-file "$OUT/stage" --env "BLASTER=A220 I5 D1 H5 T6" --stdout "$OUT/STDOUT.TXT" > "$OUT/run.log" 2>&1
rc=$?
ST=$(cat "$OUT/stage")
date +%s > "$OUT/end"; uptime >> "$OUT/load.txt"
for f in "$ST"/*.LOG "$ST"/*.OUT "$ST"/*.AP "$ST"/*.STK "$ST"/*.FH "$ST"/PROFSTEP.TXT "$ST"/RUNNING.TXT "$ST"/BLASTER.TXT "$ST"/MEM.TXT "$ST"/DATE.TXT "$ST"/BASE.BAT "$ST"/CELLS.TXT; do
  [[ -f "$f" ]] && cp "$f" "$OUT/"; done
echo "rehearse rc=$rc wall=$(( $(cat "$OUT/end") - $(cat "$OUT/start") ))s running=[$(tr -d '\r' < "$OUT/RUNNING.TXT" 2>/dev/null)] stage=$ST"
