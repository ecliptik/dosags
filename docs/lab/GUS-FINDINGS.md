# GUS backend on the release exe -- findings (2026-11-05, lab; rig evidence GUSC16-2026-11-05)

Not a regression. No change since the 09-15 S7 GUS cells (385676cb) alters what the GF1 plays: the hub GUS files
(gus_pcm_stream.c/.h, gus_sink.c, gus_dram_floor.c) are byte-identical; SDL 0199 and 0269 touch SDL_dosaudio_gus.c
with diagnostics only; ags 0352 removes diagnostics only; ags 0348/0349 return early on GUS; the mixer's GUS pump
branch (vendor/ags/Engine/platform/dos/dos_audio_mixer.cpp:659-680) is unchanged but for a reporting call. The 09-15
cells show no PCM clip played (GUSQ2: only "Playing music 0"; SNDB: midi=none), so their underruns=0 proved nothing.
The one behavioural change on the path is ags 0096 (7d35c007, 09-17): audio pumped ~1/ms while waiting for the
next frame (Engine/ac/timer.cpp:169), which multiplies the underrun counter and would expose D4.

Bugs (all present at 09-15; hub `.sdl-dos-ports/shared/audio/gus_pcm_stream.c` + the engine's finish rule):
- D1 short clips and clip tails never play: gus_pcm_stream.c:109 uploads only full 4,096-byte chunks; every clip
  loses (len mod 4096) bytes (sound 3: 1,757 B); clips < 4,096 B (every 5 Days footstep) never start.
- D2 channels never finish: the unsent tail keeps IsEmpty() false (openalsource.cpp:48 via dos_audio_mixer.cpp:425),
  so AudioPlayer::Poll (audioplayer.cpp:355) never ends the clip; each pump past the last half adds one underrun
  (gus_pcm_stream.c:310) -- the 39,631 is stuck streams x pump calls, not audible dropouts.
- D3 SFX voices and GF1 DRAM leak: gus_pcm_stream_close (:336) frees the voice only if the stream started; each
  never-started short clip leaks one of the 5 SFX voices (after five, all later PCM is silent) and each failed open
  still allocates 8 KB of DRAM and raises the floor (:165, :180 before the voice allocation at :182).
- D4 (hypothesis, rig only): SDL_dosaudio_gus.c:161-171 documents a PicoGUS start race (a just-started voice reads
  "stopped"); its guard (SDL_HINT_DOS_GUS_REAP_GRACE) is off by default and SDL_DOSGusVoiceActive (:1102-1124) shares
  it. With 0096's ~1 ms polls the stream would skip half-buffers (simulated: 1,116 of 1,486 ms of sound 3 audible).

Reproduction: 86Box (v5.3, ap5s, GUS 240h/5/1, 1 MB) passes the GF1 probe and dispatches GUS MIDI; the counters
reproduce with both binaries (today's a1dba5d61624: 8,481 in 129 s; the 385676cb tree: 486 in 135 s at ~9 fps), with
the rig's stuck-channel signature (a repeated sound goes to a new channel). 86Box plays no audio from our driver
(Gravis's own ULTRINIT + PLAYFILE is audible) -- not investigated. A host simulation of the unchanged hub
gus_pcm_stream.c (stub GF1) confirms D1-D3 and the pump-rate scaling. Lab files: build/ws/gusbisect/ (untracked),
worktree ~/git/dosags-lab-gus.

Not determined: K3 (sound 3 absent from the capture: D1-D3 predict ~1.49 s should play; D4 could explain it); the
music's 1.02 s gap (one zero-event MIDI window and a 359 ms main-loop stall at tick 2404 in the rig log; no GUS MIDI
code changed); M1/M2 (pre-registered as patch-set differences).

Fix direction (hub change, review first): flush a padded tail when the source is done (D1/D2); free the voice on
close whether or not it started, and allocate the voice before uploading (D3); then test D4 on the rig
(REAP_GRACE, and the old binary build/ws/gusbisect/bin/old385676cb.exe sha256 253bb58b... as a control).

## Addendum 2026-11-21 (lab, DOSBox-X; the owner: "GUS audio, lab first", then dosags stopped for a week)

**Why v0.1 / v0.1.1 drop GUS sound effects: the fix above was never landed.**
- The hub side is on sdl-dos-ports main: 6f3f66e (flush a clip's partial tail; report when a stream has drained) and
  f2515cf (return the voice on every close; claim it before any DRAM). dosags's .sdl-dos-ports pin is still 8e6a9c9,
  older than both. Between the pin and hub main only shared/audio/gus_pcm_stream.{c,h} differ in audio and patches.
- The engine side is ags 0356-0358 (tail flush and drained(), stream-open counters, voice-stream reuse). They were never
  committed: they sat untracked in ~/git/dosags-lab-gus, and their slots 0356-0358 are still free on main.
- Round G1's GUSS0 cell (underruns 0) ran a lab binary with both sides applied by hand; the shipped exe never had them.
- Rebased onto 0383: docs/lab/gus-0356-0358-on-0383.diff. A 3-way apply gave three trivial conflicts, resolved by
  keeping both sides; in dos_audio_mixer.cpp's shutdown, 0358's "gusstreams ... reuses=" line replaces 0357's.

**The mechanism, seen in DOSBox-X** (tests/harness/gus-lab/; the scene is 5 Days room 3, with the same 60 in-guest clicks in
every cell):

| cell | exe | audio (lev.py) | "Playing sound" lines | pcmcache entries | gusstreams |
|---|---|---|---|---|---|
| L1-SB (capture control) | v0.1.1 c68241073cb0, SB/opl3 | 47-58 dB from second 17 | 5 | 4 (141 KB) | -- |
| L2-GUS | v0.1.1, gus | silent (nothing above 30 dB) | 0 | 2 (7 KB) | -- |
| L3-GUSFIX | 0383 + rebased 0356-0358 + hub gus_pcm_stream (e843afc823fb) | still silent, music included | 2 | 4 (133 KB) | opens 3, failures 0, reuses 144 |

- On v0.1.1 the footstep clips (under 4 KB, D1/D2) never finish. They hold the game channels, so play_sound_priority
  (Engine/media/audio/audio.cpp:736) finds no free channel and drops every scripted effect before PlaySoundEx logs or
  loads it. Sounds 3 and 9 never load.
- With the fix, channels free up and the effects load, and some play (2 lines against SB's 5; not yet explained).
- **New blocker for lab work:** our GUS output is silent in DOSBox-X as well as in 86Box, MIDI included. Yet the PicoGUS
  plays our music (WRONG, see the 2026-12-21 addendum), and Gravis's own player is audible in 86Box. Suspect our init: the GF1 reset register (0x4C) DAC
  enable, or the mix-control register (2X0) line-out bit. Unverified.

**PicoGUS firmware v4.1.1** (researcher, read from github.com/polpo/picogus at tag v4.1.1, commit 74f57e56):
- The GF1 output rate is 370 MHz / round(370e6 x N / 617400). That is within 0.08 cents of 617400/N at every voice count
  14-32, so SDL_dosaudio_gus.c's rate model is right.
- FC semantics are the GF1's: (FC>>1)/512, bit 0 ignored.
- So the "-24 cents" (K2/M1) is not a rate error. It was a best-shift fit at correlation 0.38 with M2 failing
  (GUSS0-2026-11-06 CAPTURE-CHECK3), not a tone measurement.
- Known small flat biases: FC truncation plus bit 0 (22050 Hz -> FC 730, -3.4 cents), and gus_sink's whole-Hz note
  table (+/-2.5 cents at C4, -10.8 at C2).
- D4 as documented does not exist: a read of reg 0x80 returns WaveCtrl as written, with no latency. The one real core-1
  RMW race (fixed upstream in 26d2a60, v4.2.0-beta.0) cannot eat our GO write.
- 28 voices: v4.1.1 clocks the DAC at 22050 Hz, and some PCM510xA DACs are silent there (upstream CHANGELOG). It is not a
  rate mismatch; the comment at SDL_dosaudio_gus.c:107-116 / :598-606 should say so.

**Next (in order):**
1. Find the emulator silence (init register writes vs ULTRINIT), so the lab can hear our GUS output at all.
2. Land the fix: review ags 0356-0358 (the rebased diff) and a subtree pull of the hub (`git subtree pull
   --prefix=.sdl-dos-ports <hub> main --squash`). Then the ratchet and a DOSBox-X check.
3. Pitch: capture the driver's 22050 Hz test tone (SDL_dosaudio_gus.c:803-830; expect -3.4 cents) on DOSBox-X, then on
   the rig.
4. Only then a 486 GUS round, pre-registered and on the owner's OK.

## Addendum 2026-12-12 (dosags, DOSBox-X only; lab's request 01M9Q23GRQ, "GUS step 1")

**Step 1 answered: the emulator silence is our upload mode, not our init.** Since ags 0074 (09-15) the port makes
`SDL_HINT_DOS_GUS_PIO_AUTOINC=1` the default, so gus_upload_pio (SDL_dosaudio_gus.c:668-693) programs the DRAM address
once and then writes every byte to 3X7, assuming the card advances the address itself. DOSBox-X 2025.02.01 does not:
its 3X7 write (src/hardware/gus.cpp:1817-1824) stores to `GUSRam[gDramAddr]` and never moves gDramAddr. Every sample
and every .pat therefore collapses onto its first DRAM byte, and every voice plays a constant, which is silent. The
reset/DAC writes are fine: GUSReset (gus.cpp:616-724) keeps bits 1-2 for our 0x00, 0x01, 0x07 sequence, and the voice
renderer only needs bit 1 (DAC enable).

Same harness, scene and 60 clicks as the 2026-11-21 table; the only change is `SDL_HINT_DOS_GUS_PIO_AUTOINC=0`:

| cell | exe | upload | audio (lev.py) | "Playing sound" | spectrum, seconds 8-78 |
|---|---|---|---|---|---|
| L2-GUS (11-21) | v0.1.1 c68241073cb0 | pio+autoinc | silent (0 s above 30 dB) | 0 | -- |
| L5-V011-NOAI | v0.1.1 c68241073cb0 | pio | 71 of 79 s above 30 dB | 0 | tonal, 131-2116 Hz peaks, no DC (mean within +/-85) |
| L3-GUSFIX (11-21) | e843afc823fb | pio+autoinc | silent | 2 | -- |
| L4-GUSFIX-NOAI | e843afc823fb | pio | 71 of 79 s above 30 dB | 3 | sound under a growing negative DC offset |

- L5 is the music (the effects still never play on v0.1.1, as D1/D2 predict). The earlier 11-05 counter-only DOSBox-X
  cells that logged `upload=pio` were never recorded, so this is the first audible GUS capture of our driver.
- **New, L4 only: a DC offset that grows as the cell runs** (mean -2.7k at 8 s, -10k at 23 s, -23k at 73 s; 0.12% of
  samples clip). It looks like voices that stop holding a non-zero sample at a non-zero volume, one more per finished
  stream. Real GF1s also keep outputting a stopped voice's current sample, so this needs a look in the step 2 review
  of ags 0356-0358: the tail's pad value, and whether a finished voice is ramped to zero. Hypothesis, unverified.
- Not determined: why the rig's PicoGUS plays our music with autoinc on (it does not: 2026-12-21 addendum). PicoGUS v4.1.1's 3X7 write
  (sw/gus/gus-x.cpp:1439-1447, tag v4.1.1) does not auto-increment either. Check the rig run's RUNMANIFEST (ags 0077
  records the hint) and the card's firmware version before concluding. A classic Gravis GF1 is not known to
  auto-increment on 3X7. If that holds, 0074's default is wrong for real cards too, and the 86Box silence (and its
  silent test tone, which also uploads through gus_upload_pio) is the same cause. Unverified here.
- Side finding, not the silence (uploads are PIO): gus_program_irq_dma (SDL_dosaudio_gus.c:436-441) writes the IRQ code
  with 2X0 bit 6 clear and the DMA code with it set. DOSBox-X treats bit 6 set as the IRQ latch (gus.cpp:1689, citing
  the SDK), so in the emulator our latches come out as DMA 6 and IRQ 5 instead of DMA 3 and IRQ 7. That matters only to
  `SDL_HINT_DOS_GUS_DMA_UPLOAD=1`. Not checked against the SDK itself.

**For lab work:** run GUS cells with `SDL_HINT_DOS_GUS_PIO_AUTOINC=0` (xrun-gus.sh takes it as an extra KEY=VAL) until
step 2 decides the default. Cells: build/ws/gusbisect/xout/L4-GUSFIX-NOAI and L5-V011-NOAI (untracked).

## Addendum 2026-12-21 (dosags; GUS step 2, lab's request 01MAD6D8T8)

The GUS card here is always the PicoGUS (no Gravis card on the rig), so the reference is its firmware source, v4.1.1.

**1. Correction: the PicoGUS never played our music correctly.** The addenda above say it does; they went by level and
onsets. Against the reference render (same method for every row; chroma cosine, best alignment, seconds 8-75 of the
emulator cells and the scored 100 s span of the rig cells):

| capture | upload | spectral corr | pitch | chroma vs song | vs transposed control |
|---|---|---|---|---|---|
| rig, AdLib OPL2 (ADLC16B), control | -- | 0.80 | 0 cents | 0.84 | 0.53 |
| rig, PicoGUS (GUSC16, GUSS0, GUSS1B) | set-once (0074) | 0.43-0.44 | -23 / -24 cents | 0.62 | 0.70 |
| DOSBox-X, v0.1.1 (L5) | per-byte | 0.86 | +3 cents | 0.89 | 0.57 |

- Likely cause: ags 0074 makes SDL_HINT_DOS_GUS_PIO_AUTOINC=1 the default, and PicoGUS v4.1.1, like DOSBox-X, never
  advances the DRAM address on a 3X7 write (gus-x.cpp:1439-1447). Each sample collapses onto one address.
- Why noise on the rig but silence in DOSBox-X: DOSBox-X clears its GUS memory, PicoGUS does not clear its PSRAM
  (gus-x.cpp:1836, `#ifndef PSRAM`), so voices play whatever was there. Inferred from the source, not measured.
- So "-24 cents" is not a pitch figure, and the 09-15 A/B that kept 0074 (S7-gus-autoinc-ab-realhw) measured freezes and
  time only, never whether the samples arrived.

**2. The DC offset is the 8-bit sign, and SDL 0270 fixes it.** We upload effects unsigned (0x80 = silence); the GF1,
DOSBox-X and PicoGUS (LoadSample8) all read signed, so silence plays as -128, and every finished stream parks a voice
there. Rounds G1/G2 recorded 0270 as falsified, but both cells ran with set-once uploads, so no effect data reached
the card in either arm. The same two binaries in DOSBox-X with AUTOINC=0:

| cell | exe | capture mean (10 s blocks) | chroma vs song / control |
|---|---|---|---|
| L6-S0-NOAI | S0 854228747226, no 0270 | -4,810 to -12,844 | 0.796 / 0.628 |
| L7-S1-NOAI | S1 2d00e8b416f0, with 0270 | -37 to +174 | 0.892 / 0.573 |

**3. Landed** (slots 0356-0358 sort before the patches they were rebased onto, so they take new numbers):
- ags 0384-0386 = 0356-0358 (tail flush and drained(), stream counters, stream reuse), content identical to
  gus-0356-0358-on-0383.diff apart from the numbers.
- ags 0387, found reviewing 0384: a video with sound would never have ended on a GUS (VideoPlayer waits for IsEmpty()
  but never marked its source done). Not run: no such video has been played on a GUS yet.
- SDL 0270, on the evidence in 2.

Release build 137b760ce3ab, DOSBox-X, same scene and clicks:

| cell | backend | result |
|---|---|---|
| L8-0387-NOAI | GUS, AUTOINC=0 | music 0.887 / 0.569, +3 cents, no DC; effects load and play; streams opens=3 failures=0 reuses=144; underruns 0 |
| L10-0387-AI | GUS, shipped default | silent, as before: 0074 is still the default |
| L9-0387-SB | SB / OPL3 control | plays as L1-SB; underruns 0 |

Known cost, unchanged: a clip's tail is padded to a full 4,096-byte chunk, so its channel stays busy up to 0.37 s longer.

**4. PARKED 2026-12-21** (owner, via oyakata 01MAD88J9A: performance first, not sound). On resume:
1. Get tests/probes/gus-upload working in DOSBox-X (its README has the state), then run it once on the PicoGUS in PGGUS.
   It needs no capture, only its log.
2. If set-once is BROKEN there, change the 0074 default. Options: per-byte (exists, AUTOINC=0; song load 11.3 s against
   5.5 s on the 486 in the 09-15 A/B), or low-only (method C of the probe: address high once per burst, then low address
   + data; about 3 port writes a byte against 6, not written in the driver yet). Low-only is the better default if the
   probe shows it INTACT.
3. Music, effects and pitch on the rig need a recording: the capture stick is most likely dead and the owner is getting a
   replacement. v0.1.2 (the owner wants it) waits for that confirmation.
Nothing here has been heard on the PicoGUS. The shipped default is unchanged.
