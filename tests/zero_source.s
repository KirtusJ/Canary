# bsf and bsr with a source of 0 leave the whole register as it was, also its upper 32 bits (issue 2).
# Here rax comes from the caller, so after `bsf eax, edx` with edx = 0 it can be anything, and the load can go anywhere.
.intel_syntax noprefix
.text
# u32 peek(const u8 *a, size_t n, u32 c)
.section .text.peek,"ax"
.globl peek
.type peek, @function
peek:
    bsf eax, edx
    cmp eax, esi
    jae 1f
    movzx eax, byte ptr [rdi + rax]
    ret
1:  xor eax, eax
    ret
.size peek, .-peek
