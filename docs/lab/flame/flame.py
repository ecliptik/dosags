#!/usr/bin/env python3
"""Fold STACKS.BIN (dos_stackprof.cpp) and draw flame graphs.

flame.py fold STACKS.BIN AGS.EXE OUTPREFIX   -> OUTPREFIX.{play,idle,slow}.folded and a summary
flame.py svg OUT.svg "TITLE" A.folded [B.folded ...]   several inputs: each gets equal weight and its own root frame

"slow" = samples from loop ticks that took 250 ms or more (room loads, fades, saves: the engine runs those inside one
tick) plus everything before the first tick; "play" = the rest,
minus "idle" = samples inside WaitForNextFrame (its yields to the audio thread included). An address outside .text ends a stack (counted)."""
import bisect, collections, html, os, re, struct, subprocess, sys, zlib

TOOL = os.path.expanduser('~/git/dosags/tools/djgpp/bin/i586-pc-msdosdjgpp-')


def symbols(exe):
    raw = subprocess.run([TOOL + 'nm', '-n', '-C', exe], capture_output=True, text=True, check=True).stdout
    syms = []
    for l in raw.splitlines():
        m = re.match(r'([0-9a-f]{8}) [TtWw] (.+)$', l)
        if m and not m.group(2).startswith(('.', 'L')):
            syms.append((int(m.group(1), 16), m.group(2)))
    hdr = subprocess.run([TOOL + 'objdump', '-h', exe], capture_output=True, text=True, check=True).stdout
    size, vma = (int(x, 16) for x in re.search(r'\.text\s+([0-9a-f]+)\s+([0-9a-f]+)', hdr).groups())
    return syms, vma, vma + size


def short(name):
    name = re.sub(r'\[clone [^\]]*\]', '', name).strip()
    while True:                                     # drop template arguments, innermost first
        n = re.sub(r'<[^<>]*>', '', name)
        if n == name:
            break
        name = n
    name = re.sub(r'\(anonymous namespace\)::', '', name)
    name = name.split('(')[0].replace('AGS::Common::', '').replace('AGS::Engine::', '')
    return name.replace(';', ':').strip().lstrip('_') or '?'


def fold(binfile, exe, prefix):
    raw = open(binfile, 'rb').read()
    magic, ver, hz, ticks, samples, dropped, words, nmark = struct.unpack_from('<8I', raw, 0)
    assert magic == 0x504B5453 and ver == 1, 'not a STACKS.BIN'
    first, = struct.unpack_from('<I', raw, 32)
    marks = struct.unpack_from('<%dI' % nmark, raw, 36)
    w = struct.unpack_from('<%dI' % words, raw, 36 + 4 * nmark)
    syms, lo, hi = symbols(exe)
    addrs = [a for a, _ in syms]
    cache = {}

    def name(a):
        if a not in cache:
            i = bisect.bisect_right(addrs, a) - 1
            cache[a] = short(syms[i][1]) if i >= 0 else '?'
        return cache[a]

    starts, i = [], 0
    while i < words:
        starts.append(i)
        i += w[i] + 1
    assert i == words and len(starts) == samples, 'record walk: %d words, %d samples' % (i, len(starts))
    # samples per tick -> which are slow
    slow_from = []                                  # (word lo, word hi)
    prev = 0
    for m in marks:
        n = bisect.bisect_left(starts, m) - bisect.bisect_left(starts, prev)
        if n >= hz // 4 or prev == 0:
            slow_from.append((prev, m))
        prev = m
    los = [a for a, _ in slow_from]
    out = {'play': collections.Counter(), 'idle': collections.Counter(), 'slow': collections.Counter()}
    top = {'play': collections.Counter(), 'idle': collections.Counter(), 'slow': collections.Counter()}
    bad = outside = 0
    depth = 0
    for s in starts:
        k = bisect.bisect_right(los, s) - 1
        which = 'slow' if k >= 0 and s < slow_from[k][1] else 'play'
        fr = w[s + 1:s + 1 + w[s]]
        if fr[0] == 1:
            stack = ['(DOS, BIOS or DPMI host)']
            outside += 1
        else:
            stack = []
            for j, a in enumerate(fr):
                if not lo <= a < hi:
                    bad += 1
                    break
                stack.append(name(a if j == 0 else a - 1))
            stack = stack or ['(outside .text)']
        if which == 'play' and 'WaitForNextFrame' in stack:
            which = 'idle'
        depth += len(stack)
        stack.reverse()
        out[which][';'.join(stack)] += 1
        top[which][stack[-1]] += 1
    for k, c in out.items():
        with open('%s.%s.folded' % (prefix, k), 'w') as f:
            f.writelines('%s %d\n' % kv for kv in sorted(c.items()))
    print('hz=%d rtc_ticks=%d samples=%d dropped=%d mean_depth=%.1f cut_stacks=%d (%.1f%%) outside_our_code=%d (%.1f%%)' %
          (hz, ticks, samples, dropped, depth / max(samples, 1), bad, 100.0 * bad / max(samples, 1), outside,
           100.0 * outside / max(samples, 1)))
    print('identity ticks == samples + dropped: %s' % ('OK' if ticks == samples + dropped else 'MISMATCH'))
    print('idle: %d samples (%.1f s)' % (sum(top['idle'].values()), sum(top['idle'].values()) / hz))
    for k in ('play', 'slow'):
        n = sum(top[k].values())
        print('%s: %d samples (%.1f s); hottest functions, own time:' % (k, n, n / hz))
        for f, c in top[k].most_common(12):
            print('  %5.1f%%  %s' % (100.0 * c / max(n, 1), f))


