/* Runs single ARM64 instructions for the test `arm`, on a real processor or on qemu-aarch64.
   aarch64-linux-gnu-gcc -O2 -static tests/tools/runner.c -o runner */
#define _GNU_SOURCE
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <ucontext.h>
#include <unistd.h>
#define PAGE 65536
#define AREA 0x2000000000ul
typedef struct { uint32_t word, write; int64_t to; uint64_t r[31], sp, nzcv, seed; } In;
typedef struct { uint64_t r[31], sp, nzcv, fault, jumped, kept; uint8_t part[3][4096]; } Out;
In in;
Out out;
uint64_t host[40];
uint8_t code[2 * PAGE] __attribute__((aligned(PAGE), section(".text#")));
extern void enter(void), leave_(void), jumped(void);
__asm__(".text\n.global enter\nenter:\n"
"  adrp x9, host\n add x9, x9, :lo12:host\n"
"  stp x19, x20, [x9]\n stp x21, x22, [x9, 16]\n stp x23, x24, [x9, 32]\n stp x25, x26, [x9, 48]\n stp x27, x28, [x9, 64]\n stp x29, x30, [x9, 80]\n"
"  mov x10, sp\n str x10, [x9, 96]\n stp d8, d9, [x9, 112]\n stp d10, d11, [x9, 128]\n stp d12, d13, [x9, 144]\n stp d14, d15, [x9, 160]\n"
"  adrp x0, in\n add x0, x0, :lo12:in\n"
"  ldr x1, [x0, 264]\n mov sp, x1\n ldr x1, [x0, 272]\n msr nzcv, x1\n add x0, x0, 16\n"
/* Vectors hold something known, the same for all */
"  ldp q0, q1, [x0]\n ldp q2, q3, [x0, 32]\n ldp q4, q5, [x0, 64]\n ldp q6, q7, [x0, 96]\n ldp q8, q9, [x0, 128]\n ldp q10, q11, [x0, 160]\n ldp q12, q13, [x0, 192]\n ldp q14, q15, [x0]\n"
"  ldp q16, q17, [x0]\n ldp q18, q19, [x0, 32]\n ldp q20, q21, [x0, 64]\n ldp q22, q23, [x0, 96]\n ldp q24, q25, [x0, 128]\n ldp q26, q27, [x0, 160]\n ldp q28, q29, [x0, 192]\n ldp q30, q31, [x0]\n"
"  ldp x2, x3, [x0, 16]\n ldp x4, x5, [x0, 32]\n ldp x6, x7, [x0, 48]\n ldp x8, x9, [x0, 64]\n ldp x10, x11, [x0, 80]\n ldp x12, x13, [x0, 96]\n ldp x14, x15, [x0, 112]\n ldp x16, x17, [x0, 128]\n"
"  ldp x18, x19, [x0, 144]\n ldp x20, x21, [x0, 160]\n ldp x22, x23, [x0, 176]\n ldp x24, x25, [x0, 192]\n ldp x26, x27, [x0, 208]\n ldp x28, x29, [x0, 224]\n ldr x30, [x0, 240]\n ldp x0, x1, [x0]\n"
"  b code + 65536\n"
".global jumped\njumped:\n"
"  fmov d31, x0\n fmov d30, x1\n adrp x0, out + 272\n add x0, x0, :lo12:out + 272\n mov x1, 1\n str x1, [x0]\n fmov x0, d31\n fmov x1, d30\n"
".global leave_\nleave_:\n"
"  fmov d31, x0\n adrp x0, out\n add x0, x0, :lo12:out\n"
"  stp x2, x3, [x0, 16]\n stp x4, x5, [x0, 32]\n stp x6, x7, [x0, 48]\n stp x8, x9, [x0, 64]\n stp x10, x11, [x0, 80]\n stp x12, x13, [x0, 96]\n stp x14, x15, [x0, 112]\n stp x16, x17, [x0, 128]\n"
"  stp x18, x19, [x0, 144]\n stp x20, x21, [x0, 160]\n stp x22, x23, [x0, 176]\n stp x24, x25, [x0, 192]\n stp x26, x27, [x0, 208]\n stp x28, x29, [x0, 224]\n str x30, [x0, 240]\n"
"  fmov x2, d31\n stp x2, x1, [x0]\n mov x1, sp\n str x1, [x0, 248]\n mrs x1, nzcv\n str x1, [x0, 256]\n"
/* What stands in v8 to v15 belongs to the caller. */
"  adrp x3, in + 16\n add x3, x3, :lo12:in + 16\n mov x4, 0\n"
"  ldp q16, q17, [x3, 128]\n eor v16.16b, v16.16b, v8.16b\n eor v17.16b, v17.16b, v9.16b\n orr v16.16b, v16.16b, v17.16b\n"
"  ldp q18, q19, [x3, 160]\n eor v18.16b, v18.16b, v10.16b\n eor v19.16b, v19.16b, v11.16b\n orr v18.16b, v18.16b, v19.16b\n orr v16.16b, v16.16b, v18.16b\n"
"  ldp q18, q19, [x3, 192]\n eor v18.16b, v18.16b, v12.16b\n eor v19.16b, v19.16b, v13.16b\n orr v18.16b, v18.16b, v19.16b\n orr v16.16b, v16.16b, v18.16b\n"
"  ldp q18, q19, [x3]\n eor v18.16b, v18.16b, v14.16b\n eor v19.16b, v19.16b, v15.16b\n orr v18.16b, v18.16b, v19.16b\n orr v16.16b, v16.16b, v18.16b\n"
"  umaxv b16, v16.16b\n umov w4, v16.b[0]\n str x4, [x0, 280]\n"
"  adrp x9, host\n add x9, x9, :lo12:host\n ldr x10, [x9, 96]\n mov sp, x10\n"
"  ldp x19, x20, [x9]\n ldp x21, x22, [x9, 16]\n ldp x23, x24, [x9, 32]\n ldp x25, x26, [x9, 48]\n ldp x27, x28, [x9, 64]\n ldp x29, x30, [x9, 80]\n"
"  ldp d8, d9, [x9, 112]\n ldp d10, d11, [x9, 128]\n ldp d12, d13, [x9, 144]\n ldp d14, d15, [x9, 160]\n ret\n");

