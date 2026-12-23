# PLAN-PERF -- speed across all the test games (2026-12-21)

Owner, 2026-12-21 (via oyakata 01MAD88J9A, 01MAD89X1N): performance for all the test games, not sound; flame graphs
to find the hotspots. This replaces PLAN-FPS.md's work order; its constants table and old rounds stand as history.
The MS3 99% and 2x targets stay parked: MS3 is measured again, and gains are reported, not scored against 99%.

## 1. The test games and their last known speed

All on the Gateway with the **486DX2-66**, Mach64, sound on, 40 ticks/s, unless the row says otherwise. The Gateway has a
Pentium OverDrive 83 since 2026-12-17, so **none of these is a baseline**. Source: the program's own log (RUNMANIFEST and
the DOS-PORT lines). "Displayed" = 1 - frames_skipped / ticks, over the loop outside stalls (gaps of 250 ms or more).

| game | mode | scene | build (date) | displayed | slow stretches in the run | record |
|---|---|---|---|---|---|---|
| Shards of God | 640x480, forced 16-bit | title screen, idle | 96729c73fc14 (09-16) | **0.16 fps** | not split out | S16TV1 |
| Shards of God | 640x480, 32-bit | title screen, idle | 96729c73fc14 (09-16) | **0.05 fps** | not split out | S32TV1 |
| Maniac Mansion Deluxe | 320x200, 16-bit | MS3: walking, 114 clicks, rooms 1 -> 2 | f2e183845d2f = v0.1.1 (11-19) | 95.33 / 94.79% | 6.4 s stalled; the room change 4.0 s | RTA1, RTA2 |
| Maniac Mansion Deluxe | 320x200, 16-bit | character select, idle | c754df64babd = v0.1 (11-06) | 99.90% x2 | 1.0 s | N7M1, N7M2 |
| AGS Quest | 640x360, 16-bit | AutoPilot demo, rooms 1-4, one save and load | d5c8fe52808a (11-13) | 98.0% x2 | **83 s of 169 s**; a room change takes 6.3 s (median of 8), the load 9.2 s | RPAQ1, RPAQ2 |
| Trilby's Notes | 320x200, 8-bit | room 35, clicks | v0.1.1 (11-19) | 99.3% | 1.6 s | RV8A, RV8C |
| 5 Days a Stranger | 320x200, 16-bit | room 3, clicks | v0.1.1 (11-19) | 99.4% | 1.3 s | RV16A, RV16C |
| 5 Days a Stranger | 640x480, forced 32-bit | room 3, clicks | v0.1.1 (11-19) | 99.5% | 1.6 s | RV32A, RV32C |
| 7 Days a Skeptic | 320x200, 16-bit | room 2, from a save | c754df64babd (11-06) | 99.50% | 0.8 s | P9SD |
| IOAWN4T | 320x200, 32-bit | -- | -- | never run on the Gateway | -- | 988 MB: left out by the operator (09-15) |

What the list already says:
- "Displayed" leaves out stalls, so it hides the worst thing a player sees: room changes. AGS Quest reads 98% and
  spends half its run in stalls. During a transition a frame takes 169 ms, about 6 fps.
- Start to first playable frame is 13-36 s in these runs. The baseline records it.
- The Shards figures are three months old and predate most of the drawing work. They say "measure", not "0.16 fps today".

## 2. Baseline round (POD83) -- pre-registered 2026-12-21

- **Build:** release flavour with ags 0388 (dosags 3a6ebd9b), sha256 59fd49f9d1ec..., stamp bd5e371ad369. The parked GUS
  patches are in it; they do not run on a Sound Blaster. The ratchet has to pass first (section 5).
- **Tonight's run (2026-12-21, lab 01MADM42TR, before the ratchet): every figure is "regression not yet passed".** Not
  released v0.1.1: it has no ags 0388, so no slowest-1% or longest-gap figure, and both are pre-registered below.
  Order: START.BAT (one short scene and the start checks), QUICK.BAT (three short games), then BASE.BAT, each as one
  `vcctrl-cell --batch` (tests/harness/baseline/runcell.sh). If tonight's ratchet fails, lab and I choose what to repeat.
