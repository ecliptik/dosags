#!/usr/bin/env bash
# GUS lab build (information, not a gate): the 0383 release + ags 0356-0358 rebased onto 0383 (already staged in
# dosags-ring's vendor/ags) + hub main's shared/audio/gus_pcm_stream.{c,h} (sdl-dos-ports f2515cf). Restores both after.
set -eu
unset TMPDIR
ulimit -v 5000000
W=$HOME/data/worktrees/dosags-ring
S=$HOME/data/tmp/claude-1001/-home-claude-git-dosags/8d15788e-024f-45ef-9590-8caefc025dbf/scratchpad/ry
HUB=$HOME/git/sdl-dos-ports
mkdir -p $S/exe
restore() {
  git -C $W/vendor/ags reset -q && git -C $W/vendor/ags checkout -q -- . && git -C $W/vendor/ags clean -fdq
  git -C $W checkout -q -- .sdl-dos-ports/shared/audio/gus_pcm_stream.c .sdl-dos-ports/shared/audio/gus_pcm_stream.h
  echo "restored: vendor [$(git -C $W/vendor/ags status --porcelain | wc -l)] hub-files [$(git -C $W status --porcelain .sdl-dos-ports | wc -l)]"
}
trap restore EXIT
cd $W
cp $HUB/shared/audio/gus_pcm_stream.c $HUB/shared/audio/gus_pcm_stream.h .sdl-dos-ports/shared/audio/
echo "hub files: $(git -C $HUB rev-parse --short main) $(sha256sum .sdl-dos-ports/shared/audio/gus_pcm_stream.c | cut -c1-12)"
make game DOSAGS_RELEASE=1 > $S/build-gus.log 2>&1 || { grep -n " error:" $S/build-gus.log | grep -v fat-lto | head -20 | cut -c1-240; exit 1; }
grep -n 'warning:' $S/build-gus.log | grep -E 'dos_audio_mixer|openalsource|gus_pcm' | head -5
cp build/ags-release/ags.exe $S/exe/GUSFIX.EXE
echo "GUSFIX: $(sha256sum $S/exe/GUSFIX.EXE | cut -c1-64) $(stat -c %s $S/exe/GUSFIX.EXE) bytes"
echo BUILD-DONE
