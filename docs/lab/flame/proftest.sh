#!/usr/bin/env bash
# proftest.sh EXE OUTDIR HZ SECS [EXTRA_ENV...] -- 5 Days room 3 in DOSBox-X with the stack sampler (0 = off).
# Hold claude.lab-heavy first. Mechanism only: an emulator profile says nothing about the Gateway.
set -u
R="$(cd "$(dirname "$0")/../../.." && pwd)"; E=$1 O=$2 HZ=$3 SECS=$4; shift 4
mkdir -p "$O"; x=(); [[ $HZ != 0 ]] && x+=(--env "DOSAGS_STACKPROF=$HZ"); for v in "$@"; do x+=(--env "$v"); done
cp "${CFG:-$R/tests/harness/presentation/trilbysnotes/ACSETUP-ON-512X384-ROUND.CFG}" "$O/ACSETUP.CFG"; [[ -n "${NOSOUND:-}" ]] && sed -i -E "s/^(enabled|usespeech|digiid|midiid) *=.*/\1=0/" "$O/ACSETUP.CFG"
timeout "$SECS" nice -n 19 "$R/tools/dosbox-run.sh" --exe "$E" --args '5DAYS.AGS --test --log-stdout=+mgs:info --user-data-dir C:\ --startr 3' \
  --include "$R/tests/harness/games/5days/5DAYS.ags" --include "$O/ACSETUP.CFG" --conf "$R/tools/dosbox-x-fast.conf" --sb-live --no-host-input \
  --keep-stage --stage-file "$O/stage" --env "BLASTER=A220 I5 D1 H5 T6" --env DOSAGS_FIXED_TIMESTEP=1 --env SDL_DOS_ALLOW_DIRECT_FRAMEBUFFER=1 \
  --env DOSAGS_TAS_AUTO_EXIT_TICK=1200 --env DOSAGS_TICKCLICKS=200,80,59 --env DOS_PORT_LOG_TAG=T1 --env DOSAGS_LOG_TAG=T1 "${x[@]}" \
  --stdout "$O/STDOUT.TXT" > "$O/run.log" 2>&1
echo "rc=$? hz=$HZ"
S=$(cat "$O/stage"); cp "$S"/*.LOG "$S"/STACKS.BIN "$S"/PROFSTEP.TXT "$O/" 2>/dev/null; cp "$S/STDOUT.TXT" "$O/" 2>/dev/null
cat "$O/PROFSTEP.TXT" 2>/dev/null; grep -a "stackprof" "$O/STDOUT.TXT"; grep -a -E "tick_rate_steady|frames_skipped|exit_code" "$O/T1.LOG" 2>/dev/null | cut -c1-160