def svg(out, title, files):
    root = {'n': 0.0, 'c': {}}
    for f in files:
        rows = [l.rsplit(' ', 1) for l in open(f) if l.strip()]
        total = sum(int(c) for _, c in rows) or 1
        scale = 1.0 / len(files) / total
        for st, c in rows:
            fr = st.split(';')
            if len(files) > 1:
                fr.insert(0, os.path.basename(f).split('.')[0])
            node, v = root, int(c) * scale
            node['n'] += v
            for x in fr:
                node = node['c'].setdefault(x, {'n': 0.0, 'c': {}})
                node['n'] += v
    W, RH, minw = 1200.0, 17, 0.4
    rects, maxd = [], [0]

    def walk(node, x, d):
        maxd[0] = max(maxd[0], d)
        for nm in sorted(node['c']):
            ch = node['c'][nm]
            wd = ch['n'] * W
            if wd >= minw:
                rects.append((x, d, wd, nm, ch['n']))
                walk(ch, x, d + 1)
            x += wd
    walk(root, 0.0, 0)
    H = (maxd[0] + 1) * RH + 50
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="monospace" font-size="11">' % (W, H, W, H),
         '<rect width="100%" height="100%" fill="#fff"/>',
         '<text x="8" y="18" font-size="14">%s</text>' % html.escape(title)]
    for x, d, wd, nm, share in rects:
        h = zlib.crc32(nm.encode())
        fill = 'rgb(%d,%d,%d)' % (205 + h % 50, 90 + (h >> 8) % 120, 40 + (h >> 16) % 40)
        y = H - (d + 1) * RH - 8
        o.append('<g><title>%s: %.2f%%</title><rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s" stroke="#fff" stroke-width=".5"/>'
                 % (html.escape(nm), 100 * share, x, y, wd, RH - 1, fill))
        chars = int(wd / 6.7)
        if chars >= 3:
            o.append('<text x="%.1f" y="%d">%s</text>' % (x + 2, y + 12, html.escape(nm if len(nm) <= chars else nm[:chars - 2] + '..')))
        o.append('</g>')
    o.append('</svg>')
    open(out, 'w').write('\n'.join(o))


if sys.argv[1] == 'fold':
    fold(*sys.argv[2:5])
else:
    svg(sys.argv[2], sys.argv[3], sys.argv[4:])
