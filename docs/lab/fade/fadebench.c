/* fadebench.c -- the 16-bit fade step, old and new, on the target machine.
 *
 * old:  ags 0123/0390's loop: three uint16 tables, one 16-bit read and one 16-bit store a pixel.
 * pair: two pixels at a time: one 32-bit read, six uint32 tables whose entries are already shifted into place,
 *       one 32-bit store. A pair equal to the one before reuses its result.
 * Same table values, so the same bytes: every alpha step of three fade colours is compared.
 * The picture is 640x480: "flat" (runs, like painted rooms) and "noise" (no two pairs alike, the worst case).
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <time.h>
#ifndef __DJGPP__
typedef long long uclock_t;
#define UCLOCKS_PER_SEC 1000000000LL
static uclock_t uclock(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000000000LL + t.tv_nsec; }
#endif
enum { W = 640, H = 480 };

static void tables(int a, int r, int g, int b, uint16_t *lr, uint16_t *lg, uint16_t *lb)
{
    const int ia = 255 - a, cr = r >> 3, cg = g >> 2, cb = b >> 3;
    int i;
    for (i = 0; i < 32; i++) {
        lr[i] = (uint16_t)(((i * a + cr * ia) / 255) & 0x1F);
        lb[i] = (uint16_t)(((i * a + cb * ia) / 255) & 0x1F);
    }
    for (i = 0; i < 64; i++) lg[i] = (uint16_t)(((i * a + cg * ia) / 255) & 0x3F);
}

static void __attribute__((noinline)) step_old(uint16_t *dst, const uint16_t *src, int n, const uint16_t *lr, const uint16_t *lg, const uint16_t *lb)
{
    int x;
    for (x = 0; x < n; x++) {
        const uint16_t p = src[x];
        dst[x] = (uint16_t)((lr[(p >> 11) & 0x1F] << 11) | (lg[(p >> 5) & 0x3F] << 5) | lb[p & 0x1F]);
    }
}

typedef struct { uint32_t r0[32], g0[64], b0[32], r1[32], g1[64], b1[32]; } pairtab;

static void pair_tables(pairtab *t, const uint16_t *lr, const uint16_t *lg, const uint16_t *lb)
{
    int i;
    for (i = 0; i < 32; i++) {
        t->r0[i] = (uint32_t)lr[i] << 11; t->r1[i] = t->r0[i] << 16;
        t->b0[i] = lb[i];                 t->b1[i] = t->b0[i] << 16;
    }
    for (i = 0; i < 64; i++) { t->g0[i] = (uint32_t)lg[i] << 5; t->g1[i] = t->g0[i] << 16; }
}

static void __attribute__((noinline)) step_pair(uint16_t *dst, const uint16_t *src, int n, const pairtab *t)
{
    const uint32_t *s; uint32_t *d; uint32_t last, out; int k;
#define PAIR(v) (t->b0[(v) & 31] | t->g0[((v) >> 5) & 63] | t->r0[((v) >> 11) & 31] | \
                 t->b1[((v) >> 16) & 31] | t->g1[((v) >> 21) & 63] | t->r1[(v) >> 27])
    if (n > 0 && ((uintptr_t)dst & 2)) { const uint32_t p = *src++; *dst++ = (uint16_t)PAIR(p); n--; }
    s = (const uint32_t *)src; d = (uint32_t *)dst;
    last = 0; out = PAIR(0u);
    for (k = n >> 1; k > 0; k--) {
        uint32_t v; memcpy(&v, s++, 4);
        if (v != last) { last = v; out = PAIR(v); }
        *d++ = out;
    }
    if (n & 1) { const uint32_t p = src[n - 1]; dst[n - 1] = (uint16_t)PAIR(p); }
#undef PAIR
}

int main(void)
{
    static const int cols[3][3] = { {0, 0, 0}, {255, 255, 255}, {200, 40, 90} };
    uint16_t *src = malloc(W * H * 2 + 4), *a = malloc(W * H * 2 + 4), *b = malloc(W * H * 2 + 4);
    uint16_t lr[32], lg[64], lb[32]; static pairtab t;
    int pic, c, al, y, x, bad = 0, checks = 0; uint32_t rnd = 1;
    if (!src || !a || !b) return 2;
    for (pic = 0; pic < 2; pic++) {
        double ms_old, ms_new; uclock_t t0, t1, t2;
        for (y = 0; y < H; y++) for (x = 0; x < W; x++) {
            rnd = rnd * 1103515245u + 12345u;
            src[y * W + x] = pic ? (uint16_t)(rnd >> 13) : (uint16_t)(((x / 12) * 2113 + (y / 5) * 97) ^ ((x % 37) ? 0 : 0x0841));
        }
        for (c = 0; c < 3; c++) for (al = 0; al <= 255; al += (al == 240 ? 15 : 20)) {
            const int off = (checks & 1);          /* also from an odd pixel, and an odd count */
            tables(al, cols[c][0], cols[c][1], cols[c][2], lr, lg, lb); pair_tables(&t, lr, lg, lb);
            memset(a, 0x55, W * H * 2); memset(b, 0x55, W * H * 2);
            for (y = 0; y < H; y++) {
                step_old(a + y * W + off, src + y * W, W - off * 2 - (al & 1), lr, lg, lb);
                step_pair(b + y * W + off, src + y * W, W - off * 2 - (al & 1), &t);
            }
            checks++; if (memcmp(a, b, W * H * 2)) bad++;
        }
        tables(120, 0, 0, 0, lr, lg, lb); pair_tables(&t, lr, lg, lb);
        t0 = uclock(); for (c = 0; c < 10; c++) for (y = 0; y < H; y++) step_old(a + y * W, src + y * W, W, lr, lg, lb);
        t1 = uclock(); for (c = 0; c < 10; c++) for (y = 0; y < H; y++) step_pair(b + y * W, src + y * W, W, &t);
        t2 = uclock();
        ms_old = (double)(t1 - t0) * 100.0 / UCLOCKS_PER_SEC; ms_new = (double)(t2 - t1) * 100.0 / UCLOCKS_PER_SEC;
        printf("FADEBENCH pic=%s old_ms=%.2f pair_ms=%.2f\n", pic ? "noise" : "flat", ms_old, ms_new);
    }
    printf("FADEBENCH checks=%d different=%d\n", checks, bad);
    return bad != 0;
}
