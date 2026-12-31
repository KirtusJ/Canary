#!/usr/bin/env python3
"""The judge once more, with something between it and every function: each call runs on a stack of its own that was painted before, and with marks in the
registers that a function has to give back. Afterwards: did it go deeper than `canary show` says, are the registers as they were?
usage: around.py CANARY DIRECTORY x86-64|arm64     DIRECTORY was made by build.sh. Makes DIRECTORY/judge_around"""
import os, re, subprocess, sys, tempfile
canary, d, processor = sys.argv[1:4]; here = os.path.dirname(os.path.abspath(__file__)); arm = processor == "arm64"; pre = "aarch64-linux-gnu-" if arm else ""
names = sorted(f[:-4] for f in os.listdir(here + "/..") if f.endswith(".txt")); deep = {}
for n in names:
    name = None
    for l in subprocess.check_output([canary, "show", f"{d}/{n}.canary"], text=True).splitlines():
        if l.startswith("fn "): name = l[3:].split("(")[0]
        q = re.match(r"  # \d+ bytes, .*", l)
        if q and name.startswith("canary_"): s = re.search(r"up to (\d+) bytes of stack", l); deep[name] = int(s[1]) if s else 0
X = """
.globl {0}
{0}:
        push rbp
        push rbx
        push r12
        push r13
        push r14
        push r15
        sub rsp, 8
        mov [rip + back_], rsp
        lea rsp, [rip + stack_ + 65536]
        mov rbx, 0x1111111111111111
        mov rbp, 0x2222222222222222
        mov r12, 0x3333333333333333
        mov r13, 0x4444444444444444
        mov r14, 0x5555555555555555
        mov r15, 0x6666666666666666
        call real_{0}
        mov r10, [rip + back_]
        lea r11, [rip + stack_ + 65536]
        cmp rsp, r11
        jne 9f
        mov rsp, r10
        mov r11, 0x1111111111111111
        xor rbx, r11
        shl r11, 1
        xor rbp, r11
        or rbx, rbp
        mov r11, 0x3333333333333333
        xor r12, r11
        or rbx, r12
        mov r11, 0x4444444444444444
        xor r13, r11
        or rbx, r13
        mov r11, 0x5555555555555555
        xor r14, r11
        or rbx, r14
        mov r11, 0x6666666666666666
        xor r15, r11
        or rbx, r15
        jne 9f
        push rax
        sub rsp, 24
        movups [rsp], xmm0
        lea rdi, [rip + name_{0}]
        mov esi, {1}
        call after_
        movups xmm0, [rsp]
        add rsp, 24
        pop rax
        add rsp, 8
        pop r15
        pop r14
        pop r13
        pop r12
        pop rbx
        pop rbp
        ret
9:      mov rsp, r10
        lea rdi, [rip + name_{0}]
        call broken_
name_{0}: .asciz "{0}"
"""
def words(op, regs): return "".join(f"        {op} {a}, {b}, [sp, #{16 * i}]\n" for i, (a, b) in enumerate(regs))
KEPT = [(f"x{r}", f"x{r + 1}") for r in range(19, 29, 2)] + [("x29", "x30")] + [(f"d{r}", f"d{r + 1}") for r in range(8, 15, 2)]
A = """
.globl {0}
.balign 4
{0}:
        sub sp, sp, #160
""" + words("stp", KEPT) + """        adrp x16, back_
        mov x17, sp
        str x17, [x16, :lo12:back_]
        adrp x16, stack_ + 65536
        add x16, x16, :lo12:stack_ + 65536
        mov sp, x16
""" + "".join(f"        mov x{r}, #{r * 257}\n" for r in range(19, 30)) + "".join(f"        fmov d{r}, x{r + 11}\n" for r in range(8, 16)) + """        bl real_{0}
        mov x17, sp
        adrp x16, stack_ + 65536
        add x16, x16, :lo12:stack_ + 65536
        cmp x16, x17
        adrp x16, back_
        ldr x16, [x16, :lo12:back_]
        mov sp, x16
        b.ne 9f
""" + "".join(f"        mov x17, #{r * 257}\n        cmp x{r}, x17\n        b.ne 9f\n" for r in range(19, 30)) + "".join(f"        mov x17, #{(r + 11) * 257}\n        fmov x16, d{r}\n        cmp x16, x17\n        b.ne 9f\n" for r in range(8, 16)) + """        str x0, [sp, #-32]!
        str q0, [sp, #16]
        adr x0, name_{0}
        mov w1, #{1}
        bl after_
        ldr q0, [sp, #16]
        ldr x0, [sp], #32
""" + words("ldp", KEPT) + """        add sp, sp, #160
        ret
9:      adr x0, name_{0}
        bl broken_
name_{0}: .asciz "{0}"
.balign 4
"""
HEAD = ("" if arm else ".intel_syntax noprefix\n") + '.section .note.GNU-stack,"",%progbits\n' + (".bss\n.balign 4096\n.globl stack_, back_\nstack_: .skip 69632\nback_: .skip 8\n.text\n")
C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern unsigned char stack_[69632]; static struct { const char *name; int most, said; } seen[256];
__attribute__((constructor)) static void paint(void) { memset(stack_, 0x5c, sizeof stack_); }
void broken_(const char *name) { printf("WRONG: %s did not give back the stack pointer or a register\n", name); exit(1); }
__attribute__((destructor)) static void tell(void) { int n = 0, less = 0; for (int i = 0; i < 256 && seen[i].name; i++) { n++; if (seen[i].most < seen[i].said) { less++; printf("%s used %d of %d bytes of stack\n", seen[i].name, seen[i].most, seen[i].said); } } printf("%d functions gave back all registers and stayed on their stack; %d of them used all of it\n", n, n - less); }
/* How deep it went: the lowest byte that is not as it was painted. The call itself puts 8 bytes there on x86-64. */
void after_(const char *name, int said) {
    static const int own = OWN; unsigned char *top = stack_ + 65536, *p = top - 8192; while (p < top && *p == 0x5c) p++; for (unsigned char *q = stack_; q < p; q += 4096) if (*q != 0x5c) { p = q; break; }
    int deep = (int)(top - p) - own; if (deep < 0) deep = 0; memset(p, 0x5c, (size_t)(top - p)); for (int i = 0; i < 4096; i++) if (top[i] != 0x5c) broken_(name);
    if (deep > said) { printf("WRONG: %s used %d bytes of stack, %d were said\n", name, deep, said); exit(1); }
    for (int i = 0; i < 256; i++) { if (!seen[i].name) { seen[i].name = name; seen[i].said = said; } if (!strcmp(seen[i].name, name)) { if (deep > seen[i].most) seen[i].most = deep; return; } }
}
"""
with tempfile.TemporaryDirectory() as t:
    open(t + "/s.s", "w").write(HEAD + "".join((A if arm else X).format(n, k) for n, k in deep.items())); open(t + "/c.c", "w").write(C); open(t + "/names", "w").write("".join(f"{n} real_{n}\n" for n in deep))
    for n in names: subprocess.check_call([pre + "objcopy", "--redefine-syms=" + t + "/names", f"{d}/{n}.o", f"{t}/{n}.o"])
    old = os.path.exists(d + "/old.o"); flags = ["-std=gnu11", "-O1", "-ffp-contract=off", "-w", "-no-pie"] + (["-static"] if arm else []) + (["-DOLD"] if old else [])
    subprocess.check_call([pre + "gcc", *flags, "-DOWN=" + ("0" if arm else "8"), here + "/judge.c", d + "/plain.o", t + "/s.s", t + "/c.c", *[f"{t}/{n}.o" for n in names], *([d + "/old.o"] if old else []), "-lm", "-o", d + "/judge_around"])
