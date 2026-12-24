/* Runs functions of the attacks on this x86-64 processor. For real.py: the same questions and answers as the gate for ARM64, page
   gate/arm64/README.md, with the registers rax rbx rcx rdx rsi rdi rbp rsp r8..r15 in the first 16 places, the flags in the last,
   xmm0..15 and mxcsr. Each case has a process of its own. No wall against bad intentions: it is for the attacks of this folder. */
#define _GNU_SOURCE
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <signal.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <sys/wait.h>
#include <ucontext.h>
#include <unistd.h>
#define CODE 0x1000000000ul
#define PIECE(k) (0x2000080000ul + (k) * 0x100000ul)
static uint32_t h[8]; static uint64_t in[34]; static uint8_t v[512], f[16], *mem; static struct { uint64_t r[34]; uint8_t v[512], f[16]; uint32_t sig, why; uint64_t at; uint8_t other[16]; } *out;
static uint8_t *answer; static int went;
static const int ORDER[16] = {REG_RAX, REG_RBX, REG_RCX, REG_RDX, REG_RSI, REG_RDI, REG_RBP, REG_RSP, REG_R8, REG_R9, REG_R10, REG_R11, REG_R12, REG_R13, REG_R14, REG_R15};
static void need(void *p, size_t n) { if (fread(p, 1, n, stdin) != n) { fprintf(stderr, "the question ends too early\n"); exit(2); } }
static void on(int sig, siginfo_t *i, void *c) {
    greg_t *g = ((ucontext_t *)c)->uc_mcontext.gregs; struct _libc_fpstate *x = ((ucontext_t *)c)->uc_mcontext.fpregs;
    if (!went) {
        went = 1; for (int k = 0; k < 16; k++) g[ORDER[k]] = in[k];
        g[REG_RIP] = CODE + in[32]; g[REG_EFL] = in[33]; memcpy(x->_xmm, v, 256); memcpy(&x->mxcsr, f, 4); return;
    }
    asm("cld"); for (int k = 0; k < 16; k++) out->r[k] = g[ORDER[k]];
    out->r[32] = g[REG_RIP] - CODE; out->r[33] = g[REG_EFL]; memcpy(out->v, x->_xmm, 256); memcpy(out->f, &x->mxcsr, 4); out->sig = sig; out->why = i->si_code; out->at = (uint64_t)i->si_addr;
    for (uint32_t k = 0; k < h[3]; k++) if (h[4]) memcpy(answer + k * h[4], (void *)(h[5] >> (k + 4) & 1 ? PIECE(k) : PIECE(k) + 65536 - h[4]), h[4]);
    _exit(0);
}
static void child(uint8_t *code) {
    void *p = mmap((void *)CODE, 65536, 3, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0); if (p != (void *)CODE) _exit(3);
    memset(p, 0xcc, 65536); memcpy(p, code, h[0]); mprotect(p, 65536, 5);
    for (uint32_t k = 0; k < h[3]; k++) {
        p = mmap((void *)PIECE(k), 65536, 3, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0); if (p != (void *)PIECE(k)) _exit(3);
        memset(p, 0x55, 65536); memcpy((uint8_t *)p + (h[5] >> (k + 4) & 1 ? 0 : 65536 - h[4]), mem + k * h[4], h[4]); if (!(h[5] >> k & 1)) mprotect(p, 65536, 1);
    }
    static uint8_t other[65536]; stack_t s = {.ss_sp = other, .ss_size = sizeof other}; sigaltstack(&s, 0);
    struct sigaction a = {.sa_sigaction = on, .sa_flags = SA_SIGINFO | SA_ONSTACK}; sigfillset(&a.sa_mask); int all[] = {SIGUSR1, SIGSEGV, SIGBUS, SIGILL, SIGFPE, SIGTRAP, SIGPROF, SIGSYS}; for (int k = 0; k < 8; k++) sigaction(all[k], &a, 0);
    /* a call of the system out of the code is a signal and nothing else */
    struct sock_filter w[] = {BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, instruction_pointer) + 4), BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, CODE >> 32, 0, 1), BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_TRAP), BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW)};
    struct sock_fprog q = {4, w}; if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) || syscall(SYS_seccomp, SECCOMP_SET_MODE_FILTER, 0, &q)) _exit(4);
    struct itimerval t = {.it_value = {h[2] / 1000, h[2] % 1000 * 1000}}; setitimer(ITIMER_PROF, &t, 0); raise(SIGUSR1); _exit(5);
}
int main(void) {
    out = mmap(0, 1 << 20, 3, MAP_SHARED | MAP_ANONYMOUS, -1, 0); answer = (uint8_t *)(out + 1); uint8_t head[16] = "CG01\1"; fwrite(head, 1, 16, stdout);
    while (fread(h, 1, 32, stdin) == 32) {
        if (h[0] > 65532 || h[3] > 4 || h[4] > 4096) return 2;
        uint8_t *code = malloc(h[0] + 1); need(code, h[0]); mem = malloc(4 * 4096);
        for (uint32_t n = 0; n < h[1]; n++) {
            need(in, 272); need(v, 512); need(f, 16); need(mem, h[3] * h[4]); memset(out, 0, 1 << 20); fflush(stdout); pid_t p = fork(); if (!p) child(code);
            int s; waitpid(p, &s, 0); if (!WIFEXITED(s) || WEXITSTATUS(s)) { fprintf(stderr, "a case ended with %x\n", s); out->sig = 99; }
            fwrite(out, 1, sizeof *out, stdout); fwrite(answer, 1, h[3] * h[4], stdout);
        }
        free(code); free(mem);
    }
    return 0;
}
