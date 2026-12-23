/* UCLKPRB [seconds] -- does the IRQ-safe uclock() (SDL patch 0198) step back one BIOS tick? (lab 01MAEG6MRW)
   Calls the clock in a tight loop and counts readings below the previous one, in three modes:
     plain  libc's uclock(), interrupts on (what ran before 0198)
     cli    0198's wrapper: pushf, cli, uclock(), popf
     fixed  the same, then at IF=0 the PIC's request register: if IRQ 0 waits and the counter has just reloaded,
            the BIOS tick is one behind the count, so add one tick (65536)
     retry  interrupts off for the read alone, then on again: a waiting IRQ 0 is served at once and moves the BIOS tick,
            so a tick that differs from the one before the read means read again. Needs the caller's interrupts on.
     guard  fixed, and then: a reading below the last one by up to a tick is that same stale tick, so add one tick.
            (DOSBox-X wraps its count before it raises IRQ 0, so the request register shows nothing there.)
   One line a mode to stdout. Link WITHOUT --wrap=uclock. */
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <pc.h>
#include <sys/farptr.h>
#include <go32.h>

static uclock_t rd_plain(void) { return uclock(); }

static uclock_t rd_cli(void)
{
    uclock_t r;
    unsigned long flags;
    __asm__ __volatile__("pushfl\n\tpopl %0\n\tcli" : "=r"(flags) : : "memory");
    r = uclock();
    __asm__ __volatile__("pushl %0\n\tpopfl" : : "r"(flags) : "memory", "cc");
    return r;
}

static uclock_t rd_fixed(void)
{
    uclock_t r;
    unsigned long flags;
    __asm__ __volatile__("pushfl\n\tpopl %0\n\tcli" : "=r"(flags) : : "memory");
    r = uclock();
    outportb(0x20, 0x0A);   /* OCW3: read the request register; written every time, others select in-service */
    if ((inportb(0x20) & 1) && ((unsigned long)r & 0xFFFFUL) < 0x8000UL)
        r += 0x10000;
    __asm__ __volatile__("pushl %0\n\tpopfl" : : "r"(flags) : "memory", "cc");
    return r;
}

static uclock_t rd_guard(void)
{
    static uclock_t last = 0;
    uclock_t r;
    unsigned long flags;
    __asm__ __volatile__("pushfl\n\tpopl %0\n\tcli" : "=r"(flags) : : "memory");
    r = uclock();
    outportb(0x20, 0x0A);
    if ((inportb(0x20) & 1) && ((unsigned long)r & 0xFFFFUL) < 0x8000UL)
        r += 0x10000;
    if (r < last && last - r <= 0x10000)
        r += 0x10000;
    last = r;
    __asm__ __volatile__("pushl %0\n\tpopfl" : : "r"(flags) : "memory", "cc");
    return r;
}

static unsigned long retries;
static uclock_t rd_retry(void)
{
    uclock_t r;
    unsigned long flags, t0, t1;
    for (;;) {
        t0 = _farpeekl(_dos_ds, 0x46C);
        __asm__ __volatile__("pushfl\n\tpopl %0\n\tcli" : "=r"(flags) : : "memory");
        r = uclock();
        __asm__ __volatile__("pushl %0\n\tpopfl\n\tnop\n\tnop" : : "r"(flags) : "memory", "cc");
        if (!(flags & 0x200)) return r;
        t1 = _farpeekl(_dos_ds, 0x46C);
        if (t1 == t0) return r;
        retries++;
    }
}

static unsigned long bios(void) { return _farpeekl(_dos_ds, 0x46C); }

static void run(const char *name, uclock_t (*rd)(void), int secs)
{
    unsigned long hist[5] = {0, 0, 0, 0, 0};             /* steps back: <100 us, <1 ms, <50 ms, one tick, more */
    unsigned long n = 0, back = 0, back_tick = 0, fwd = 0, end;
    long long worst = 0;
    uclock_t prev, now;
    end = bios() + (unsigned long)(secs * 18.2065);
    prev = rd();
    while (bios() < end) {
        int i;
        for (i = 0; i < 64; i++) {
            now = rd();
            n++;
            if (now < prev) {
                const long long d = (long long)(prev - now);
                back++;
                hist[d < 119 ? 0 : d < 1193 ? 1 : d < 59659 ? 2 : d < 66000 ? 3 : 4]++;
                if (d > 60000 && d < 66000) back_tick++;   /* one BIOS tick, less the time between two reads */
                if (d > worst) worst = d;
            } else if (now - prev > 60000) {
                fwd++;                                       /* the way back up, or a long interruption */
            }
            prev = now;
        }
    }
    printf("UCLKPRB mode=%s secs=%d reads=%lu back=%lu back_one_tick=%lu worst_us=%ld jumps_up=%lu"
        " steps=%lu/%lu/%lu/%lu/%lu\n", name, secs, n, back,
        back_tick, (long)(worst * 1000000LL / UCLOCKS_PER_SEC), fwd,
        hist[0], hist[1], hist[2], hist[3], hist[4]);
    fflush(stdout);
}

int main(int argc, char **argv)
{
    const int secs = argc > 1 ? atoi(argv[1]) : 30;
    (void)uclock();         /* the first call sets the timer up and needs interrupts on */
    run("plain", rd_plain, secs);
    run("cli", rd_cli, secs);
    run("fixed", rd_fixed, secs);
    run("guard", rd_guard, secs);
    run("retry", rd_retry, secs);
    run("cli2", rd_cli, secs);
    run("retry2", rd_retry, secs);
    run("plain2", rd_plain, secs);
    printf("UCLKPRB retries=%lu\n", retries);
    return 0;
}
