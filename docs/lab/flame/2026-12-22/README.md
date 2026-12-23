# Where the time goes, nine scenes on the Gateway (POD-83), 2026-12-22

Sampler build d50215b108e0 (ags 0389 and 0390 in), 512 samples a second, 18 of 18 runs valid: nine with the sampler (P1), nine
without (P2). No sample was dropped, no run hung. Graphs: `*-play.svg` (drawing and game work without waiting), `*-long.svg` (ticks
of 250 ms or more), `*-start.svg`. Numbers: `jobs.txt`, made by `../jobs.py`.

## Ranking, slowest first

| Scene | Work per frame | Top five jobs in a frame, ms |
|---|---|---|
| Shards, 32-bit | 508 | push to the card 130, sprites 106, enlarge to 2x 93, object pictures 67, DOS and memory host 62 |
| Shards, 16-bit | 234 | sprites 73, enlarge to 2x 50, object pictures 37, DOS and memory host 24, push to the card 19 |
| Maniac Mansion Deluxe, cutscene | 10.0 | scripts 4.2, rest of the tick 1.4, rest of scene set-up 0.9, background 0.5, object pictures 0.5 |
| Maniac Mansion Deluxe, playing | 9.3 | scripts 4.0, rest of the tick 1.3, rest of scene set-up 0.9, object pictures 0.5, moving characters 0.4 |
| AGS Quest | 8.0 | background 1.5, sprites 1.4, push to the card 1.0, rest of scene set-up 0.9, rest of the tick 0.7 |
| 5 Days, 32-bit | 7.1 | sprites 1.7, rest of scene set-up 0.9, rest of the tick 0.9, background 0.6, object pictures 0.6 |
| The Notes, 8-bit | 6.7 | rest of the tick 1.0, rest of scene set-up 0.9, scripts 0.9, sprites 0.6, enlarge or copy 0.6 |
| 7 Days, 16-bit | 6.3 | scripts 1.1, rest of the tick 1.0, rest of scene set-up 0.9, sprites 0.5, background 0.5 |
| 5 Days, 16-bit | 6.2 | sprites 1.2, rest of the tick 0.9, rest of scene set-up 0.9, background 0.5, object pictures 0.5 |

A tick is about 24 ms, so all but Shards are done with a frame in less than half of it and wait. They reach full speed on this
machine; there the player waits at room changes and at the start, not in play.

**AGS Quest's room changes** take 2.4 to 4.6 s each without the test's own screenshots (eight in the run, about 29 s of 135). In its 22
long ticks (44.9 s): fade steps 16.0 s, loading or leaving a room 8.0 s, DOS 4.3 s, push to the card 3.7 s, scripts 3.2 s.
Another 5.4 s is **our own test overlay** taking three screenshots (AutoPilot.asc; ags 0158's comment says so). Two of them fall into
room changes and make those 6.2 and 6.1 s. No player waits for them. The first version of this page took them for the game's own.

**Shards' start:** 87% of the 64 s sampled in 32-bit and 61% of 13 s in 16-bit is outside our code. With EMM386 most of that is the
memory host swapping to disk (slot 1: 60 s with EMM386, 16 s without). The first frame waits another 21 s and 4 s for the same reason.

## What I would do, in this order

1. **Fade step:** about 2 s per room change in AGS Quest, and the largest job in the start of 7 Days. A cheaper step only; the
   look and the number of steps stay.
2. **Shards, 1x instead of 2x** (measured: 26% and 41% less per frame) and its blended sprites (about 40 ms a frame in 16-bit).
3. **Scripts (Maniac Mansion Deluxe):** 43% of its work, over half of that in the interpreter loop itself. It matters on slower machines.

## Limits

- **The sampler costs little in play** (Shards 465 and 456 ms, 238 and 233; the others the same) **but a lot at Shards' start**
  (94 s against 64, 25 against 16), because its buffer takes memory that Shards needs. Its start figures are shares, not times.
- **About the first 7 s of every start are not sampled:** the sampler begins after the engine has set itself up. 5 Days starts in
  7.3 s and only 0.9 s of it is in the graph.
- "DOS and memory host" is one block: the sampler can't look inside DOS, the BIOS or the DPMI host.
- Shards' play figures rest on few frames (8 in 32-bit, 15 in 16-bit), so read them to about 5%.
- This is the measuring build. Its own clock reads are 3 to 5% of the work in the light scenes; players' build has 9 such calls in
  the main tick, this one 35.
