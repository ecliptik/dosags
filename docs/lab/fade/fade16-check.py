#!/usr/bin/env python3
"""The 16-bit fade step (ags patch 0123) against the engine's own blender, for several fade colours: the largest and the mean
difference per channel in levels (0-31 red and blue, 0-63 green), over every channel value and every step of a fade.
old = the shipped conversion of the fade colour (>>1, none, >>1); new = 0-255 to 5/6/5 bits (>>3, >>2, >>3)."""
M = 0x7E0F81F
def stock(x, y, n):                                    # Allegro's _blender_trans16, on whole pixels
    if n: n = (n + 1) // 8
    x, y = (x | x << 16) & M, (y | y << 16) & M
    r = (((((x - y) * n) & 0xFFFFFFFF) // 32) + y) & M        # 32-bit unsigned, as in colblend.c
    return (r & 0xFFFF) | (r >> 16)
def lut(i, c, a, m): return ((i * a + c * (255 - a)) // 255) & m
alphas = [min(255, 20 * k) for k in range(1, 14)]
for name, (R, G, B) in dict(black=(0, 0, 0), white=(255, 255, 255), red=(255, 0, 0), grey=(128, 128, 128), dusk=(40, 20, 70)).items():
    y = (R >> 3) << 11 | (G >> 2) << 5 | B >> 3
    res = {}
    for which, (cr, cg, cb) in dict(old=(R >> 1, G, B >> 1), new=(R >> 3, G >> 2, B >> 3)).items():
        worst, tot, n = 0, 0, 0
        for a in alphas:
            for v in range(64):
                p = (v >> 1) << 11 | v << 5 | v >> 1
                s = stock(p, y, a)
                for got, want in ((lut(v >> 1, cr, a, 31), s >> 11), (lut(v, cg, a, 63), s >> 5 & 63), (lut(v >> 1, cb, a, 31), s & 31)):
                    d = abs(got - want); worst = max(worst, d); tot += d; n += 1
        res[which] = '%s: worst %2d, mean %.2f' % (which, worst, tot / n)
    print('%-6s %s | %s' % (name, res['old'], res['new']))
