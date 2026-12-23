/*
 * gusupl.c -- does each way of writing GF1 sample memory through port 3X7 put
 * every byte where it belongs, and how long does it take?
 *
 * No sound is played and nothing needs to be recorded: the answer is read back
 * from the card's own DRAM. Written for the PicoGUS (docs/lab/GUS-FINDINGS.md,
 * 2026-12-21): ags 0074 makes method A the port's default.
 *
 *   A set-once : address written once, then only data bytes (needs a card that
 *                advances the address on each 3X7 write)
 *   B per-byte : full 20-bit address before every byte (the driver's other path)
 *   C low-only : high byte once per 64 KB, register 0x43 left selected, then the
 *                16-bit low address + the data byte (no auto-increment needed)
 *
 * Before each method the block is filled with the inverted pattern by method B
 * and checked, so an unwritten byte can never look right by luck.
 * Base port from ULTRASND (default 240). Run with nothing else using the card.
 * Exit code 0 = B and C stored everything; A's result is printed either way.
 */
#include <dos.h>
#include <pc.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#define LEN   32768UL
#define BASE  0xC000UL  /* the block crosses the 64 KB line at 0x10000 */
#define BURST 64UL      /* bytes per interrupts-off run, as the driver does */

static int port;
static unsigned char pat[LEN];
static FILE *logf;

/* Every line goes to the screen and to GUSUPL.LOG: the rig has no capture. */
static void say(const char *fmt, ...)
{
    char buf[256];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    fputs(buf, stdout);
    fflush(stdout);
    if (logf) { fputs(buf, logf); fflush(logf); }
}

static void w8(int reg, int v)  { outportb(port + 0x103, reg); outportb(port + 0x105, v); }
static void w16(int reg, int v) { outportb(port + 0x103, reg); outportb(port + 0x104, v & 0xFF); outportb(port + 0x105, (v >> 8) & 0xFF); }
static void addr(unsigned long a) { w16(0x43, (int)(a & 0xFFFF)); w8(0x44, (int)((a >> 16) & 0x0F)); }

static void write_block(char method, unsigned char inv)
{
    unsigned long i, j, a;
    if (method == 'A')
        addr(BASE);
    for (i = 0; i < LEN; i += BURST)
    {
        disable();
        if (method == 'C')
        {
            w8(0x44, (int)(((BASE + i) >> 16) & 0x0F));
            outportb(port + 0x103, 0x43);
        }
        for (j = i; j < i + BURST; j++)
        {
            a = BASE + j;
            if (method == 'B')
                addr(a);
            else if (method == 'C')
            {
                outportb(port + 0x104, (int)(a & 0xFF));
                outportb(port + 0x105, (int)((a >> 8) & 0xFF));
            }
            outportb(port + 0x107, pat[j] ^ inv);
        }
        enable();
    }
}

static unsigned long good_bytes(unsigned char inv)
{
    unsigned long i, good = 0;
    for (i = 0; i < LEN; i++)
    {
        unsigned char v;
        disable();
        addr(BASE + i);
        v = inportb(port + 0x107);
        enable();
        if (v == (unsigned char)(pat[i] ^ inv))
            good++;
    }
    return good;
}

int main(void)
{
    static const char methods[] = "ABC";
    static const char *names[] = { "set-once", "per-byte", "low-only" };
    const char *u = getenv("ULTRASND");
    unsigned long i, seed = 12345;
    int m, bad = 0, invalid = 0, a_ok = 0;

    logf = fopen("GUSUPL.LOG", "wb");

    port = u ? (int)strtol(u, NULL, 16) : 0x240;
    if (port < 0x210 || port > 0x280) { say("GUSUPL bad ULTRASND port\n"); return 2; }
    uclock(); /* first call reprograms the PIT */
    w8(0x4C, 0); delay(2);
    w8(0x4C, 1); delay(2);
    for (i = 0; i < LEN; i++)
    {
        seed = seed * 1103515245UL + 12345UL;
        pat[i] = (unsigned char)(seed >> 16);
    }
    say("GUSUPL port=%03X base=%lX len=%lu\n", port, BASE, LEN);
    for (m = 0; m < 3; m++)
    {
        unsigned long fill, good;
        uclock_t t0, t1;
        write_block('B', 0xFF);
        fill = good_bytes(0xFF);
        t0 = uclock();
        write_block(methods[m], 0);
        t1 = uclock();
        good = good_bytes(0);
        say("GUSUPL method=%c name=%s prefill_ok=%lu stored_ok=%lu of=%lu ms=%lu verdict=%s\n",
            methods[m], names[m], fill, good, LEN,
            (unsigned long)((t1 - t0) * 1000 / UCLOCKS_PER_SEC),
            fill != LEN ? "INVALID" : (good == LEN ? "INTACT" : "BROKEN"));
        if (fill != LEN) invalid = 1;
        else if (m == 0) a_ok = (good == LEN);
        else if (good != LEN) bad = 1;
    }
    for (m = 0; m < 10; m++) /* the room camera cannot read the top of the screen */
        printf("\n");
    say("GUSUPL RESULT: %s\n", invalid ? "INVALID (card memory did not read back)"
        : bad ? "FAIL (per-byte or low-only lost bytes)"
        : a_ok ? "PASS, set-once INTACT (ags 0074 is safe)"
        : "PASS, set-once BROKEN (ags 0074 is wrong for this card)");
    if (logf) fclose(logf);
    return invalid ? 2 : bad;
}