- **Batch:** tests/harness/baseline/mkbatch.py writes BASE.BAT: 9 scenes, each twice, in the order 1..n then n..1.
  Shards 16- and 32-bit (300 ticks), MMD in play (5,000) and at character select (2,000), AGS Quest to its own end,
  Trilby's Notes, 5 Days 16- and 32-bit, 7 Days (5,000 each). No host input: saved games and DOSAGS_TICKCLICKS. MMD in
  play is not MS3's walk (host mouse), so do not compare it with the MS3 figures. A hang costs one run: BASE <label>.
- **Logging:** engine stdout at `info`. At `all`, Trilby's Notes wrote a debug line on 3 ticks in 4, which players
  never have. RUNMANIFEST figures stay in memory until exit.
- **Metrics per run:** displayed %, tick rate, fps_p50, present gaps p99, p99.9 and longest (scope=play), stall total,
  room-change p50, boot time. Read with tests/harness/baseline/readbatch.py.
- **Valid only if:** exit 0, the stamp matches, ticks reach 98% of the target, and the expected rooms and mode show;
  BLASTER.TXT and MEM.TXT are kept. A pair more than 1 point apart in displayed % is re-run, not averaged.
- **Start checks, every boot (lab 01MADG1C):** DATE.TXT not 01-01-80 and MEM.TXT with 43,556 KB of XMS free, or restart
  first; the card's AGS.EXE hash equals the build's. Read all three from the short first cell, before the batch.
- **Launch:** one `vcctrl-cell --witness camera` cell for the batch, after a short cell that needs no typed input, after
  a reboot to clear old DOS_PORT_* variables. Allow 5 min of power-on slack.
- **Rehearsal (DOSBox-X, 2026-12-21):** full length, 18 of 18 valid, 1,759 s, at log level `all`; 112.5 MB to send.
  Three pairs were over 1 point apart at host load 15-18. Emulator speeds are not results.
- **Time on the Gateway:** 29 min, plus Shards, which runs on slow frames: at its September 486 speed (1,000 ticks in 18
  min 16-bit, 53-70 min 32-bit) its four runs would take 43-53 min, so allow 90 min in all.

## 3. Profiles and flame graphs

- **The Gateway sampler exists:** probe 0306 v5+ (RTC interrupt, 1024-4096 Hz, buffer in memory, written at exit). Under
  CWSDPMI it reads the interrupted address correctly and has a self-check that stops it otherwise. It has only been run
  with sound off. It records one address per sample, which gives a flat profile, not a flame graph.
- **To add:** a call-stack walk along the frame pointers in the interrupt handler, bounded to the program's own locked
  stack, in a build with -fno-omit-frame-pointer. Self-check: a known nested call chain must come back in order in at
  least 90% of its samples, or the run is void.
- **Its costs, both measured on the Gateway, same scene:** the frame-pointer build against the release build with the
  sampler off, then sampler on against off. Speeds are never quoted from a profiling run.
- **Output per game:** raw samples, folded stacks and an SVG in docs/lab/flame/, plus one combined SVG in which every
  game has equal weight. Stalls and play are separate graphs, because section 1 shows they are different problems.
- **Limits:** time inside DOS, the BIOS or the mouse driver shows as one block, "outside our code".
- A Linux build under perf is optional and is labelled "logic only": no video memory, cache or FPU conclusions from it.

## 4. Ranked plan

**Provisional: ranked from old logs, before any profile.** The flame graphs decide the real order. Slowest first, then by
how many games gain.

1. **Shards of God.** By far the slowest on record, for reasons not known today. Baseline first; if it is still under
   10 fps, its flame graph comes before everything else.
2. **Room changes and fades** (AGS Quest most; probably every 16- and 32-bit game). Leads: the 16-bit fade recomputes
   every pixel at each step (screen.cpp, patch 0123), 169 ms a frame at 640x360; room loading and scripts are the rest.
3. **MMD in play.** Leads from the November profiles: script execution, then sprite drawing and route finding.
4. **Start-up time,** 13-36 s on the 486, in every game. A profile over start-up says how much is disk.
5. **The last 0.5% on 5 Days, 7 Days and Trilby's Notes.** One stall per run; expected to follow from item 2.

Every change: its own patch and switch, a predicted gain written first, before and after on the Gateway in the same
power cycle, and an identical picture in DOSBox-X's screen-equality gate. A change that misses its prediction or changes
the picture is not shipped by default.

## 5. Order of work

