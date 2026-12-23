# gusupl -- does the PicoGUS store what we upload?

Writes a pattern to GF1 sample memory three ways, reads it back, prints and logs (GUSUPL.LOG) how many bytes arrived.
No sound needed. PARKED 2026-12-21, NOT WORKING YET: the first DOSBox-X run (`-silent`) read nothing back
(prefill_ok=126 of 32768) and was rejected by its own check. Next: run it with `tools/dosbox-run.sh --sb-live`; if it is
still INVALID, compare its reset sequence with gus_reset_chip() / gus_dram_roundtrip() in SDL_dosaudio_gus.c.
In DOSBox-X expect A (set-once) BROKEN, B and C INTACT.

Build: `i586-pc-msdosdjgpp-gcc -O2 -Wall -march=i486 -o gusupl.exe gusupl.c`
