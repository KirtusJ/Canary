.intel_syntax noprefix
sum8:
    xor eax, eax
    xor rcx, rcx
    pxor xmm0, xmm0
    pxor xmm2, xmm2
    cmp rsi, 16
    jb tail
    mov r8, rsi
    sub r8, 16
vec:
    cmp rcx, r8
    ja vecdone
    movdqu xmm1, xmmword ptr [rdi+rcx]
    psadbw xmm1, xmm0
    paddq xmm2, xmm1
    add rcx, 16
    jmp vec
vecdone:
    movq rax, xmm2
    psrldq xmm2, 8
    movq rdx, xmm2
    add rax, rdx
tail:
    cmp rcx, rsi
    jae done
    movzx edx, byte ptr [rdi+rcx]
    add rax, rdx
    inc rcx
    jmp tail
done:
    ret
