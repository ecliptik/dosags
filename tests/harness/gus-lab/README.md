# GUS lab (DOSBox-X), 2026-11-21

Records audible output of one GUS (or SB) cell, for docs/lab/GUS-FINDINGS.md's 2026-11-21 addendum. Lab only, never a gate.

- Needs: build/ws/gusbisect/pats/*.PAT (the GUS patch set; third-party, NOT committed) and
  build/ws/roundR4/S32P-ACSETUP-ON.CFG. The scripts keep their output under build/ws/gusbisect/ (xout/, xtmp/).
- Create the capture sink:
  `pactl load-module module-null-sink sink_name=gusbisect sink_properties=device.description=gusbisect`
  Unload it afterwards (`pactl unload-module <id>`).
- One cell: `GUSLAB_BACKEND=gus|opl3 tests/harness/gus-lab/xrun-gus.sh <TAG> <EXE> clicks`. xmove.sh moves DOSBox-X's
  audio onto the sink, and parec records <TAG>.wav.
- Read it: `python3 tests/harness/gus-lab/lev.py <wav>` (per-second dB); grep STDOUT.TXT for "Playing sound",
  "gusstreams" and "pcmcache".
- build-gus.sh: the GUSFIX lab exe (0383 + rebased ags 0356-0358 + hub gus_pcm_stream) in the dosags-ring worktree. It
  restores the worktree on exit. Its paths are this session's scratchpad: adjust them.
- Hold the bus lane (claude.dosbox-x.lane392) while running.
- GUS cells need `SDL_HINT_DOS_GUS_PIO_AUTOINC=0` as an extra KEY=VAL: DOSBox-X does not auto-increment the DRAM
  address on 3X7 writes, so the port's autoinc default (ags 0074) is silent here (GUS-FINDINGS.md, 2026-12-12).
