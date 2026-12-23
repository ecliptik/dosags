// DOS-PORT stackprof (LAB ONLY, never in patches/): RTC (IRQ8) sampler with call stacks, for PLAN-PERF section 3.
// From probe 0306 v5+ (LAB-MMD.md 22, 27, 49): under CWSDPMI the interrupted EIP is 12 bytes and its CS 16 bytes above
// the handler's entry esp. New: the handler also walks the client's %ebp chain, so the build needs
// -fno-omit-frame-pointer. Each frame pointer must lie in the program's own stack, be aligned and grow, or the walk
// ends there. The PIT is not touched. Everything stays in locked memory until exit.
//   DOSAGS_STACKPROF=<hz>   512 (default for 1), 1024, 2048
//   DOSAGS_STACKPROF_MB=<n> buffer size, default 4 (512 Hz, 125 s, 16 words a sample)
// Everything the handler touches must be LOCKED: a page fault in it, while CWSDPMI is swapping, can hang the machine
// (Gateway, 2026-12-21: Shards, 6 MB of physical memory left). So every lock call is checked, ___djgpp_ds_alias too, and
// it refuses to start with less than 6 MB of physical memory free after the buffer.
// HARD STOP unless a known three-deep call chain comes back in order in >= 90% of its samples.
// STACKS.BIN: 8 x u32 header ('STKP', 1, hz, rtc ticks, samples, dropped, words, tick marks), the tick marks (first loop
// counter, then the word index at each tick), then the words: per sample a depth, then the EIP and return addresses,
// innermost first. EIP 1 = not in our protected-mode code (DOS, BIOS, mouse driver, DPMI host).
#ifdef __DJGPP__
#include <dpmi.h>
#include <go32.h>
#include <pc.h>
#include <dos.h>
#include <crt0.h>
#include <stubinfo.h>
#include <time.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/exceptn.h>
#include "debug/out.h"

extern unsigned __djgpp_stack_limit;
extern "C" unsigned _stklen;

extern "C" {
volatile uint32_t sp_ticks = 0, sp_n = 0, sp_samples = 0, sp_dropped = 0;
uint32_t *sp_buf = nullptr;
uint32_t sp_cap = 0;        // words; the handler needs room for a whole sample, so this is the real size - 40
uint32_t sp_lo = 0, sp_hi = 0, sp_app_cs = 0;
volatile uint32_t sp_ctr = 0;
void sp_isr();
void sp_isr_end();
void sp_busy_a(int n);
void sp_busy_b(int n);
void sp_busy_c(int n);
void sp_busy_end();
}