1. Regression ratchet on the current tree, then push. The 12-21 daytime run was stopped after 10 of its checks: at load
   ~20 the paired runs froze on different ticks (7 checks invalid); every same-tick pair was equal. **Rerun tonight,
   2026-12-21 23:00-03:00 PT** (lab 01MAD900CR): hold claude.lab-heavy 4 h, start at 1-minute load < 6, skip if not by
   00:30, log the load per check, repeat different-tick pairs, release, ping nobody. The timer is a session cron job at
   23:02: **it is lost if the session restarts, so set it again.**
2. Frame-time histogram, the batch and its rehearsal -> baseline round.
3. Sampler with stacks, checked in DOSBox-X -> profiling round. It can share the baseline's power cycle if it is ready.
4. Flame graphs, top five hotspots per game, final ranking -> oyakata.
5. One improvement at a time, from the top.

## 6. State, 2026-12-21 18:36 PT

- **Baseline done:** 18 of 18 valid, docs/lab/BASELINE-POD83-2026-12-21.md. Not yet regression-passed.
- **Flame graphs: the Gateway hung** at 18:20 in the first profiling scene (Shards 16-bit, sampler on). One power cycle,
  then clock, memory and CHKDSK good. Last log line: "Initialize path finder", just before the first room loads.
  - **Probable cause: the sampler took too much memory.** With its 12 MB locked buffer only 6.2 MB was left. The same lock-up
    (black screen, no return to DOS) happens in DOSBox-X when none is left (memsize 24, 16- and 32-bit): the swap file is
    deleted, so CWSDPMI seems to have quit with the sampler's timer interrupt still on. Not proven to be the Gateway's case:
    with memory matched to it (memsize 34, 6.7 MB left) the old sampler swapped 9 MB, ran slowly and finished.
  - Ruled out in DOSBox-X: swapping by itself, ems=emm386 / true / false (48 and 32 MB), and the game's own BIOS wait.
    Not testable there: MS EMM386, SMARTDRV and the real BIOS.
  - **Fixed in dos_stackprof.cpp:** 4 MB buffer (DOSAGS_STACKPROF_MB), every lock checked (__djgpp_ds_alias was never
    locked), and it stands down with less than 6 MB left after the buffer. Passed at 24, 34 and 48 MB, no lost samples.
  - Next on the Gateway: one short light scene (5 Days or 7 Days), Shards last.
- **Lead for Shards' 32-bit start: the Gateway seems to give a game about 32 MB of its 48.** Free memory at one point in the
  start was 18.7 MB there and 34.0 MB in DOSBox-X with 48 MB, which puts the Gateway's pool at 32.5 MB (MEM shows
  42.5 MB of XMS free). Likely reason: CWSDPMI takes VCPI memory when EMM386 is loaded, and MS EMM386 caps that at 32 MB.
  - Without the sampler in DOSBox-X, 32-bit Shards swaps 0 MB at 48 and 44, 4.9 at 36, 7.0 at 34, 9.1 at 32; its start goes
    from 3.4 s to 8.3 s (34) and 11.0 s (32). 16-bit does not swap at 34 or 32.
  - To test on the Gateway: the same 32-bit scene booted without EMM386. Then either a start-up tip or less memory use.
