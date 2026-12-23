#!/usr/bin/env python3
"""gate-colour.py OUT [EXE] [--rows c8,c16,c24,c32] [--dim]  -- absolute colours: the picture against the game's own file.

Every other picture check here compares our program with itself, so a fault that was always there passes them all: until
ags 0401 every 8-bit game was shown at a quarter of its brightness. This one takes the room's background picture (and
palette) out of the game file with its own reader, finds it in a DOSBox-X screenshot by shape alone, and compares colours.

  brightness_permille  median of shown / expected over the background's brighter channels: 1000 is right, 250 was the fault
  match_permille       share of those pixels with all three channels within 12 of 255 (people and objects stand in front)
Rows: Trilby's Notes in 8-bit, Maniac Mansion Deluxe in 16-bit, 5 Days in 24-bit, AGS Quest in 32-bit. Shards' title doesn't
serve: it lays translucent pictures over its background.
PASS: brightness 950 to 1050 and at least 500 permille match. --dim: control, reads the screenshot at a quarter brightness.
"""
import os, re, struct, subprocess, sys
import numpy as np
from PIL import Image

H = os.path.dirname(os.path.abspath(__file__)); G = os.path.expanduser('~/git/dosags/tests/harness/games')
CENTRED, DOUBLE = H + '/presentation/trilbysnotes/ACSETUP-ON-512X384-ROUND.CFG', G + '/5days/ACSETUP-ON.CFG'
ROWS = {  # name: game dir, game file, room file, bytes a pixel in the file, config, arguments, environment
    'c8':  ('trilbysnotes', 'NOTES.ags', 'room10.crm', 1, CENTRED, ['--startr', '10'], {}),        # 8-bit game and mode
    'c16': ('mmd', 'MANIAC.ags', 'room50.crm', 2, CENTRED, [], {}),                                # 16-bit
    'c24': ('5days', '5DAYS.ags', 'room3.crm', 1, CENTRED, ['--startr', '3'], {'DOSAGS_FORCE_COLOR_DEPTH': '32'}),
    'c32': ('agsquest', 'AGSQuest.ags', 'room4.crm', 4, DOUBLE, ['--startr', '4'], {'DOSAGS_FORCE_COLOR_DEPTH': '32'}),
}


def asset(path, name):
    b = open(path, 'rb').read(); assert b[:6] == b'CLIB\x1a\x1e', 'not a version 30 package'
    p = 7 + 4; n, = struct.unpack_from('<I', b, p); p += 4
    for _ in range(n): p = b.index(b'\0', p) + 1
    n, = struct.unpack_from('<I', b, p); p += 4
    for _ in range(n):
        e = b.index(b'\0', p); f = b[p:e].decode('latin1'); p = e + 2; o, s = struct.unpack_from('<qq', b, p); p += 16
        if f.lower() == name: return b[o:o + s]
    raise SystemExit('%s has no %s' % (path, name))


def expand(src, size):
    out, buf, i, p = bytearray(), bytearray(4096), 4096 - 16, 0
    while p < len(src) and len(out) < size:
        bits = src[p]; p += 1
        for m in range(8):
            if bits >> m & 1:
                if p + 2 > len(src): break
                v = src[p] | src[p + 1] << 8; p += 2; j = (i - (v & 4095) - 1) & 4095
                for _ in range((v >> 12) + 3):
                    c = buf[j]; buf[i] = c; out.append(c); j = (j + 1) & 4095; i = (i + 1) & 4095
            else:
                if p >= len(src): break
                c = src[p]; p += 1; buf[i] = c; out.append(c); i = (i + 1) & 4095
            if len(out) >= size: break
    return bytes(out)


def scale6(pal): return (pal.astype(int) * 255 + 31) // 63


def backgrounds(room):
    """every LZW picture in a room file: 1024 palette bytes, unpacked size, packed size, data (stride, height, pixels)"""
    p = 0; end = len(room) - 1040
    while p < end:
        un, co = struct.unpack_from('<II', room, p + 1024)
        if 16000 < un < 8000000 and 64 < co <= len(room) - p - 1032:
            h = expand(room[p + 1032:p + 1032 + 32], 8)[:8]
            if len(h) == 8:
                st, ht = struct.unpack('<ii', h)
                if 0 < st < 16000 and 100 <= ht < 4000 and st * ht + 8 == un:
                    d = expand(room[p + 1032:p + 1032 + co], un)[:un]
                    if len(d) == un:
                        yield np.frombuffer(room, np.uint8, 1024, p).reshape(256, 4)[:, :3], st, ht, np.frombuffer(d, np.uint8, un - 8, 8)
                        p += 1032 + co; continue
        p += 1