asm(
    ".text\n"
    ".globl _sp_isr\n"
    "_sp_isr:\n"
    "  pushl %eax\n"
    "  pushl %ds\n"
    "  movw %cs:___djgpp_ds_alias, %ax\n"
    "  movw %ax, %ds\n"
    "  pushl %ebx\n"
    "  pushl %ecx\n"
    "  pushl %edx\n"
    "  pushl %esi\n"
    "  pushl %edi\n"                       // 7 pushes: the entry esp is esp + 28
    "  cld\n"
    "  incl _sp_ticks\n"
    "  movl _sp_n, %edi\n"
    "  cmpl _sp_cap, %edi\n"
    "  jae 8f\n"
    "  movl _sp_buf, %ebx\n"
    "  leal (%ebx,%edi,4), %ebx\n"         // ebx = this sample's record
    "  movl %ss:40(%esp), %edx\n"          // interrupted EIP
    "  movl %ss:44(%esp), %eax\n"          // interrupted CS
    "  movl $1, %ecx\n"                    // depth
    "  cmpw _sp_app_cs, %ax\n"
    "  je 1f\n"
    "  movl $1, 4(%ebx)\n"
    "  jmp 3f\n"
    "1: movl %edx, 4(%ebx)\n"
    "  movl %ebp, %esi\n"
    "2: cmpl _sp_lo, %esi\n"
    "  jb 3f\n"
    "  cmpl _sp_hi, %esi\n"
    "  ja 3f\n"
    "  testl $3, %esi\n"
    "  jnz 3f\n"
    "  movl 4(%esi), %eax\n"
    "  movl %eax, 4(%ebx,%ecx,4)\n"
    "  incl %ecx\n"
    "  cmpl $32, %ecx\n"
    "  jae 3f\n"
    "  movl (%esi), %eax\n"
    "  cmpl %esi, %eax\n"
    "  jbe 3f\n"
    "  movl %eax, %esi\n"
    "  jmp 2b\n"
    "3: movl %ecx, (%ebx)\n"
    "  leal 1(%edi,%ecx), %edi\n"
    "  movl %edi, _sp_n\n"
    "  incl _sp_samples\n"
    "  jmp 9f\n"
    "8: incl _sp_dropped\n"
    "9: movb $0x0C, %al\n"                 // ack the RTC: read register C
    "  outb %al, $0x70\n"
    "  inb $0x71, %al\n"
    "  movb $0x20, %al\n"
    "  outb %al, $0xA0\n"
    "  outb %al, $0x20\n"
    "  popl %edi\n"
    "  popl %esi\n"
    "  popl %edx\n"
    "  popl %ecx\n"
    "  popl %ebx\n"
    "  popl %ds\n"
    "  popl %eax\n"
    "  iret\n"
    ".globl _sp_isr_end\n"
    "_sp_isr_end: ret\n"
    // the known chain: a calls b calls c, each with a frame; c spins
    ".globl _sp_busy_a\n"
    "_sp_busy_a: pushl %ebp\n  movl %esp, %ebp\n  pushl 8(%ebp)\n  call _sp_busy_b\n  leave\n  ret\n"
    ".globl _sp_busy_b\n"
    "_sp_busy_b: pushl %ebp\n  movl %esp, %ebp\n  pushl 8(%ebp)\n  call _sp_busy_c\n  leave\n  ret\n"
    ".globl _sp_busy_c\n"
    "_sp_busy_c: pushl %ebp\n  movl %esp, %ebp\n  movl 8(%ebp), %ecx\n"
    "4: incl _sp_ctr\n  decl %ecx\n  jnz 4b\n  leave\n  ret\n"
    ".globl _sp_busy_end\n"
    "_sp_busy_end: ret\n"
);

using namespace AGS::Common;

enum { kMaxTicks = 16384 };
static uint32_t sp_words = 0;
extern "C" unsigned short __djgpp_ds_alias;
static bool sp_on = false;
static __dpmi_paddr sp_old;
static unsigned char sp_a = 0, sp_b = 0, sp_ms = 0, sp_mm = 0;
static int sp_hz = 0;
static uint32_t sp_mark[kMaxTicks];
static uint32_t sp_first = 0, sp_nmark = 0;

static unsigned char cmos_rd(unsigned char r) { outportb(0x70, r); return inportb(0x71); }
static void cmos_wr(unsigned char r, unsigned char v) { outportb(0x70, r); outportb(0x71, v); }

static void sp_uninstall()
{
    if (!sp_on) return;
    disable();
    cmos_wr(0x8B, sp_b);
    cmos_wr(0x8A, sp_a);
    (void)cmos_rd(0x0C);
    // only the two mask bits the install cleared (0306 v8: writing back whole registers re-masked the SB's IRQ)
    outportb(0xA1, (unsigned char)((inportb(0xA1) & ~0x01) | (sp_ms & 0x01)));
    outportb(0x21, (unsigned char)((inportb(0x21) & ~0x04) | (sp_mm & 0x04)));
    __dpmi_set_protected_mode_interrupt_vector(0x70, &sp_old);
    enable();
    sp_on = false;
}

// each start-up step goes to a file at once: stdout is lost if a later step hangs
static void step(const char *fmt, unsigned long a = 0, unsigned long b = 0, unsigned long c = 0, unsigned long d = 0)
{
    FILE *f = fopen("PROFSTEP.TXT", "ab");
    if (!f) return;
    fprintf(f, fmt, a, b, c, d);
    fputs("\r\n", f);
    fclose(f);
}

// The clock chip and the BIOS memory figures, before and after (lab 01MADKDJ3D): nothing here may change.
// Only registers A and B are ever written, and both are put back.
static void clock_state(const char *when)
{
    disable();
    const unsigned a = cmos_rd(0x0A) & 0x7F, b = cmos_rd(0x0B), d = cmos_rd(0x0D);   // A bit 7 = update in progress
    const unsigned lo = cmos_rd(0x17) | (cmos_rd(0x18) << 8), hi = cmos_rd(0x30) | (cmos_rd(0x31) << 8);
    enable();
    __dpmi_regs r = {};
    r.x.ax = 0xE801;
    __dpmi_int(0x15, &r);
    time_t t = time(nullptr);
    char now[32];
    strftime(now, sizeof(now), "%Y-%m-%d %H:%M:%S", localtime(&t));
    step(when);
    step(now);
    step("  A=%02lx B=%02lx D=%02lx", a, b, d);
    step("  18:17=%04lx 31:30=%04lx E801 ax=%04lx bx=%04lx", lo, hi, r.x.ax, r.x.bx);
}