- **Ratchet 20261222T070221Z (2026-12-21 23:02 to 00:06 PT, exe e27219eb1855, load 0.5-3.2): behaviour passed.** Every
  picture, input, journey and sound check passes; only the two exact size limits fail.
  - sb-alive-clk-throttle first gave no number: the run crossed midnight, so its clock span read -86187 s. Repeated after
    midnight (20261222T080647Z): PASS, 213405 ms over 214 s. Harness gap: ratchet-facts.py should add a day.
  - exe-bytes 8724042 (limit 8711712, +12330) and code-lock-bytes 5234896 (limit 5231440, +3456). By build:

    | Change | exe | code lock |
    |---|---|---|
    | before 0384 (likely the hub's gus_pcm_stream.c, de036a41) | +594 | +224 |
    | ags 0384-0387 + SDL 0270 (GUS) | +831 | +864 |
    | ags 0388 (frame-gap percentiles) | +10905 | +2368 |

    The last build is byte-identical to the tested exe. Of 0388's growth 8192 bytes is data.
  - **Limits approved by lab (bus 01MAED57TN9J); both size checks pass at them (20261222T081717Z).** Pushed after that.
    ratchet-facts.py now handles midnight (tests/harness/test-ratchet-facts.sh).
  - The baseline counts as regression-passed (lab, bus 01MAEDCC7617): same source, fixed timestep set the same.
- Work order by the baseline: Shards per-frame time, room changes, start-up.

## 7. Pre-registered: Shards with and without EMM386 (Gateway, 2026-12-22, slot from lab)

Written 2026-12-21 20:35 PT, before any run. Release build, no sampler, the same scene and settings as the baseline.

- **Runs:** 32-bit with EMM386 (A) and without (B), order A B B A; then 16-bit the same way if time allows.
- **Record:** start-up seconds, ms per drawn frame, the two long start stalls, CWSDPMI's free physical memory, the swap
  file's size, and MEM /C in each profile.
- **Expected, 32-bit:** B sees at least 40 MB instead of about 32.5; no swap file growth in B, 7-9 MB in A; start-up falls
  from 60 s to 20-30 s; ms per drawn frame stays within 5% of 599 (the title's frames are too even to be swapping).
- **Expected, 16-bit:** no change beyond 1 s (15.5 s) or 5% (308 ms), since it did not swap at this size in DOSBox-X.
- **The lead is wrong if** B's start-up gain is under 10 s, or A shows no swapping. Then profile the start instead.
- **Before the slot:** the release log has no physical-memory or swap figure (memory_min_free_kb counts swap space), and
  CWSDPMI deletes its file on exit, so both need a small log line or tool first. Build it after the ratchet has finished.
- **If the gain is real:** a README line for 48 MB machines with EMM386, or a warning in the log or on screen when a game
  starts swapping.
- **Then the sampler:** one light scene at 512 Hz in a single cell; after that a batch with Shards last. AGS Quest needs
  a buffer over 5.4 MB even at 512 Hz. The hang's cause stays "probable" until it is explained on the Gateway.

**Changes before any data (2026-12-22 00:45 PT, owner moved it to tonight):** one exe for all cells, a8606ed03b96 (stamp
8867414f6a74, AGSM.EXE): the release build of 943b7dc0 plus docs/lab/mem/memory-phys.diff. Its line in each log gives the
memory CWSDPMI has (total_kb), the least left free (0 = it swapped) and the free space on C: at start and exit (the drop
is the swap file). Batches by tests/harness/baseline/mkemm.py, one per boot: EMA (normal: EA1), EMB (NOEMM: EB1, EB2), EMC
(normal: EA2); in each, 32-bit first, then 16-bit. Its numbers are not mixed with the baseline's.

### State, 2026-12-22 00:58 PT: stopped before the first run (usage limit). No EMM386 data yet.

- **On the Gateway, verified:** C:\AGSBASE has AGSM.EXE (a8606ed03b96), EMA/EMB/EMC.BAT, the fixed sampler as AGSP.EXE
  (4e0ac79a8208), PL.BAT (one 7 Days cell, 512 Hz) and PROF.BAT (18 cells, slowest first). None of them has run.
- **Before starting:** hold rig.gateway2000, then ~/git/vcctrl/harness/vcctrl-boot --check PGSB. At 00:57 it said "nothing
  answers the keyboard" (exit 2), just after the restart, while the camera showed [PGSB] ready and C:\>. Check again.
- **Slot 1:** `tests/harness/baseline/runcell.sh EMA BEMA 900` in PGSB; vcctrl-boot NOEMM, --check, EMB; vcctrl-boot PGSB,
  --check, EMC. Then fetch E*.LOG, E*.OUT, EM*.MEM, EM*.DAT, EM*.DIR from C:\AGSBASE (--return comes back to PGSB).
- **Then** (lab 01MAEFBVVM and 01MAEFG3N7, the second not read in full): a. Shards at DOSAGS_MAX_SCALE=1, 16- and 32-bit;
  b. the instrumented exe with DOSAGS_TICKSTATS_FINE=1, 16-bit at 2x; c. NOEMM with cachemax=16384 if 32-bit fits; d. the
  sampler. Expected results go in this file first. The review's findings still need checking against the source.

### Tests a to c, expected results (written 2026-12-22 01:05 PT, before any run; lab 01MAEFBVVM)

The baseline ran Shards at 2x, where nothing is skipped and the whole picture is pushed every frame (review E, F1-F3).

- **a. Shards at 1x (DOSAGS_MAX_SCALE=1), normal boot, same exe as slot 1:** 16-bit from about 308 to 170-220 ms per drawn
  frame, 32-bit from about 599 to 400-450. Under 15% gain in both: the present is not the main cost, and the review is wrong.
- **b. Instrumented exe e27219eb1855, DOSAGS_TICKSTATS_FINE=1, 16-bit at 2x:** blit plus push is a third of the frame (80-130
  ms). Its frame may be a few percent slower than slot 1's. Only the split counts, not its speed.
- **c. NOEMM, 32-bit, cachemax=16384:** only if slot 1's NOEMM runs leave more than 12 MB free at the lowest point, because the
  larger cache can take 12 MB more. DOSBox-X with 48 MB left 6 MB, so I expect it not to fit; then a smaller value or no run.

### The clock's one-tick step back (lab 01MAEG6MRW, 2026-12-22): which figures it can touch

From the source, not yet measured. A stale read is 54.9 ms low, so one gap comes out 55 ms short and the next 55 ms long.

- **Not touched:** the share of ticks shown (`frames_skipped`) and the pacing. They use the engine clock, which never goes back.
- **Single values can be 55 ms off:** `present_gaps`, room and start-up journeys, `stall_ms`, every `tickstats_*`, the route and
  region timings, and SDL's own delays. Medians and means over many reads hardly move. Maxima and p99.9 can.
- So a lone maximum within 5 ms of 55 gets no named cause until the probe (`docs/lab/uclock/uclkprb.c`) has run.

### Room objects reuse their finished image (ags 0389), expected on the Gateway (written 2026-12-22 02:10 PT, before any run)

Results so far: docs/lab/SHARDS-POD83-2026-12-22.md. Five still objects of 320x400 are copied in full every frame. The patch
stops that. One exe (6927e2fa1e0c: AGSM plus 0389), DOSAGS_OBJ_REUSE=0 against 1, normal boot, order 0 1 1 0 at each depth.

- **16-bit at 2x:** from 307 to 200-225 ms per drawn frame. **32-bit at 2x:** from 599 to 380-450.
- **At 1x with the fix:** 16-bit 140-165 ms, 32-bit 200-270.
- Start-up is unchanged within 1 s. With the switch at 0 the times equal slot 1's within 3%.
- **Rule:** it ships if both depths gain 10% or more, no scene is slower, and the pixel check over the nine scenes finds no
  difference while its control does. Below 10% the cost isn't the copy, and I look again.

### State, 2026-12-22 03:35 PT

- Slot 1, tests a and b, the object fix and the clock probe are done: docs/lab/SHARDS-POD83-2026-12-22.md.
- **ags 0389 (still objects) and 0390 (16-bit fade colour) are in the series.** 0389 met its rule. Built: instrumented 44bcb2c8f81b
  (8,736,962 bytes, +12,920), release 9f750da759b5. The ratchet has not run on them; the two size limits need lab's approval.
- **The sampler trial was clean** (7 Days, 512 Hz, 3 MB of samples, good boot after). The full batch runs now on the sampler with
  0389 and 0390 (d50215b108e0); logs go to build/ws/baseline/hw-prof.
- Next: flame graphs and the ranking; SDL 0271 (the clock's retry and clamp); the 486 build's picture check at fixed cycles, because
  at full speed too many freeze shots land on different ticks; then fades.

### Shards in 32-bit: the 24-bit video mode (written before any run)

- Shards' push is a plain copy into the 32-bit mode: 1,229 KB in 130 ms. SDL_DOS_PACK24=1 (SDL 0210, off by default) uses the 24-bit
  mode instead: 922 KB, about 280 ns a pixel in 5 Days, so about 86 ms for a full screen.
- **Prediction:** 456 ms a frame off, 405 to 420 on. Order off, on, on, off; one exe (release, ags 0389, 0390, SDL 0271); 2x; EMM386 on.
- **Rule:** 5% or more less per frame, both pairs, start not slower by more than 5%: propose it as the default for 32-bit games, on a
  branch with a picture check. Less than that: leave it off and look at the copy itself.

### The 486-tuned build (branch cpu486), ready for the Gateway; rule written before any run

- Same source (ags 0388, hub 869ac2e), release flavour: default (-march=pentium -mtune=pentium) 1b9d9a980462, 8,685,388 bytes;
  486 (-march=i486 -mtune=i486) 0c81a215ebd4, 8,821,640 bytes (+136,252). The POD-83 is a Pentium core on a 486 bus, so the
  486 build may well be slower on it. The real 486 isn't fitted.
- **Picture:** 70 shots of seven rows (four at fixed cycles), the same in both builds. The rows read VOID only because the
  release flavour doesn't log skipped frames.
- **Cells:** Shards 16-bit and AGS Quest, order default, 486, 486, default, one block, nothing else changed.
- **Prediction:** within 2% either way on the POD-83, as most time goes to copies and memory, not to instruction choice.
- **Rule:** ship the 486 flags only if both scenes gain 2% or more in both pairs. Otherwise the default stays; a loss on the POD-83
  says nothing about a real 486, so a separate 486 download would need its own run on one.

### Next Gateway slot, three questions (written 2026-12-22 05:00 PT, before any run)

Branch fadestep: ags 0391 (fade step on two pixels, DOSAGS_FADEPAIR=0 is the old loop) and 0392 (24-bit mode by default for 32-bit
games, SDL_DOS_PACK24=0 is the old mode). One release exe for 1 and 2.

1. **AGS Quest, fade old / new / new / old.** 221 fade steps. The profile gives about 70 ms a step for the blend, and 16 for the push,
   which stays. The bench gives 45% to 71% of the old time, by picture. Prediction: room changes together 7 to 9 s shorter of about
   29 s (without the test's own screenshots). Rule: keep 0391 if room changes get at least 3 s shorter in both pairs and nothing in
   play gets slower.
2. **5 Days in 32-bit at 1x, mode 32-bit / 24-bit / 24-bit / 32-bit.** It holds full speed with the 24-bit mode. Prediction: no difference
   in the frame gaps (p50 24 ms), a shorter first fade. Rule: 0392 stays if p95, p99 and skipped frames are not worse with it.
3. **The 486-tuned build**, as written above, on exes rebuilt from the then current source.

**Results, Gateway, 2026-12-22 11:38 to 12:25 PT** (release 71a423791bc9, 17 runs, all valid):

- **1, fade: kept.** Old / new / new / old: the eight room changes up to the end of the fade-in took 27.5 / 21.6 / 21.8 / 27.4 s together,
  5.9 and 5.6 s less (21%). Predicted were 7 to 9. Play unchanged: 98.29% shown in all four, p99 35 to 36 ms.
- **2, 24-bit mode: kept.** Off / on / on / off: p95 28 / 27 / 27 / 28 ms, p99 30 in all four, shown 99.64 / 99.70 / 99.58 / 99.42%; start
  9.4 / 8.9 / 8.9 / 9.7 s.
- **Nine scenes once**, no fault, 1,043 s: seven at 40 frames a second; Shards' title 4.3 in 16-bit and 2.7 in 32-bit (233 and 369 ms).
- **3, the 486 build:** this afternoon, over all nine scenes.

### Next speed patches: empty sprite parts, see-through layers, the 2x copy (written 2026-12-22 11:10 PT, before any run)

What the emulator's list of one Shards title frame shows (16-bit, 18 entries, frame 81): one full background, one see-through
layer over the whole picture whose strength changes every tick while the scene fades in, and at least seven entries that put no
pixel on the screen, because they lie outside it or are empty where they cross it. The empty rows are still read pixel by pixel
every frame, and every entry marks its whole rectangle as changed, so the November 2x overlay's narrowing never applied here
(187 of 187 frames whole in 16-bit, 198 of 198 in 32-bit). After tick 200 only rows 167 to 200 of the 200 change (clouds), 10 to 11%
of the pixels. The title is a heavy scene, not a typical play scene.

Base: the profile of 2026-12-22 (ags 0389 in), 234 ms a drawn frame in 16-bit, 508 in 32-bit. Each patch gets its own off switch.

- **A. Draw and mark only a sprite's visible box.** Masked sprites cost 27 ms of 234 on the title, and 17% of a frame in 5 Days
  16-bit, 20% in 32-bit. The box is found once, on a picture's second unchanged draw. Prediction: title 10 to 20 ms off in 16-bit, 5 to
  10 in 32-bit; 5 Days unknown until its sprites are listed the same way, between 0 and 10% of a frame. No scene slower by over 1%.
- **B. See-through layers of one colour through small tables, two pixels at a time (16-bit).** Now 42 ms a frame in 16-bit (18.0%), 48
  in 32-bit (9.4%). Ceiling, if the arithmetic were free: about 32 ms off in 16-bit, because the memory is still read and written.
  Prediction: 22 to 30 ms off in 16-bit, 15 to 25 in 32-bit. Only scenes with such a layer gain; of the nine only Shards has one.
- **C. The 2x copy with 32-bit stores (from the November overlay).** Now 50 ms in 16-bit, 93 in 32-bit. Prediction: 28 to 36 ms off in
  16-bit, 55 to 70 in 32-bit. Applies to 2x only.
- State 13:45 PT, branch fps4: A = ags 0394, B = 0395, C = 0393. They passed the picture check over the nine scenes (tests/harness/gate-switches.sh),
  planted faults seen. Masked and alpha pixels read, emulator: Maniac Mansion's room -95%, AGS Quest -87%, Shards' title -60%, 5 Days -4%.
- **ags 0396, a repair found on the way.** 0369 (still characters) drew such a character in full once the room camera had scrolled, over a cover
  or GUI that is drawn only inside the changed areas; a later push then showed it through the cover. Seen with room objects in Shards' room 6,
  not seen with characters. 0369 is in the released versions. Switch: DOSAGS_SCROLL_CLIP.
- **D = ags 0397.** Equal so far, but its planted fault is visible in one scene only (5 Days 16-bit). Shards' room 6 started directly is no help: it
  stays covered in black. Not on by default before three scenes show the planted fault.
- **ags 0398, one copy of an object's picture instead of two.** Shards' start in 32-bit is 65 s with EMM386 (32 MB for the game, 7.2 MB swapped) and
  16.4 s without. The program grows to 42 MB; the largest item is a black 1280x800 character, 4 MB a copy. **Prediction (13:45 PT, before any run):**
  5 to 9 MB less at the peak, and the 32-bit start with EMM386 at 20 to 40 s; under 20 s only if the peak falls below 32 MB. Play unchanged.
  **Made exact at 17:40 PT, still before any run** (batch ONE1, Shards 32-bit with EMM386, off / on / on / off, 60 ticks): swapped
  (c_free_start - c_free_exit) 7.4 MB off, 0 to 1.5 MB on; end of the second long stall, the first playable picture, 60 s off, 20 to 40 s on.
  Rule: 0398 stays on by default if both pairs start at least 10 s sooner and the frame time after the start is not over 1% worse.
- **Today's Gateway base** is the release exe of the morning: 233 ms in 16-bit and 369 in 32-bit (the 508 above is the measuring build without the 24-bit
  mode). So A to C together in 32-bit: 369 to 265-295 ms. The gains in ms per patch stay as predicted.
- **D. A still object that is already on the screen isn't marked again (as ags 0369 does for characters).** With A, only the clouds'
  rows are redrawn, enlarged and pushed once the title has faded in. Prediction: those frames at under half their time in both depths.
  The riskiest of the four for the picture, so last.
- **A to C together, frames where everything changes:** 16-bit 234 to 150-175 ms, 32-bit 508 to 405-430.
- **Rule:** each ships if its scene gains at least half of the low end of its prediction in both pairs, no other scene gets slower by
  over 1%, and the picture check finds no difference while its planted fault is caught.

**Scripts (43% of a Maniac Mansion Deluxe frame), plan only.** 4.0 of 9.3 ms a frame. A quarter less interpreter time would give 1.0 ms a
frame, about 11%, and MMD holds its speed on the POD-83 already, so the gain shows on the 486. First step: count the instructions
executed by kind on the 486 night, then choose. No code before that.

**Every-frame picture check, 2026-12-22 16:35 PT** (tests/harness/gate-frames.py, emulator at fixed cycles, ags 0393 to 0400; all patches
off against all on, 0398 at every picture size; it compares the finished picture in memory, frame by frame):

- **No difference in any scene:** Shards title and room 6, 5 Days, MMD in play and at character select, Trilby's Notes, AGS Quest,
  7 Days at full length (5,033 frames), Shards through New Game in 16 and 32-bit (1,938 frames each).
- **Planted faults seen:** 0394 in four of four scenes; 0398 in both New Game scenes (38 and 40 frames), the only ones where a figure
  comes out from behind scenery with the same picture; 0397 only in 5 Days 16-bit, so 0397 is off by default when this is merged.
- **Two faults of the test, both repaired:** saves of other games break Shards' menu script, and Shards' first New Game leaves saves
  that send the next one another way. Each New Game run now starts without them.
- **What reaches the screen** (0192): no stale pixel in the 13 scenes, patches on and off. gate-present.sh on da6c46ad0336 (0393 to 0400,
  0397 off by default): 36 of 36 rows, 35 capture hashes equal. 0394's self-check: about 88,000 boxes, none wrong.
- **Not covered:** speed. The Gateway decides on that; its runs of 0393 to 0395 and of 0398 were stopped on 12-22 at 15:10, before the
  first of them. The full ratchet hasn't run on 0393 to 0400 either.

**Evening of 12-22, Gateway (POD-83, Mach64, EMM386), 20:25 PT on:**

- **486 program, nine scenes once: no fault**, all valid, 1,051 s. Against the release at noon (one run each): Shards' title 3.98 against
  4.29 fps in 16-bit, 2.78 against 2.71 in 32-bit; the other seven hold 40 ticks a second in both.
- **Fault found by the owner: every 8-bit game was shown at a quarter of its brightness**, in v0.1, v0.1.1 and every build since the palette
  code of 09-10. SyncPaletteIfNeeded passed Allegro's 0..63 values to SDL, which counts 0..255 and gives the card value >> 2. Repair:
  ags 0401. On the Gateway (batch TN1, two rooms of Trilby's Notes, old beside new): dark before, right after, 40.55 and 40.13 ticks a
  second in both. No check saw it, because each compared our program with itself. New: tests/harness/gate-colour.py compares a
  room's background with the game's own file in 8, 16, 24 and 32 bit; the repaired build reads 1000 to 1004 of 1000, v0.1.1 234.
- **0398 passes its rule and stays on** (batch ONE1, Shards 32-bit with EMM386, off / on / on / off, one exe, 60 ticks of the title): first
  playable picture 60.4 / 11.8 / 12.0 / 57.1 s; program start to the full picture after the fade 66.3 / 17.8 / 17.9 / 63.1 s. Predicted
  20 to 40 s. Late frames 326 / 298 / 298 / 326 ms (five frames each). The swapped amount isn't in this program's log; the least free
  memory rose by 7.5 to 7.9 MB (21.7-22.0 to 29.5-29.6 MB), as much as the predicted saving. Not run: a play scene.
- **0393 to 0395 on Shards' title** (batch SPD1, 14 runs, all valid; 0396 to 0398 off in all; median drawn frame, both runs of each the same):

  | On | 16-bit | 32-bit |
  |---|---|---|
  | none | 234 ms | 368 ms |
  | 0393, the 2x copy | 211 (-23) | |
  | 0394, visible box | 224 (-10) | |
  | 0395, translucent layers | 207 (-27) | |
  | all three | **171 (-63, 27%)** | **292 (-76, 21%)** |

  Predicted together: 150 to 175 and 265 to 295. The start is the same within the spread. The rule's second half, no other scene over 1%
  slower, is open: batch SPD2, 12-23 after sdlports' morning kit.
- **A trap in the reading, repaired:** the engine appends to a log that exists. Batches that reuse a tag left the old run in front and the
  reader took that one. readbatch.py now reads the last run, and mkbatch.py deletes an old log first.
- **v0.1.2 candidate** (main with 0396 and 0401; release 4e2a4c8ff123, log stamp abf4c6f285dc, instrumented 306b294fbe35):
  - Gateway, nine scenes (batch C9, 22:04 to 22:26 PT): all valid, no fault, seven at 40 ticks a second; Shards' title 4.28 fps in
    16-bit and 2.71 in 32-bit (at noon 4.29 and 2.71).
  - Full ratchet 20261223T053543Z: 39 pass; the two size rows over by 677 and 576 bytes, limits raised exactly. The eight colour rows
    gave no figure (the script was not executable); repaired, rerun 20261223T064428Z: 10 of 10 pass, every control fails as it must.
