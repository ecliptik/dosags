# Speed baseline on the Gateway, 2026-12-21

Regression passed 2026-12-22 on the instrumented build e27219eb1855; these figures are from the release build
59fd49f9d1ec, same source. Fixed timestep was 1 in this batch and in the regression runs, except two picture runs set to
0 on purpose. Reports (local): build/ratchet/20261222T070221Z/ratchet-report.txt (behaviour) and
build/ratchet/20261222T081717Z/ratchet-report.txt (sizes, at the new limits).

Pentium OverDrive 83, Mach64, Sound Blaster settings A220 I7 D3 P330 T3, 48 MB. Release build 59fd49f9d1ec (stamp
bd5e371ad369, ags patches to 0388). One power-on session, one unattended batch of 2,062 s, no host input, order 1..9
then 9..1. Rules and scenes: PLAN-PERF.md section 2. 18 of 18 runs valid; no pair more than 0.05 points apart, so no
reruns. Date, free XMS (43,556 KB), BIOS memory bytes and clock battery bit were good before and unchanged after.

Two figures = the first and second run where they differ. The engine aims for 40 ticks and 40 frames a second.

| Scene | Frames shown % | Ticks per s, whole run | fps_p50 | Slowest 1% ms | Longest gap ms | Start-up s | Room change, median ms |
|---|---|---|---|---|---|---|---|
| Shards title, 16-bit | 16.39 | 12.7 / 12.6 | 3.25 | 668 | 668 | 15.5 / 15.6 | - |
| Shards title, 32-bit | 16.39 | 3.6 / 3.7 | 1.67 | 946 / 942 | 946 / 942 | 60.3 / 59.9 | - |
| Maniac Mansion Deluxe, in play | 99.88 | 39.7 | 40.00 | 32 / 31 | 47 | 10.6 / 11.3 | - |
| MMD, character select | 99.75 | 39.7 | 40.00 / 40.04 | 25 | 26 / 25 | 9.6 / 9.8 | - |
| AGS Quest AutoPilot, whole run | 98.40 / 98.43 | 26.9 / 27.0 | 40.00 | 38 | 2491 / 2324 | 5.0 | 3592 / 3597 |
| Trilby's Notes, room 35 | 99.70 | 39.9 | 40.00 | 27 | 586 / 587 | 4.5 / 4.7 | - |
| 5 Days, room 3, 16-bit | 99.62 / 99.60 | 39.9 | 40.00 | 29 | 226 | 5.5 | - |
| 5 Days, room 3, 32-bit | 99.58 / 99.54 | 39.9 | 40.00 | 30 | 277 / 226 | 6.0 / 5.8 | - |
| 7 Days, saved game | 99.88 | 39.9 | 40.00 | 27 / 28 | 140 / 139 | 6.0 | - |

## What it says

- **Six of the nine scenes run at full speed** once started: MMD (both), Trilby's Notes, 5 Days (both), 7 Days. What is
  left there is a few long gaps of up to 0.6 s, and start-up.
- **Shards is far too slow:** one drawn frame takes 308 ms in 16-bit and 599 ms in 32-bit (3.25 and 1.67 a second).
  Once the title animates, the game runs at 19.5 and 10.0 ticks a second, about half and a quarter of normal speed (the
  table's 12.7 and 3.6 include loading). It takes 15 s and 60 s to start.
- **Shards' before/after figures are ms per drawn frame and start-up time,** not frames shown %: 16.39% is the engine's
  limit of 5 skipped ticks per drawn frame, so it cannot show a gain until Shards is much faster.
- **To check first in 32-bit Shards: swapping.** Two stalls, 34.0 s and 18.5 s, make up most of its start; 16-bit has one
  of 7.4 s. Its log's memory_min_free_kb (62,484) counts swap space, so it does not say whether the 48 MB ran out.
- **AGS Quest** plays at full speed between room changes; the changes take 2.4 to 6.4 s each.
- `tick_rate_steady` is not in the table: it leaves out stalled ticks, which in Shards are the ones that matter.
- MMD in play is a quiet scene (room 1, clicking verbs). It is not MS3's walk, and says nothing about MS3's 99% bar.
