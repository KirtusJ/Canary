# Blocks that go on to one another, and back to an earlier one: what a chain of conditions with `continued` comes down to.
# Nothing here is a loop with a counter of its own. That it ends has to be found in the numbers.
.intel_syntax noprefix
.text
# u64 chain(const u32 *a, size_t n, u32 budget): each block looks at a number and decides which block goes on.
.section .text.chain,"ax"
.globl chain
.type chain, @function
chain:
    xor eax, eax
    test rsi, rsi
    je 9f
1:  # even or odd?
    sub edx, 1
    jb 9f
    mov ecx, edx
    and ecx, 1
    je 2f
    jmp 3f
2:  # add the first, and go back to the first block
    mov ecx, dword ptr [rdi]
    add rax, rcx
    jmp 1b
3:  # add the last. Two at once if there is something left, else back to the first block
    mov ecx, dword ptr [rdi + 4*rsi - 4]
    add rax, rcx
    sub edx, 1
    jb 9f
    test eax, eax
    jne 2b
    jmp 1b
9:  ret
.size chain, .-chain
# The same without the budget: it may go on for ever.
.section .text.endless,"ax"
.globl endless
.type endless, @function
endless:
    xor eax, eax
    test rsi, rsi
    je 9f
1:  mov ecx, eax
    and ecx, 1
    je 3f
2:  add rax, qword ptr [rip + 8f]
    jmp 1b
3:  mov ecx, dword ptr [rdi + 4*rsi - 4]
    add rax, rcx
    jne 2b
    jmp 1b
9:  ret
.size endless, .-endless
.section .rodata
.balign 8
8:  .quad 1
