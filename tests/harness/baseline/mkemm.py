#!/usr/bin/env python3
"""PLAN-PERF section 7: Shards with and without EMM386, three batches, one per boot (normal, NOEMM, normal).

mkemm.py OUTDIR EXE [--dir DOSDIR]   EXE = the DOS name of the one exe used in every cell
EMA.BAT (normal): EA1; EMB.BAT (NOEMM): EB1 EB2; EMC.BAT (normal): EA2. 32-bit cells come first (tag + SH32), the 16-bit
ones after them (tag + SH16). Same cell as the baseline: 300 ticks, no input. Each batch leaves its own MEM and DATE.
"""
import os, sys
out, exe = sys.argv[1], sys.argv[2]
DIR = sys.argv[sys.argv.index('--dir') + 1] if '--dir' in sys.argv else 'C:\\AGSBASE'
os.makedirs(out, exist_ok=True)
for name, reps in (('EMA', ['EA1']), ('EMB', ['EB1', 'EB2']), ('EMC', ['EA2'])):
    b = ['@ECHO OFF', 'SET DOSAGS_FIXED_TIMESTEP=1', 'SET SDL_DOS_ALLOW_DIRECT_FRAMEBUFFER=1', 'SET DOSAGS_STACKPROF=',
         'SET DOSAGS_TICKCLICKS=', 'SET DOSAGS_TAS_AUTO_EXIT_TICK=300', 'MEM /C > %s.MEM' % name,
         'ECHO.|DATE > %s.DAT' % name, 'DIR C:\\ > %s.DIR' % name, 'IF EXIST SPEECH.VOX REN SPEECH.VOX MMD.VOX',
         'COPY COFF.CFG ACSETUP.CFG > NUL']
    for depth in ('32', '16'):
        for r in reps:
            tag = r + 'SH' + depth
            b += ['ECHO %s > RUNNING.TXT' % tag, 'ECHO %s' % tag,
                  'SET DOSAGS_FORCE_COLOR_DEPTH=' + ('16' if depth == '16' else ''),
                  'SET DOSAGS_LOG_TAG=' + tag, 'SET DOS_PORT_LOG_TAG=' + tag,
                  '%s SHARDS.AGS --test --log-stdout=+mgs:info --user-data-dir %s > %s.OUT' % (exe, DIR, tag)]
    b += ['DIR C:\\ > %s2.DIR' % name, 'ECHO ALL DONE > RUNNING.TXT', 'ECHO %s DONE' % name,
          'IF EXIST C:\\DRIVERS\\CELLDONE.COM C:\\DRIVERS\\CELLDONE.COM', '']
    assert all(len(l) <= 126 for l in b)
    open('%s/%s.BAT' % (out, name), 'w', newline='').write('\r\n'.join(b))

# lab 01MAEFBVVM, tests a to c. EX.BAT (normal boot, straight after EMC): a = 1x, 16- and 32-bit, the same exe; b = the
# instrumented exe (AGS.EXE on the card for tonight) with fine timing, 16-bit at 2x. EXC.BAT (NOEMM): c = the sprite cache.
def cell(tag, exe, depth, env=(), cfg='COFF.CFG'):
    return ['COPY %s ACSETUP.CFG > NUL' % cfg, 'ECHO %s > RUNNING.TXT' % tag, 'ECHO %s' % tag,
            'SET DOSAGS_MAX_SCALE=', 'SET DOSAGS_TICKSTATS_FINE=', 'SET DOSAGS_FORCE_COLOR_DEPTH=' + ('16' if depth == 16 else ''),
            *['SET ' + e for e in env], 'SET DOSAGS_LOG_TAG=' + tag, 'SET DOS_PORT_LOG_TAG=' + tag,
            '%s SHARDS.AGS --test --log-stdout=+mgs:info --user-data-dir %s > %s.OUT' % (exe, DIR, tag)]
base = open(os.path.expanduser('~/git/dosags/tests/harness/games/shards/ACSETUP-OFF.CFG')).read().replace('\r', '')
assert base.count('[misc]\n') == 1
for name, cells in (
        ('EX', cell('XA1SH16', exe, 16, ['DOSAGS_MAX_SCALE=1']) + cell('XA1SH32', exe, 32, ['DOSAGS_MAX_SCALE=1'])
         + cell('XB1SH16', 'AGS.EXE', 16, ['DOSAGS_TICKSTATS_FINE=1'])),
        ('EXC', cell('XC1SH32', exe, 32, cfg='CCACHE.CFG'))):
    b = ['@ECHO OFF', 'SET DOSAGS_FIXED_TIMESTEP=1', 'SET SDL_DOS_ALLOW_DIRECT_FRAMEBUFFER=1', 'SET DOSAGS_STACKPROF=',
         'SET DOSAGS_TICKCLICKS=', 'SET DOSAGS_TAS_AUTO_EXIT_TICK=300', 'MEM /C > %s.MEM' % name] + cells
    b += ['ECHO ALL DONE > RUNNING.TXT', 'ECHO %s DONE' % name, 'IF EXIST C:\\DRIVERS\\CELLDONE.COM C:\\DRIVERS\\CELLDONE.COM', '']
    assert all(len(l) <= 126 for l in b)
    open('%s/%s.BAT' % (out, name), 'w', newline='').write('\r\n'.join(b))
open(out + '/CCACHE.CFG', 'w', newline='').write(base.replace('[misc]\n', '[misc]\ncachemax=16384\n').replace('\n', '\r\n'))

# ags 0389 (room objects reuse their finished image), one exe with DOSAGS_OBJ_REUSE=0 (B) against 1 (A): OBJ.BAT, normal boot,
# B A A B at each depth at 2x, then one A cell a depth at 1x
b = ['@ECHO OFF', 'SET DOSAGS_FIXED_TIMESTEP=1', 'SET SDL_DOS_ALLOW_DIRECT_FRAMEBUFFER=1', 'SET DOSAGS_STACKPROF=',
     'SET DOSAGS_TICKCLICKS=', 'SET DOSAGS_TAS_AUTO_EXIT_TICK=300', 'MEM /C > OBJ.MEM']
for d in (16, 32):
    for tag, on in (('OB1', 0), ('OA1', 1), ('OA2', 1), ('OB2', 0)):
        b += cell('%sSH%d' % (tag, d), 'AGSO.EXE', d, ['DOSAGS_OBJ_REUSE=%d' % on])
for d in (16, 32):
    b += cell('OX1SH%d' % d, 'AGSO.EXE', d, ['DOSAGS_OBJ_REUSE=1', 'DOSAGS_MAX_SCALE=1'])
b += ['ECHO ALL DONE > RUNNING.TXT', 'ECHO OBJ DONE', 'IF EXIST C:\\DRIVERS\\CELLDONE.COM C:\\DRIVERS\\CELLDONE.COM', '']
assert all(len(l) <= 126 for l in b)
open(out + '/OBJ.BAT', 'w', newline='').write('\r\n'.join(b))