static volatile int inside;
static void on_fault(int s, siginfo_t *i, void *c) {
    (void)i;
    if (!inside) { static const char m[] = "the test itself failed\n"; if (write(2, m, sizeof m - 1)) {} _exit(1); }
    out.fault = (uint64_t)s;
    ((ucontext_t *)c)->uc_mcontext.pc = (uint64_t)leave_;
}
static uint64_t mix(uint64_t x) { x ^= x >> 31; x *= 0x9E3779B97F4A7C15u; x ^= x >> 29; x *= 0xBF58476D1CE4E5B9u; return x ^ x >> 32; }
static void branch(uint32_t *at, void (*to)(void)) { *at = 0x14000000 | ((uint32_t)(((uint8_t *)to - (uint8_t *)at) >> 2) & 0x3ffffff); }
int main(void) {
    static uint8_t alt[PAGE];
    stack_t a = { .ss_sp = alt, .ss_size = sizeof alt };
    sigaltstack(&a, 0);
    struct sigaction h = { .sa_flags = SA_SIGINFO | SA_ONSTACK | SA_NODEFER };
    h.sa_sigaction = on_fault;
    int all[] = { SIGILL, SIGTRAP, SIGBUS, SIGSEGV, SIGFPE };
    for (int i = 0; i < 5; i++) sigaction(all[i], &h, 0);
    if (mprotect(code, sizeof code, 7)) { perror("code"); return 1; }
    uint8_t *area = mmap((void *)AREA, 12 * PAGE, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0);
    if (area != (uint8_t *)AREA) { perror("area"); return 1; }
    /* The first and the last bytes of a page nobody may leave, and a stack */
    uint8_t *part[3] = { area + PAGE, area + 2 * PAGE - 4096, area + 9 * PAGE };
    uint32_t *mid = (uint32_t *)(code + PAGE);
    for (uint32_t i = 0; i < 512; i++) ((uint64_t *)(code + PAGE + 8192))[i] = mix(i + 1);
    uint64_t start = (uint64_t)mid;
    fwrite(&start, 8, 1, stdout);
    fflush(stdout);
    while (fread(&in, sizeof in, 1, stdin) == 1) {
        memset(&out, 0, sizeof out);
        mprotect(area + PAGE, PAGE, 3);
        mprotect(area + 9 * PAGE, PAGE, 3);
        for (int p = 0; p < 3; p++) for (int i = 0; i < 4096; i += 8) *(uint64_t *)(part[p] + i) = mix((uint64_t)(part[p] + i) ^ in.seed);
        if (!in.write) { mprotect(area + PAGE, PAGE, 1); }
        for (int i = -512; i < 512; i++) mid[i] = 0;
        mid[0] = in.word;
        branch(mid + 1, leave_);
        if (in.to) branch(mid + in.to / 4, jumped);
        __builtin___clear_cache((char *)(mid - 512), (char *)(mid + 512));
        inside = 1;
        enter();
        inside = 0;
        for (int p = 0; p < 3; p++) memcpy(out.part[p], part[p], 4096);
        fwrite(&out, sizeof out, 1, stdout);
        fflush(stdout);
    }
    return 0;
}
