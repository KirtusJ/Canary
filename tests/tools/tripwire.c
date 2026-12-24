/* Does the code that enters a function on ARM64 notice each register that must be kept? It is taken out of src/native.rs:
   tests/run.sh does that, for the Rust program itself cannot be built for ARM64 everywhere. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
struct registers { uint64_t stack, whole[8], parts[8], code, out, fraction, kept, sp; };
void canary_enter(struct registers *);
#define EACH(X) X(x19) X(x20) X(x21) X(x22) X(x23) X(x24) X(x25) X(x26) X(x27) X(x28) X(x29) X(d8) X(d9) X(d10) X(d11) X(d12) X(d13) X(d14) X(d15)
#define CODE(r) void set_##r(void);
EACH(CODE) void set_none(void);
#define SET_x(r) ".globl set_" #r "\nset_" #r ": mov " #r ", 5\n ret\n"
#define SET_d(r) ".globl set_" #r "\nset_" #r ": fmov " #r ", 1.0\n ret\n"
__asm__(".text\n.globl set_none\nset_none: ret\n" SET_x(x19) SET_x(x20) SET_x(x21) SET_x(x22) SET_x(x23) SET_x(x24) SET_x(x25) SET_x(x26) SET_x(x27) SET_x(x28) SET_x(x29) SET_d(d8) SET_d(d9) SET_d(d10) SET_d(d11) SET_d(d12) SET_d(d13) SET_d(d14) SET_d(d15));
static _Alignas(16) char stack[8192];
static int kept(void (*f)(void)) { struct registers r; memset(&r, 0, sizeof r); r.stack = (uint64_t)(stack + 4096); r.code = (uint64_t)f; canary_enter(&r); return r.kept == 1; }
int main(void) {
    int bad = 0, n = 0;
    if (!kept(set_none)) { bad++; puts("an alarm for nothing"); }
#define TRY(r) n++; if (kept(set_##r)) { bad++; puts(#r " was changed, and nobody noticed"); }
    EACH(TRY)
    printf("%d registers, %d wrong\n", n, bad);
    return bad > 0;
}
