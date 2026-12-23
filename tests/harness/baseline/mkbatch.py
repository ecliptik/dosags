#!/usr/bin/env python3
"""PLAN-PERF section 2: write BASE.BAT, the unattended all-games speed batch, and list the files it needs.

mkbatch.py OUTDIR [--dir DOSDIR] [--quick]
  --dir    where it runs (default C:\\AGSBASE, a fresh directory; the rehearsal uses C:\\). The engine needs a full path.
  --quick  a tenth of the ticks, to check the mechanism only
  --prof HZ  for the profiling exe (docs/lab/flame): tags P1* run with the stack sampler, P2* without it (its cost);
             each P1 cell leaves its samples in <TAG>.STK. Shards runs fewer ticks, to fit the sample buffer.

Every scene runs twice, in the order 1..n then n..1. No host input: saved games and the engine's own clicks
(DOSAGS_TICKCLICKS). RUNNING.TXT names the cell in progress; each cell leaves <TAG>.LOG (RUNMANIFEST) and <TAG>.OUT
(stdout), so a hang costs that cell only: reboot and run "BASE <label>" to go on (labels are in CELLS.TXT).
  --only KEY,KEY --name NAME --letter L   a one-pass batch of those scenes: NAME.BAT, tags L1*, CELLS list NAME.LST
  --runs FILE --name NAME   exactly the runs in FILE, in order, one a line:  TAG KEY [EXE=X.EXE] [CFG=X.CFG] [TICKS=N] [VAR=[VALUE]]...
  --log all   the engine's full log in <TAG>.OUT (DOSAGS_PRESENT_VERIFY reports there); default info, as players have it
             (KEY = the scene; VAR= clears a variable the scene sets). For old/new comparisons.
"""
import os, shutil, sys

H = os.path.expanduser('~/git/dosags/tests/harness')
G, P = H + '/games', H + '/presentation'
WS = os.path.expanduser('~/git/dosags/build/ws')
out = sys.argv[1]
quick = '--quick' in sys.argv
DIR = sys.argv[sys.argv.index('--dir') + 1] if '--dir' in sys.argv else 'C:\\AGSBASE'
prof = int(sys.argv[sys.argv.index('--prof') + 1]) if '--prof' in sys.argv else 0
os.makedirs(out, exist_ok=True)

