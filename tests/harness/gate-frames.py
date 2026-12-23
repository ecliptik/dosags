#!/usr/bin/env python3
"""gate-frames.py OUT EXE -- is every composited frame the same with the speed patches on as with them off?

Runs the baseline scenes (and Shards in room 6 and through New Game) in one DOSBox-X at fixed cycles, every tick drawn, each
with DOSAGS_FRAMEHASH (ags 0400) writing a checksum of the finished back buffer per frame, and compares the lists:
  A = every switch in OFF at 0; B = A again (does the scene repeat exactly?); D = the defaults, 0398 at every picture size;
  J, K, L = D with one planted fault each: these must differ somewhere, or the gate can't see that patch's faults.
Needs $TMPDIR on a roomy disk; $REHEARSE_CONF = the fixed-cycles conf. --only ROW,ROW limits the scenes. ASCII only."""
import os, re, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); out, exe = sys.argv[1:3]
only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
OFF = 'DOSAGS_FAST2X=0 DOSAGS_VISBOX=0 DOSAGS_TRANSFAST=0 DOSAGS_SCROLL_CLIP=0 DOSAGS_OBJ_STILL=0 DOSAGS_ONE_COPY=0'
ON = 'DOSAGS_OBJ_STILL=1 DOSAGS_ONE_COPY=3'   # 0397 is off by default
FAULT = {'J': 'DOSAGS_OBJ_STILL=2 DOSAGS_ONE_COPY=3', 'K': 'DOSAGS_ONE_COPY=2 DOSAGS_OBJ_STILL=1', 'L': 'DOSAGS_VISBOX=4 DOSAGS_OBJ_STILL=1 DOSAGS_ONE_COPY=3'}
SCENES = [  # scene, ticks, runs
    ('SH16', 300, 'ABDJL'), ('SH32', 300, 'AD'), ('SR16', 400, 'AD'), ('5D16', 800, 'ABDJK'), ('5D32', 800, 'AD'),
    ('MMDP', 600, 'ADKL'), ('MMDC', 600, 'ADK'), ('TN8', 800, 'ADJK'), ('7D16', 5000, 'ADK'), ('AQ', 1300, 'ABDJKL'),
    ('SN16', 3000, 'ADJK'), ('SN32', 3000, 'ADJK')]
S = [s for s in SCENES if not only or s[0] in only]
os.makedirs(out, exist_ok=True); b = os.path.join(out, 'b')
with open(os.path.join(out, 'runs.txt'), 'w') as f:
    for k, t, rs in S:
        for r in rs:
            f.write('%s1%s %s TICKS=%d DOSAGS_FIXED_TIMESTEP=0 DOSAGS_FRAMEHASH=%s1%s.FH %s\n' % (
                r, k, k, t, r, k, OFF if r in 'AB' else FAULT.get(r, ON)))
subprocess.run([sys.executable, H + '/baseline/mkbatch.py', b, '--runs', out + '/runs.txt', '--name', 'BASE', '--dir', 'C:\\'],
               check=True, stdout=subprocess.DEVNULL)
os.replace(b + '/BASE.LST', b + '/CELLS.TXT')
if '--compare' not in sys.argv:
    subprocess.run([H + '/baseline/rehearse.sh', b, exe, out + '/o'], check=False)
def load(tag):
    try: return [l.split() for l in open('%s/o/%s.FH' % (out, tag))]
    except OSError: return []
def ended(tag):
    try: return 'exit_code=0' in open('%s/o/%s.LOG' % (out, tag), errors='replace').read()
    except OSError: return False
bad, seen = [], {f: [] for f in FAULT}
for k, t, rs in S:
    a = load('A1' + k); row = []
    if len(a) < t * 0.8 or not ended('A1' + k): bad.append(k + ' A: %d frames' % len(a))
    for r in rs[1:]:
        d = load(r + '1' + k); diff = [i for i, (x, y) in enumerate(zip(a, d)) if x != y]
        n = len(diff) + abs(len(a) - len(d))
        row.append('%s %d differ of %d%s' % (r, n, max(len(a), len(d)), ' (first at tick %s)' % a[diff[0]][0] if diff else ''))
        if r in FAULT:
            if n: seen[r].append(k)
        elif n or not ended(r + '1' + k): bad.append(k + ' ' + r)
    print('%-5s %5d distinct pictures | %s' % (k, len({h for _, h in a}), ' | '.join(row)))
for f, w in seen.items():
    want = [k for k, _, rs in S if f in rs]
    if want: print('planted fault %s (%s): seen in %s of %s' % (f, FAULT[f].split()[0], ', '.join(w) or 'none', ', '.join(want)))
    if want and not w: bad.append('fault %s never seen' % f)
print('gate-frames: ' + ('FAIL: ' + '; '.join(bad) if bad else 'PASS')); sys.exit(1 if bad else 0)
