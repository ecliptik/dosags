# dosags

Adventure Game Studio (AGS), a general-purpose adventure-game engine, ported to MS-DOS. This repo owns the engine
(`vendor/ags/` pinned by SHA, `patches/ags/`) and anything specific to it; the generic SDL3-DOS layer, build
fragments, DOSBox-X/probe tooling and porting docs live in the sdl-dos-ports hub, a git subtree at `.sdl-dos-ports/`.

- Read `.sdl-dos-ports/CLAUDE.md` and `.sdl-dos-ports/docs/` before a platform-layer decision; work that belongs in
  `shared/` goes to the hub, then `git subtree pull --prefix=.sdl-dos-ports <hub-remote> main --squash` here.
- `.sdl-dos-ports/` is read-only from here: change it only through the hub.

## DJGPP / DOS hard constraints

- Binary `fopen` mode for anything not text; 32-bit `size_t` only; an adequate `stubedit` stack; no shared libraries.
- No SIMD unless gated like `shared/build/sdl3-dos.mk`'s `NOSIMD_FLAGS`.
- ASCII-only source files: no smart quotes, em-dashes or other non-ASCII characters.

## Workflow

1. Port in narrow, buildable slices (compile, video, input, filesystem, audio, gameplay, optimization), never one giant patch.
2. Build and check under DOSBox-X after every meaningful change, because a host build is not a DOS build.
3. Read the pinned AGS revision before proposing a patch; never guess upstream code.
4. Keep upstream source pristine: changes go in `patches/ags/` (`.sdl-dos-ports/docs/patch-conventions.md`).
5. Measure fps with `runmanifest_emit()` (`shared/include/runmanifest.h`), never an engine's own fps code, because that
   code may be the bug (`shared/skills/dos-hardware-validation/references/runmanifest-log.md`).
6. Optimize only against numbers; add instrumentation only for a specific question (`docs/timing.md`, `optimization.md`).
7. Real hardware via vcctrl is authoritative for performance and compatibility; DOSBox-X/86Box are automation gates.

## Waiting on background work

Wait with `tools/waitfor.sh --timeout SECS --pid PID|--pidfile F [--file F --grep PAT]`, never a bare `until`/`while`
loop, and never `pgrep -f '<pattern>'` (it matches the waiting shell itself and never ends). Record the PID at start,
one waiter per job, and stop every background task you started before handing back.

## Never

- Never contribute upstream (AGS, SDL or any vendored project: no PRs, issues or bug reports); see the hub's CLAUDE.md.
- Never commit private names, addresses, home paths, session links or secrets: dosags is public (the pre-push
  leakcheck enforces it).
- Never guess the license: read AGS's LICENSE at the pin, record it in the hub's `ports.yaml` and `LICENSE-REVIEW.md`,
  and keep that file current before any release packaging.
- Never commit commercial or copyrighted game data, proprietary fonts, or music that needs separate permission.