CFG = {  # DOS name: source
    'C512.CFG': P + '/trilbysnotes/ACSETUP-ON-512X384-ROUND.CFG',
    'CFULL.CFG': WS + '/roundRV/S32P-ACSETUP-ON.CFG',
    'CAQ.CFG': G + '/5days/ACSETUP-ON.CFG',
    'COFF.CFG': G + '/shards/ACSETUP-OFF.CFG',
    'C512OFF.CFG': H + '/baseline/C512OFF.CFG',        # COFF plus 512x384 round: a 320-wide game at normal size
}
FILES = {
    '5DAYS.AGS': G + '/5days/5DAYS.ags', '7DAYS.AGS': G + '/7days/7DAYS.ags', 'NOTES.AGS': G + '/trilbysnotes/NOTES.ags',
    'MANIAC.AGS': G + '/mmd/MANIAC.ags', 'MMD.VOX': G + '/mmd/SPEECH.VOX',
    'AGSQUEST.AGS': G + '/agsquest/AGSQuest.ags', 'SHARDS.AGS': G + '/shards/SHARDS.ags',
    'OPL3BANK.DAT': os.path.expanduser('~/git/dosags/.sdl-dos-ports/shared/audio/opl3bank.dat'),  # FM instruments
    'AGSSAVE.007': WS + '/roundRT/AGSSAVE.007', 'AGSSAVE.071': WS + '/roundP9/AGSSAVE.071',
}
# key, game, cfg, first tick, ticks, clicks (first,period,count) or None, extra env, extra args
CELLS = [
    ('SH16', 'SHARDS.AGS', 'COFF.CFG', 0, 300, None, {'DOSAGS_FORCE_COLOR_DEPTH': '16'}, ''),
    ('SH32', 'SHARDS.AGS', 'COFF.CFG', 0, 300, None, {}, ''),
    ('MMDP', 'MANIAC.AGS', 'C512.CFG', 5436, 5000, (5556, 80, 60), {}, '--loadsavedgame 7'),
    ('MMDC', 'MANIAC.AGS', 'C512.CFG', 0, 2000, None, {}, ''),
    ('AQ', 'AGSQUEST.AGS', 'CAQ.CFG', 0, None, None, {}, ''),          # the AutoPilot ends the run itself
    ('TN8', 'NOTES.AGS', 'C512.CFG', 0, 5000, (200, 80, 59), {'DOSAGS_MSGSKIP': '1'}, '--startr 35'),
    ('5D16', '5DAYS.AGS', 'C512.CFG', 0, 5000, (200, 80, 59), {}, '--startr 3'),
    ('5D32', '5DAYS.AGS', 'CFULL.CFG', 0, 5000, (200, 80, 59),
     {'DOSAGS_FORCE_COLOR_DEPTH': '32', 'DOSAGS_MAX_SCALE': '1', 'SDL_DOS_PACK24': '1'}, '--startr 3'),
    ('7D16', '7DAYS.AGS', 'C512.CFG', 7150, 5000, (7263, 80, 60), {}, '--loadsavedgame 71'),
]
EXTRA = [  # for --runs only, not part of the nine-scene baseline: Shards in a room (the title is unusually heavy)
    ('SR16', 'SHARDS.AGS', 'COFF.CFG', 0, 400, None, {'DOSAGS_FORCE_COLOR_DEPTH': '16', 'DOSAGS_MSGSKIP': '1'}, '--startr 6'),
    ('SR32', 'SHARDS.AGS', 'COFF.CFG', 0, 400, None, {'DOSAGS_MSGSKIP': '1'}, '--startr 6'),
    ('TB8', 'NOTES.AGS', 'C512.CFG', 0, 1500, None, {'DOSAGS_MSGSKIP': '1'}, '--startr 10'),   # 8-bit in a bright room (ags 0401)
    # through New Game, the way a player enters it (ags 0399); room 6 started directly stays covered in black
    ('SN16', 'SHARDS.AGS', 'COFF.CFG', 0, 3000, None, {'DOSAGS_FORCE_COLOR_DEPTH': '16', 'DOSAGS_MSGSKIP': '1', 'DOSAGS_TICKCLICKS': '150,30,2,160,119'}, ''),
    ('SN32', 'SHARDS.AGS', 'COFF.CFG', 0, 3000, None, {'DOSAGS_MSGSKIP': '1', 'DOSAGS_TICKCLICKS': '150,30,2,160,119'}, ''),
]
if prof:
    CELLS = [c[:4] + ({'SH16': 100, 'SH32': 60}.get(c[0], c[4]),) + c[5:] for c in CELLS]
    CELLS.sort(key=lambda c: ['SH32', 'SH16', 'AQ', 'MMDP', 'TN8', '5D32', '5D16', 'MMDC', '7D16'].index(c[0]))  # slowest first
    # the sampler's buffer is 4 MB (125 s at 512 Hz); AGS Quest runs longer
    CELLS = [c[:6] + ({**c[6], 'DOSAGS_STACKPROF_MB': '7'} if c[0] == 'AQ' else c[6],) + c[7:] for c in CELLS]
RUNS = []
if '--runs' in sys.argv:
    by = {c[0]: c for c in CELLS + EXTRA}
    for l in open(sys.argv[sys.argv.index('--runs') + 1]):
        w = l.split('#')[0].split()
        if not w:
            continue
        tag, c, kv = w[0], list(by[w[1]]), dict(x.split('=', 1) for x in w[2:])
        assert len(tag) <= 8 and tag not in [r[0] for r in RUNS], 'tag: ' + tag
        exe, c[2], c[4] = kv.pop('EXE', 'AGS.EXE'), kv.pop('CFG', c[2]), int(kv.pop('TICKS', c[4] or 0)) or None
        assert c[2] in CFG, c[2]
        c[6] = {**c[6], **kv}
        RUNS.append((tag, exe, tuple(c)))
VARS = sorted({'DOSAGS_STACKPROF', 'DOSAGS_STACKPROF_MB', 'DOSAGS_TAS_AUTO_EXIT_TICK', 'DOSAGS_TICKCLICKS'} | {k for c in CELLS + [r[2] for r in RUNS] for k in c[6]})

b = ['@ECHO OFF', 'IF NOT EXIST LOGS\\NUL MD LOGS', 'SET DOSAGS_FIXED_TIMESTEP=1',
     'SET SDL_DOS_ALLOW_DIRECT_FRAMEBUFFER=1', 'ECHO %BLASTER% > BLASTER.TXT', 'MEM /C > MEM.TXT', 'DIR > DIR.TXT', 'ECHO.|DATE > DATE.TXT', 'IF NOT "%1"=="" GOTO %1']
listing = []
runs = [(1, c) for c in CELLS] + [(2, c) for c in reversed(CELLS)]
opt = lambda o, d: sys.argv[sys.argv.index(o) + 1] if o in sys.argv else d
only = opt('--only', '').split(',') if '--only' in sys.argv else None
letter, batname = opt('--letter', 'P' if prof else 'B'), opt('--name', 'PROF' if prof else 'BASE')
if only:
    runs = [(1, c) for k in only for c in CELLS if c[0] == k]
