#!/usr/bin/env python3
"""Read the all-games batch: readbatch.py DIR STAMP [NAME]  (DIR holds <TAG>.LOG and <TAG>.OUT; STAMP = binary_sha12,
or AGS.EXE=STAMP,AGSI.EXE=STAMP for a batch with several programs).

One row per cell, from the program's own log. A cell is VALID only with exit 0, the right stamp and the expected tick
count; a pair whose displayed % differs by more than 1 point is marked RERUN, never averaged (PLAN-PERF section 2)."""
import os, re, sys

d, stamps = sys.argv[1:3]
stamps = dict(x.split('=') for x in stamps.split(',')) if '=' in stamps else stamps
name = sys.argv[3] if len(sys.argv) > 3 else 'BASE'      # a one-pass batch: its NAME
cells = [l.split() for l in open(os.path.join(d, 'CELLS.TXT' if name in ('BASE', 'PROF') else name + '.LST')).read().split('\n') if l.strip()]
bat = open(os.path.join(d, name + '.BAT'), newline='').read()
rows = {}
print('%-7s %-9s %6s %7s %7s %6s | %5s %5s %6s | %6s %7s | %s' % ('cell', 'state', 'ticks', 'shown%', 'steady', 'fps50',
      'p99ms', 'p999', 'max', 'stalls', 'room_ms', 'notes'))
for label, tag, game in cells:
    def rd(ext):
        p = os.path.join(d, tag + ext)
        return open(p, errors='replace').read().replace('\r', '') if os.path.exists(p) else ''
    log, out = rd('.LOG'), rd('.OUT')
    # the engine appends: a tag used before leaves its old run in front, so read the last one only
    if '[RUNMANIFEST-BEGIN]' in log: log = '[RUNMANIFEST-BEGIN]' + log.rsplit('[RUNMANIFEST-BEGIN]', 1)[1]
    def g(pat, conv=str, src=log):
        m = re.search(pat, src, re.M)
        return conv(m.group(1)) if m else None
    block = bat.split(':' + label + '\r\n', 1)[-1].split('\r\n:C', 1)[0].replace('\r', '')
    stamp = stamps[re.search(r'^(\w+\.EXE) \w+\.AGS ', block, re.M).group(1)] if isinstance(stamps, dict) else stamps
    want = re.findall(r'AUTO_EXIT_TICK=(\d+)', block)
    ticks, skipped = g(r'tick_rate_steady=\S+ ticks=(\d+)', int), g(r'frames_skipped=(\d+)', int)
    notes, ok = [], True
    if not log:
        ok = False; notes.append('no log')
    if log and g(r'binary_sha12=(\w+)') != stamp:
        ok = False; notes.append('stamp %s' % g(r'binary_sha12=(\w+)'))
    if log and g(r'exit_code=(-?\d+)') != '0':
        ok = False; notes.append('exit %s' % g(r'exit_code=(-?\d+)'))
    if log and not ticks:
        ok = False; notes.append('no ticks')
    if want and ticks:
        span = int(want[0]) - {'MMDP': 5436, '7D16': 7150}.get(tag[2:], 0)
        if ticks < 0.98 * span:
            ok = False; notes.append('ticks %d of %d' % (ticks, span))
    if re.search(r'script error|null pointer|in \"[^\"]*\", line', out, re.I):
        notes.append('SCRIPT ERROR in .OUT')
    shown = 100.0 * (1 - skipped / ticks) if ticks and skipped is not None else None
    gap = re.search(r'present_gaps scope=play n=\d+ p50_ms=\S+ p95_ms=\S+ p99_ms=(\S+) p999_ms=(\S+) max_ms=(\S+)', log)
    p99, p999, mx = gap.groups() if gap else ('-', '-', '-')
    if log and not gap:
        ok = False; notes.append('no present_gaps')
    rooms = sorted(set(re.findall(r'journey kind=\w+ room=(\d+)', log)), key=int)
    notes.append('rooms ' + ','.join(rooms))
    mode = re.search(r'Graphics mode set: ([^\n]*)', out)
    notes.append(mode.group(1)[:24] if mode else 'no mode line')
    f = lambda v, s='%.2f': '-' if v is None else s % v
    print('%-7s %-9s %6s %7s %7s %6s | %5s %5s %6s | %6s %7s | %s' % (tag, 'VALID' if ok else 'INVALID',
          ticks if ticks is not None else '-', f(shown), g(r'tick_rate_steady=(\S+)') or '-', g(r'fps_p50=(\S+)') or '-',
          p99, p999, mx, g(r'stall_ms=(\d+)') or '-', g(r'journey_summary kind=room n=[1-9]\d* p50_ms=(\d+)') or '-', '; '.join(notes)))
    rows.setdefault(tag[2:], []).append((ok, shown))
for k, v in rows.items():
    if len(v) == 2 and all(x[0] and x[1] is not None for x in v) and abs(v[0][1] - v[1][1]) > 1.0:
        print('RERUN %s: the pair differs by %.2f points' % (k, abs(v[0][1] - v[1][1])))
