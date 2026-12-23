#!/usr/bin/env python3
"""Read the Shards EMM386 / 1x / fine-timing cells: readem.py DIR EXPECTED TAG...
EXPECTED: TAGPREFIX=stamp[,TAGPREFIX=stamp...], the longest matching prefix wins. One row a cell, from the program's own
log. VALID = exit 0, the right stamp, 295-305 ticks. frame_ms is the median gap between drawn frames in play."""
import os, re, sys

d, exp, tags = sys.argv[1], dict(x.split('=') for x in sys.argv[2].split(',')), sys.argv[3:]
print('%-8s %-8s %5s %8s %8s %8s %7s | %8s %8s %8s %8s | %s' % ('cell', 'state', 'ticks', 'frame_ms', 'p95_ms', 'start_ms',
      'drawn', 'total_KB', 'start_KB', 'min_KB', 'swap_KB', 'notes'))
for tag in tags:
    p = os.path.join(d, tag + '.LOG')
    log = open(p, errors='replace').read().replace('\r', '') if os.path.exists(p) else ''
    def g(pat):
        m = re.search(pat, log, re.M)
        return m.group(1) if m else None
    notes = []
    want = exp[max((k for k in exp if tag.startswith(k)), key=len)]
    ticks = g(r'^DOS-PORT tick_rate_steady=\S+ ticks=(\d+)')
    if not log: notes.append('NO LOG')
    if log and g(r'^binary_sha12=(\w+)') != want: notes.append('stamp %s' % g(r'^binary_sha12=(\w+)'))
    if log and g(r'^exit_code=(-?\d+)') != '0': notes.append('exit %s' % g(r'^exit_code=(-?\d+)'))
    if log and not 295 <= int(ticks or 0) <= 305: notes.append('ticks %s' % ticks)
    state = 'INVALID' if notes else 'VALID'
    m = dict(re.findall(r'(\w+)=(-?\d+)', (re.search(r'^DOS-PORT memory_phys (.*)$', log, re.M) or [None, ''])[1] or ''))
    cu, ce = m.get('c_free_start_kb'), m.get('c_free_exit_kb')
    swap = int(cu) - int(ce) if cu and ce else None
    gap = re.search(r'present_gaps scope=play n=(\d+) p50_ms=(\S+) p95_ms=(\S+)', log)
    notes.append('unscaled=%s' % g(r'blit_path .*unscaled=(\d+)'))
    print('%-8s %-8s %5s %8s %8s %8s %7s | %8s %8s %8s %8s | %s' % (tag, state, ticks or '-', gap[2] if gap else '-',
          gap[3] if gap else '-', g(r'journey kind=boot room=\d+ t_ms=\d+ ms=(\d+)') or '-', g(r'render_passes=(\d+)') or '-',
          m.get('total_kb', '-'), m.get('start_free_kb', '-'), m.get('min_free_kb', '-'), '-' if swap is None else swap, '; '.join(notes)))