runs = [(rep, c, '%s%d%s' % (letter, rep, c[0]), 'AGSP.EXE' if prof else 'AGS.EXE') for rep, c in runs]
if RUNS:
    runs = [(1, c, tag, exe) for tag, exe, c in RUNS]
for i, (rep, (key, game, cfg, first, ticks, clicks, env, args), tag, exe) in enumerate(runs, 1):
    label = 'C%02d' % i
    listing.append('%s %s %s' % (label, tag, game))
    b += [':' + label, 'ECHO %s %s > RUNNING.TXT' % (label, tag), 'ECHO %s %s' % (label, tag)]
    b += ['SET %s=' % v for v in VARS]
    if ticks:
        b.append('SET DOSAGS_TAS_AUTO_EXIT_TICK=%d' % (first + (max(ticks // 10, min(ticks, 100)) if quick else ticks)))
    if clicks:
        b.append('SET DOSAGS_TICKCLICKS=%d,%d,%d' % clicks)
    b += ['SET %s=%s' % kv for kv in sorted(env.items()) if kv[1]]
    if prof and rep == 1:
        b.append('SET DOSAGS_STACKPROF=%d' % prof)
    b += ['SET DOSAGS_LOG_TAG=' + tag, 'SET DOS_PORT_LOG_TAG=' + tag, 'COPY %s ACSETUP.CFG > NUL' % cfg]
    # every game would load MMD's SPEECH.VOX, so it has that name only while MMD runs
    b.append('IF EXIST MMD.VOX REN MMD.VOX SPEECH.VOX' if game == 'MANIAC.AGS' else 'IF EXIST SPEECH.VOX REN SPEECH.VOX MMD.VOX')
    # Shards' menu lists the saved games it finds, and its script fails on those of other games: hide them for SN*
    if any(c[1][0].startswith('SN') for c in runs):
        x, y = ('AGSSAVE', 'AGSHIDE') if key.startswith('SN') else ('AGSHIDE', 'AGSSAVE')
        b += ['IF EXIST %s.%s REN %s.%s %s.%s' % (x, n, x, n, y, n) for n in ('007', '071')]
    if key.startswith('SN'):   # its first run leaves these, and the next New Game then goes another way
        b += ['IF EXIST AGSSAVE.%s DEL AGSSAVE.%s' % (n, n) for n in ('100', '999')] + ['IF EXIST SAVEDATA\\SV%s DEL SAVEDATA\\SV%s' % (n, n) for n in ('X_100', 'TIME_1', 'DATE_1')]
    if key == 'AQ':
        b.append('IF EXIST AUTOPLT.LOG DEL AUTOPLT.LOG')
    if RUNS:
        b.append('IF EXIST %s.LOG DEL %s.LOG' % (tag, tag))      # the engine appends to it
        b.append('SET > %s.ENV' % tag)      # what this run was really given; not every switch is in the log
    b.append(('%s %s --test --log-stdout=+mgs:%s --user-data-dir %s %s' % (exe, game, opt('--log', 'info'), DIR, args)).strip() + ' > %s.OUT' % tag)
    if prof and rep == 1:
        b.append('IF EXIST STACKS.BIN REN STACKS.BIN %s.STK' % tag)
    if key == 'AQ':
        b.append('IF EXIST AUTOPLT.LOG COPY AUTOPLT.LOG %s.AP > NUL' % tag)
b += ['MEM /C > MEM2.TXT', 'ECHO.|DATE > DATE2.TXT']
b += ['ECHO ALL DONE > RUNNING.TXT', 'ECHO BASELINE BATCH DONE', 'IF EXIST C:\\VGACAP\\MODE12.COM C:\\VGACAP\\MODE12',
      'IF EXIST C:\\DRIVERS\\CELLDONE.COM C:\\DRIVERS\\CELLDONE.COM', '']
long = [l for l in b if len(l) > 126]
assert not long, 'over the DOS command line limit: %s' % long
open(out + '/%s.BAT' % batname, 'w', newline='').write('\r\n'.join(b))
open(out + ('/%s.LST' % batname if only or RUNS else '/CELLS.TXT'), 'w', newline='').write('\r\n'.join(listing) + '\r\n')
size = 0
for name, src in {**CFG, **FILES}.items():
    dst = os.path.join(out, name)
    if os.path.lexists(dst):
        os.remove(dst)
    shutil.copyfile(src, dst)
    size += os.path.getsize(dst)
print('%d cells; %d data files, %.1f MB (without AGS.EXE and CWSDPMI.EXE)' % (len(runs), len(CFG) + len(FILES), size / 1e6))
