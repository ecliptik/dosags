#!/usr/bin/env python3
"""mkreport.py DIR -- the baseline's markdown table (one row per scene, both runs) from the program's own logs."""
import re, sys
O = sys.argv[1] + '/'
N = {'SH16': 'Shards title, 16-bit', 'SH32': 'Shards title, 32-bit', 'MMDP': 'Maniac Mansion Deluxe, in play',
     'MMDC': 'MMD, character select', 'AQ': 'AGS Quest AutoPilot, whole run', 'TN8': "Trilby's Notes, room 35",
     '5D16': '5 Days, room 3, 16-bit', '5D32': '5 Days, room 3, 32-bit', '7D16': '7 Days, saved game'}
print('| Scene | Frames shown % | Ticks per s, whole run | fps_p50 | Slowest 1% ms | Longest gap ms | Start-up s | Room change, median ms |')
print('|---|---|---|---|---|---|---|---|')
for k, n in N.items():
    a = []
    for r in '12':
        s = open(O + 'B%s%s.LOG' % (r, k)).read()
        g = lambda p: re.search(p, s).group(1)
        t, sk = int(g(r'tick_rate_steady=\S+ ticks=(\d+)')), int(g(r'frames_skipped=(\d+)'))
        m = re.search(r'present_gaps scope=play n=\d+ p50_ms=\S+ p95_ms=\S+ p99_ms=(\S+) p999_ms=\S+ max_ms=(\S+)', s)
        room = re.search(r'kind=room n=[1-9]\d* p50_ms=(\d+)', s)
        a.append(('%.2f' % (100 * (1 - sk / t)), '%.1f' % (1000 * t / int(g(r'loop_ms=(\d+)'))), g(r'fps_p50=(\S+)'), m[1], m[2],
                  '%.1f' % (int(g(r'kind=boot n=1 p50_ms=(\d+)')) / 1000), room[1] if room else '-'))
    print('| %s | %s |' % (n, ' | '.join(' / '.join(x) if x[0] != x[1] else x[0] for x in zip(*a))))
