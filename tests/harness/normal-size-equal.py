#!/usr/bin/env python3
"""normal-size-equal.py SMALL_DIR BIG_DIR [--min N] [--at 512x384|640x480] [--round565]

Is a 320x200 game's picture at normal size (SMALL: 512x384 mode, centred) the same as at double size (BIG: 640x480)?
Pairs of FRZnn.png from run-dosbox.sh --freeze-capture: 1280x1024 screens, the emulator's window at (320, 312) with a
17-pixel menu bar. DOSBox-X doubles the 512x384 mode, so the picture is 640x400 in both, at (512, 513) and (320, 369).
A pair counts only at the same actual tick and with 16 colours or more (a blank picture proves nothing). BIG must be
exact 2x2 blocks, and everything in SMALL outside the picture and the menu bar black. ASCII only.
--at 640x480: SMALL is the 640x480 mode with DOSAGS_MAX_SCALE=1, not doubled: 320x200 at (480, 469).
--round565: SMALL's screen has 16-bit colour and BIG's more; BIG is rounded down to 5-6-5 bits first, then must be equal.
"""
import argparse, os, re, sys
from PIL import Image, ImageChops

ap = argparse.ArgumentParser()
ap.add_argument('small'); ap.add_argument('big'); ap.add_argument('--min', type=int, default=1)
ap.add_argument('--at', choices=('512x384', '640x480'), default='512x384'); ap.add_argument('--round565', action='store_true')
a = ap.parse_args()
SMALL, BIG, MENU = (512, 513, 1152, 913) if a.at == '512x384' else (480, 469, 800, 669), (320, 369, 960, 769), (320, 312, 1280, 329)
bad = good = 0


def load(d):
    out = {}
    for f in sorted(os.listdir(os.path.join(d, 'frames'))):
        if re.fullmatch(r'FRZ\d+\.png', f):
            t = os.path.join(d, 'frames', f[:-4] + '.txt')
            m = re.search(r'tick=(\d+)', open(t).read()) if os.path.exists(t) else None
            out[f[:-4]] = (Image.open(os.path.join(d, 'frames', f)).convert('RGB'), m and int(m.group(1)))
    return out


S, B = load(a.small), load(a.big)
for k in sorted(set(S) | set(B)):
    if k not in S or k not in B:
        print(k, 'MISSING'); bad += 1; continue
    (s, ts), (b, tb) = S[k], B[k]
    if ts is None or ts != tb or s.size != (1280, 1024) or b.size != s.size:
        print(k, 'VOID: ticks %s and %s, sizes %s and %s' % (ts, tb, s.size, b.size)); bad += 1; continue
    ps, pb, rest = s.crop(SMALL), b.crop(BIG), s.copy()
    for box in (SMALL, MENU):
        rest.paste((0, 0, 0), box)
    blocks = ImageChops.difference(pb.resize((320, 200), Image.NEAREST).resize((640, 400), Image.NEAREST), pb).getbbox()
    if a.at == '640x480':
        ps = ps.resize((640, 400), Image.NEAREST)
    if a.round565:
        t5, t6 = [(v >> 3) * 255 // 31 for v in range(256)], [(v >> 2) * 255 // 63 for v in range(256)]
        ps, pb = (Image.merge('RGB', [c.point(t) for c, t in zip(i.split(), (t5, t6, t5))]) for i in (ps, pb))
    colours = len(ps.getcolors(640 * 400) or [])
    diff = ImageChops.difference(ps, pb).getbbox()
    why = [t for t, v in (('big is not 2x2 blocks %s' % (blocks,), blocks), ('picture differs %s' % (diff,), diff),
                          ('not black outside %s' % (rest.getbbox(),), rest.getbbox()),
                          ('VOID: only %d colours' % colours, colours < 16)) if v]
    print(k, 'tick %-5d %5d colours  %s' % (ts, colours, '; '.join(why) or 'equal'))
    if why: bad += 1
    else: good += 1
if good < a.min:
    print('only %d good pair(s), need %d' % (good, a.min)); bad += 1
print('normal-size-equal: %d equal, %d problem(s)' % (good, bad))
sys.exit(1 if bad else 0)