// A crash or Ctrl-Break ends the program without atexit: put the chip and the vector back first, then die as before.
static const int kSigs[] = { SIGINT, SIGABRT, SIGSEGV, SIGFPE, SIGILL, SIGTERM };
static void (*sp_oldsig[6])(int);
static void sp_on_signal(int sig)
{
    sp_uninstall();
    for (int i = 0; i < 6; ++i)
        if (kSigs[i] == sig) signal(sig, sp_oldsig[i]);
    raise(sig);
}

void dos_stackprof_start()
{
    const char *e = getenv("DOSAGS_STACKPROF");
    if (!e || atoi(e) <= 0) return;
    const int want = atoi(e);
    const int rate = want >= 2048 ? 5 : want >= 1024 ? 6 : 7;
    sp_hz = 32768 >> (rate - 1);

    clock_state("clock before");
    __dpmi_raddr rm;
    __dpmi_get_real_mode_interrupt_vector(0x70, &rm);
    __dpmi_get_protected_mode_interrupt_vector(0x70, &sp_old);
    sp_app_cs = (uint16_t)_my_cs();
    step("vectors rm=%04lx pm_sel=%04lx cs=%04lx", rm.segment, sp_old.selector, sp_app_cs);
    if (rm.segment != 0xF000 || sp_old.selector == sp_app_cs)
    {
        Debug::Printf(kDbgMsg_Error, "DOS-PORT stackprof REFUSED: IRQ8 already hooked (rm %04x:%04x)", rm.segment, rm.offset16);
        exit(3);
    }
    const char *mb = getenv("DOSAGS_STACKPROF_MB");
    const uint32_t bytes = (uint32_t)((mb && atoi(mb) > 0) ? atoi(mb) : 4) << 20;
    const unsigned long phys = _go32_dpmi_remaining_physical_memory();
    step("free_phys=%lu before a buffer of %lu", phys, bytes);
    if (phys < bytes + (6u << 20))
    {
        step("REFUSED: too little physical memory");
        Debug::Printf(kDbgMsg_Error, "DOS-PORT stackprof REFUSED: %lu bytes of physical memory left", phys);
        return;                                     // the game runs on, unprofiled
    }
    sp_words = bytes / 4;
    sp_buf = (uint32_t *)calloc(sp_words, sizeof(uint32_t));
    if (!sp_buf)
    {
        step("REFUSED: no memory for the buffer");
        return;
    }
    step("buffer %08lx free_phys=%lu", (unsigned long)sp_buf, _go32_dpmi_remaining_physical_memory());
    sp_cap = sp_words - 40;
    sp_lo = __djgpp_stack_limit;
    // crt0 takes the larger of _stklen and the stub header's minstack (this port sets it with stubedit)
    const uint32_t stk = _stubinfo->minstack > _stklen ? _stubinfo->minstack : _stklen;
    sp_hi = __djgpp_stack_limit + stk - 8;
    step("stack %08lx-%08lx", sp_lo, sp_hi);
    unsigned bad = 0;
    bad += _go32_dpmi_lock_code((void *)sp_isr, (char *)sp_isr_end - (char *)sp_isr + 16) != 0;
    bad += _go32_dpmi_lock_data(sp_buf, sp_words * sizeof(uint32_t)) != 0;
    bad += _go32_dpmi_lock_data((void *)sp_lo, stk) != 0;
    void *const v[] = { (void *)&sp_ticks, (void *)&sp_n, (void *)&sp_samples, (void *)&sp_dropped, &sp_buf, &sp_cap,
                        &sp_lo, &sp_hi, &sp_app_cs, (void *)&__djgpp_ds_alias };
    for (void *p : v) bad += _go32_dpmi_lock_data(p, 4) != 0;
    step("locks refused=%lu free_phys=%lu", bad, _go32_dpmi_remaining_physical_memory());
    if (bad)
    {
        Debug::Printf(kDbgMsg_Error, "DOS-PORT stackprof REFUSED: %u of 13 locks failed", bad);
        return;
    }
    step("locked");
    __dpmi_paddr nw;
    nw.offset32 = (unsigned long)sp_isr;
    nw.selector = (unsigned short)sp_app_cs;
    disable();
    sp_a = cmos_rd(0x8A);
    sp_b = cmos_rd(0x8B);
    sp_ms = inportb(0xA1);
    sp_mm = inportb(0x21);
    __dpmi_set_protected_mode_interrupt_vector(0x70, &nw);
    cmos_wr(0x8A, (unsigned char)((sp_a & 0xF0) | rate));
    cmos_wr(0x8B, (unsigned char)(sp_b | 0x40));
    (void)cmos_rd(0x0C);
    outportb(0xA1, (unsigned char)(sp_ms & ~0x01));
    outportb(0x21, (unsigned char)(sp_mm & ~0x04));
    enable();
    sp_on = true;
    atexit(sp_uninstall);
    for (int i = 0; i < 6; ++i) sp_oldsig[i] = signal(kSigs[i], sp_on_signal);
    if (getenv("DOSAGS_STACKPROF_CRASH")) raise(atoi(getenv("DOSAGS_STACKPROF_CRASH")));   // tests the line above
    step("installed ticks=%lu samples=%lu words=%lu", sp_ticks, sp_samples, sp_n);

    const uint32_t n0 = sp_n;
    const uclock_t u0 = uclock();
    while (uclock() - u0 < UCLOCKS_PER_SEC / 2) sp_busy_a(20000);
    const uint32_t n1 = sp_n;
    const uint32_t a = (uint32_t)sp_busy_a, b = (uint32_t)sp_busy_b, c = (uint32_t)sp_busy_c, z = (uint32_t)sp_busy_end;
    uint32_t in_c = 0, chain = 0, all = 0;
    for (uint32_t i = n0; i < n1; i += sp_buf[i] + 1)
    {
        const uint32_t d = sp_buf[i], *f = &sp_buf[i + 1];
        all++;
        if (f[0] >= c + 3 && f[0] < z)      // past c's prologue
        {
            in_c++;
            if (d >= 3 && f[1] >= b && f[1] < c && f[2] >= a && f[2] < b) chain++;
        }
    }
    step("validation samples=%lu in_loop=%lu chain_ok=%lu", all, in_c, chain);
    Debug::Printf(kDbgMsg_Info, "DOS-PORT stackprof validation hz=%d samples=%lu in_loop=%lu chain_ok=%lu stack=[%08lx,%08lx]",
        sp_hz, (unsigned long)all, (unsigned long)in_c, (unsigned long)chain, (unsigned long)sp_lo, (unsigned long)sp_hi);
    if (all < 50 || in_c * 10 < all * 8 || chain * 10 < in_c * 9)
    {
        sp_uninstall();
        Debug::Printf(kDbgMsg_Error, "DOS-PORT stackprof HARD STOP: the known call chain did not come back");
        exit(4);
    }
    disable();
    sp_n = 0; sp_samples = 0; sp_dropped = 0; sp_ticks = 0;
    enable();
}

