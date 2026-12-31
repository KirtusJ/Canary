/* Runs a few x86-64 instructions with given registers, flags and memory, and says what came out. For truth.py.
   gcc -O1 -shared -fPIC native.c -o native.so */
#define _GNU_SOURCE
#include <setjmp.h>
#include <signal.h>
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <ucontext.h>
typedef struct { uint64_t r[16], flags, vec[32]; } State;
static uint8_t *code; static sigjmp_buf back; static volatile int fault; static State *now;
static void on(int s, siginfo_t *i, void *c) { (void)i; (void)c; fault = s; siglongjmp(back, 1); }
extern void enter(State *, void *);
__asm__(".text\n.global enter\nenter:\n push %rbx\n push %rbp\n push %r12\n push %r13\n push %r14\n push %r15\n sub $24,%rsp\n mov %rdi,(%rsp)\n mov %rsi,8(%rsp)\n"
" mov %rsp,saved(%rip)\n"
" movdqu 136(%rdi),%xmm0\n movdqu 152(%rdi),%xmm1\n movdqu 168(%rdi),%xmm2\n movdqu 184(%rdi),%xmm3\n movdqu 200(%rdi),%xmm4\n movdqu 216(%rdi),%xmm5\n movdqu 232(%rdi),%xmm6\n movdqu 248(%rdi),%xmm7\n"
" push 128(%rdi)\n popfq\n"
" mov 0(%rdi),%rax\n mov 8(%rdi),%rcx\n mov 16(%rdi),%rdx\n mov 24(%rdi),%rbx\n mov 40(%rdi),%rbp\n mov 48(%rdi),%rsi\n mov 64(%rdi),%r8\n mov 72(%rdi),%r9\n mov 80(%rdi),%r10\n mov 88(%rdi),%r11\n mov 96(%rdi),%r12\n mov 104(%rdi),%r13\n mov 112(%rdi),%r14\n mov 120(%rdi),%r15\n mov 56(%rdi),%rdi\n"
" call *8(%rsp)\n"
" mov %rdi,16(%rsp)\n mov (%rsp),%rdi\n mov %rax,0(%rdi)\n pushfq\n pop %rax\n mov %rax,128(%rdi)\n mov 16(%rsp),%rax\n mov %rax,56(%rdi)\n"
" mov %rcx,8(%rdi)\n mov %rdx,16(%rdi)\n mov %rbx,24(%rdi)\n mov %rbp,40(%rdi)\n mov %rsi,48(%rdi)\n mov %r8,64(%rdi)\n mov %r9,72(%rdi)\n mov %r10,80(%rdi)\n mov %r11,88(%rdi)\n mov %r12,96(%rdi)\n mov %r13,104(%rdi)\n mov %r14,112(%rdi)\n mov %r15,120(%rdi)\n"
" cld\n add $24,%rsp\n pop %r15\n pop %r14\n pop %r13\n pop %r12\n pop %rbp\n pop %rbx\n ret\n"
".local saved\n.comm saved,8\n");
int start(void) {
    static uint8_t alt[65536]; stack_t a = { .ss_sp = alt, .ss_size = sizeof alt }; sigaltstack(&a, 0);
    code = mmap(0, 4096, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    return code == MAP_FAILED;
}
/* A page to write with pages that nobody may touch on both sides */
uint8_t *page(void) { uint8_t *p = mmap(0, 3 * 4096, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0); mprotect(p + 4096, 4096, PROT_READ | PROT_WRITE); return p + 4096; }
int run(State *s, const uint8_t *c, int n) {
    struct sigaction h = { .sa_flags = SA_SIGINFO | SA_ONSTACK | SA_NODEFER }, old[5]; int all[] = { SIGILL, SIGFPE, SIGSEGV, SIGBUS, SIGTRAP };
    h.sa_sigaction = on; for (int i = 0; i < 5; i++) sigaction(all[i], &h, &old[i]);
    memcpy(code, c, n); code[n] = 0xc3; fault = 0; now = s;
    if (!sigsetjmp(back, 1)) enter(s, code);
    for (int i = 0; i < 5; i++) sigaction(all[i], &old[i], 0);
    return fault;
}