def expected(path, name, size):
    """list of candidate pictures (h, w, 3); an 8-bit room may take an entry from its own or from the game's palette"""
    pal, st, ht, d = next(backgrounds(asset(path, name)))
    if size == 1:
        g = asset(path, 'ac2game.dta')
        gp = next(np.frombuffer(g, np.uint8, 1024, o).reshape(256, 4) for o in range(200, 4000)
                  if max(g[o:o + 1024]) == 63 and not any(g[o + 3:o + 1024:4]) and len(set(g[o:o + 1024:4])) > 8)
        i = d.reshape(ht, st); return [scale6(pal)[i], scale6(gp[:, :3])[i]]
    if size == 4: return [d.reshape(ht, st // 4, 4)[:, :, 2::-1].astype(int)]
    x = d.view('<u2').reshape(ht, st // 2).astype(int)
    return [np.stack([(x >> 11) * 255 // 31, (x >> 5 & 63) * 255 // 63, (x & 31) * 255 // 31], 2)]


def place(bg, shot):
    """scale and offset of the background in the screenshot, by shape: normalised edges, so brightness plays no part"""
    def edges(a):
        g = a.max(2).astype(float); e = np.zeros_like(g); e[:, 1:] = np.sign(np.round(g[:, 1:] - g[:, :-1])); return e
    best = None
    for s in (1, 2, 3, 4):
        for py in range(s):
            for px in range(s):
                sm = edges(shot[py::s, px::s]); bm = edges(bg); shp = [a + b for a, b in zip(sm.shape, bm.shape)]
                c = np.fft.irfft2(np.fft.rfft2(sm, shp) * np.conj(np.fft.rfft2(bm, shp)), shp)
                k = np.unravel_index(c.argmax(), c.shape); v = c[k]
                oy, ox = [int(a) - n if a >= m else int(a) for a, n, m in zip(k, shp, sm.shape)]
                if best is None or v > best[0] * 1.001: best = (v, s, py, px, oy, ox)
    return best


def compare(cands, shot):
    _, s, py, px, oy, ox = place(cands[0], shot); sm = shot[py::s, px::s].astype(int)
    h, w = cands[0].shape[:2]; y0, x0 = max(0, oy), max(0, ox); y1, x1 = min(sm.shape[0], oy + h), min(sm.shape[1], ox + w)
    got = sm[y0:y1, x0:x1]; exp = [c[y0 - oy:y1 - oy, x0 - ox:x1 - ox] for c in cands]
    d = np.stack([np.abs(got - e).max(2) for e in exp]); pick = d.argmin(0)
    e = np.take_along_axis(np.stack(exp), pick[None, :, :, None], 0)[0]
    lit = exp[0].max(2) >= 48; ok = (d.min(0) <= 12) & lit
    ch = exp[0] >= 48; ratio = got[ch] / exp[0][ch]
    return {'scale': s, 'at': (ox * s + px, oy * s + py), 'lit_pixels': int(lit.sum()),
            'brightness_permille': int(round(1000 * float(np.median(ratio)))), 'match_permille': int(1000 * ok.sum() / max(1, lit.sum()))}


def main():
    a = sys.argv[1:]; dim = '--dim' in a; a = [x for x in a if x != '--dim']; rows = list(ROWS)
    if '--rows' in a: i = a.index('--rows'); rows = a[i + 1].split(','); del a[i:i + 2]
    out = os.path.abspath(a[0]); env = dict(os.environ); bad = 0
    if len(a) > 1: env['AGS_EXE'] = os.path.abspath(a[1])
    for r in rows:
        game, pak, room, size, cfg, args, ev = ROWS[r]; o = '%s/%s' % (out, r); os.makedirs(o + '/cfg', exist_ok=True)
        open(o + '/cfg/ACSETUP.CFG', 'wb').write(open(cfg, 'rb').read())
        cmd = [H + '/run-dosbox.sh', game, '--no-host-input', '--conf', H + '/confs/dosbox-x-fixed40k-opl3.conf', '--include-extra', o + '/cfg/ACSETUP.CFG',
               '--freeze-capture', o, '--timeout', '600']
        for x in args: cmd += ['--ags-arg', x]
        for k, v in {'DOSAGS_FIXED_TIMESTEP': '1', 'DOSAGS_MSGSKIP': '1', 'DOSAGS_FREEZE_TICKS': '300', 'DOSAGS_TAS_AUTO_EXIT_TICK': '320', **ev}.items(): cmd += ['--env', k + '=' + v]
        subprocess.run(cmd, env=env, stdout=open(o + '/run.log', 'w'), stderr=subprocess.STDOUT)
        try:
            shot = np.asarray(Image.open(o + '/frames/FRZ00.png').convert('RGB'))
            if dim: shot = shot // 4
            cands = expected('%s/%s/%s' % (G, game, pak), room, size); f = compare(cands, shot)
        except (OSError, StopIteration, SystemExit) as e:
            print('%s ERROR no figure: %s' % (r, e)); bad += 1; continue
        ok = 950 <= f['brightness_permille'] <= 1050 and f['match_permille'] >= 500; bad += not ok
        print('%s %s ' % (r, 'PASS' if ok else 'FAIL') + ' '.join('%s=%s' % (k, str(v).replace(' ', '')) for k, v in f.items()), flush=True)
    sys.exit(1 if bad else 0)


if __name__ == '__main__': main()