void dos_stackprof_tick(unsigned lc)
{
    if (!sp_on) return;
    if (sp_nmark == 0) sp_first = lc;
    if (lc < sp_first || lc - sp_first >= kMaxTicks) return;
    // a restored game may jump the counter: ticks never seen keep the index of the next one seen
    while (sp_nmark <= lc - sp_first) sp_mark[sp_nmark++] = sp_n;
}

void dos_stackprof_stop()
{
    if (!sp_on) return;
    sp_uninstall();
    clock_state("clock after");
    Debug::Printf(kDbgMsg_Info, "DOS-PORT stackprof hz=%d ticks=%lu samples=%lu dropped=%lu words=%lu marks=%lu",
        sp_hz, (unsigned long)sp_ticks, (unsigned long)sp_samples, (unsigned long)sp_dropped, (unsigned long)sp_n, (unsigned long)sp_nmark);
    FILE *f = fopen("STACKS.BIN", "wb");
    if (!f) return;
    const uint32_t hdr[8] = { 0x504B5453u, 1u, (uint32_t)sp_hz, sp_ticks, sp_samples, sp_dropped, sp_n, sp_nmark };
    fwrite(hdr, sizeof(hdr), 1, f);
    fwrite(&sp_first, 4, 1, f);
    fwrite(sp_mark, 4, sp_nmark, f);
    fwrite(sp_buf, 4, sp_n, f);
    fclose(f);
}
#endif
