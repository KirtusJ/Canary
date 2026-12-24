# Sources of the bytes for x86-64 in library/given.txt. given.py assembles them. Inputs: rdi rsi rdx rcx, xmm0.
.intel_syntax noprefix
.text
.globl canary_crc32c_ni
canary_crc32c_ni:               # start, a, n
        mov eax, edi
        not eax
        xor ecx, ecx
        cmp rdx, 8
        jb 2f
        lea r8, [rdx - 8]
1:      crc32 rax, qword ptr [rsi + rcx]
        add rcx, 8
        cmp rcx, r8
        jbe 1b
2:      cmp rcx, rdx
        jae 4f
3:      crc32 eax, byte ptr [rsi + rcx]
        add rcx, 1
        cmp rcx, rdx
        jb 3b
4:      not eax
        ret

.macro FOUR m, i                # four rounds with the words in m
        movdqu xmm0, [rcx + 4*(\i)]
        paddd xmm0, \m
        sha256rnds2 xmm2, xmm1
        pshufd xmm0, xmm0, 0x0e
        sha256rnds2 xmm1, xmm2
.endm
.macro NEXT m, n, o, l          # m := the four words after l
        sha256msg1 \m, \n
        movdqa xmm8, \l
        palignr xmm8, \o, 4
        paddd \m, xmm8
        sha256msg2 \m, \l
.endm
.globl sha_ni
sha_ni:                         # state, a, blocks, k
        movdqu xmm1, [rdi]
        movdqu xmm2, [rdi + 16]
        pshufd xmm1, xmm1, 0xb1
        pshufd xmm2, xmm2, 0x1b
        movdqa xmm3, xmm1
        palignr xmm1, xmm2, 8   # a b e f
        pblendw xmm2, xmm3, 0xf0 # c d g h
        movabs rax, 0x0405060700010203
        movq xmm7, rax
        movabs rax, 0x0c0d0e0f08090a0b
        movq xmm3, rax
        punpcklqdq xmm7, xmm3
        xor r8d, r8d
1:      cmp r8, rdx
        jae 2f
        mov r9, r8
        shl r9, 6
        movdqa xmm9, xmm1
        movdqa xmm10, xmm2
        movdqu xmm3, [rsi + r9]
        movdqu xmm4, [rsi + r9 + 16]
        movdqu xmm5, [rsi + r9 + 32]
        movdqu xmm6, [rsi + r9 + 48]
        pshufb xmm3, xmm7
        pshufb xmm4, xmm7
        pshufb xmm5, xmm7
        pshufb xmm6, xmm7
        FOUR xmm3, 0
        FOUR xmm4, 4
        FOUR xmm5, 8
        FOUR xmm6, 12
        .irp i, 16, 32, 48
        NEXT xmm3, xmm4, xmm5, xmm6
        FOUR xmm3, \i
        NEXT xmm4, xmm5, xmm6, xmm3
        FOUR xmm4, \i+4
        NEXT xmm5, xmm6, xmm3, xmm4
        FOUR xmm5, \i+8
        NEXT xmm6, xmm3, xmm4, xmm5
        FOUR xmm6, \i+12
        .endr
        paddd xmm1, xmm9
        paddd xmm2, xmm10
        add r8, 1
        jmp 1b
2:      pshufd xmm1, xmm1, 0x1b # f e b a
        pshufd xmm2, xmm2, 0xb1 # d c h g
        movdqa xmm3, xmm1
        pblendw xmm1, xmm2, 0xf0
        palignr xmm2, xmm3, 8
        movdqu [rdi], xmm1
        movdqu [rdi + 16], xmm2
        ret

.macro CLEAR
        .irp r, 0, 1, 2, 3, 4, 5, 6, 7
        xorps xmm\r, xmm\r
        .endr
.endm
.macro JOIN add                 # (p + q) + (r + s) for both halves: xmm0, xmm1
        \add xmm0, xmm2
        \add xmm1, xmm3
        \add xmm4, xmm6
        \add xmm5, xmm7
        \add xmm0, xmm4
        \add xmm1, xmm5
.endm
.globl canary_sum_f64_v
canary_sum_f64_v:               # a, n
        CLEAR
        xor eax, eax
        cmp rsi, 16
        jb 2f
        lea rcx, [rsi - 16]
1:
        .irp r, 0, 1, 2, 3, 4, 5, 6, 7
        movupd xmm8, [rdi + 8*rax + 16*\r]
        addpd xmm\r, xmm8
        .endr
        add rax, 16
        cmp rax, rcx
        jbe 1b
2:      JOIN addpd
        xorps xmm2, xmm2
        addsd xmm2, xmm0
        unpckhpd xmm0, xmm0
        addsd xmm2, xmm0
        addsd xmm2, xmm1
        unpckhpd xmm1, xmm1
        addsd xmm2, xmm1
        movaps xmm0, xmm2
3:      cmp rax, rsi
        jae 4f
        addsd xmm0, qword ptr [rdi + 8*rax]
        add rax, 1
        jmp 3b
4:      ret

.globl canary_dot_f64_v
canary_dot_f64_v:               # a, b, n
        CLEAR
        xor eax, eax
        cmp rdx, 16
        jb 2f
        lea rcx, [rdx - 16]
1:
        .irp r, 0, 1, 2, 3, 4, 5, 6, 7
        movupd xmm8, [rdi + 8*rax + 16*\r]
        movupd xmm9, [rsi + 8*rax + 16*\r]
        mulpd xmm8, xmm9
        addpd xmm\r, xmm8
        .endr
        add rax, 16
        cmp rax, rcx
        jbe 1b
2:      JOIN addpd
        xorps xmm2, xmm2
        addsd xmm2, xmm0
        unpckhpd xmm0, xmm0
        addsd xmm2, xmm0
        addsd xmm2, xmm1
        unpckhpd xmm1, xmm1
        addsd xmm2, xmm1
        movaps xmm0, xmm2
3:      cmp rax, rdx
        jae 4f
        movsd xmm1, qword ptr [rdi + 8*rax]
        mulsd xmm1, qword ptr [rsi + 8*rax]
        addsd xmm0, xmm1
        add rax, 1
        jmp 3b
4:      ret

.globl canary_dot_f32_v
canary_dot_f32_v:               # a, b, n
        CLEAR
        xor eax, eax
        cmp rdx, 32
        jb 2f
        lea rcx, [rdx - 32]
1:
        .irp r, 0, 1, 2, 3, 4, 5, 6, 7
        movups xmm8, [rdi + 4*rax + 16*\r]
        movups xmm9, [rsi + 4*rax + 16*\r]
        mulps xmm8, xmm9
        addps xmm\r, xmm8
        .endr
        add rax, 32
        cmp rax, rcx
        jbe 1b
2:      JOIN addps
        xorps xmm2, xmm2
        .irp r, 0, 1
        addss xmm2, xmm\r
        shufps xmm\r, xmm\r, 0x39
        addss xmm2, xmm\r
        shufps xmm\r, xmm\r, 0x39
        addss xmm2, xmm\r
        shufps xmm\r, xmm\r, 0x39
        addss xmm2, xmm\r
        .endr
        movaps xmm0, xmm2
3:      cmp rax, rdx
        jae 4f
        movss xmm1, dword ptr [rdi + 4*rax]
        mulss xmm1, dword ptr [rsi + 4*rax]
        addss xmm0, xmm1
        add rax, 1
        jmp 3b
4:      ret

.globl canary_add_f32_v
canary_add_f32_v:               # a, b, n, k
        shufps xmm0, xmm0, 0
        xor eax, eax
        cmp rdx, 16
        jb 2f
        lea rcx, [rdx - 16]
1:
        .irp r, 1, 2, 3, 4
        movups xmm\r, [rsi + 4*rax + 16*\r - 16]
        mulps xmm\r, xmm0
        .endr
        .irp r, 1, 2, 3, 4
        movups xmm5, [rdi + 4*rax + 16*\r - 16]
        addps xmm5, xmm\r
        movups [rdi + 4*rax + 16*\r - 16], xmm5
        .endr
        add rax, 16
        cmp rax, rcx
        jbe 1b
2:      cmp rax, rdx
        jae 3f
        movss xmm1, dword ptr [rsi + 4*rax]
        mulss xmm1, xmm0
        addss xmm1, dword ptr [rdi + 4*rax]
        movss dword ptr [rdi + 4*rax], xmm1
        add rax, 1
        jmp 2b
3:      ret

.globl canary_range_i32_v
canary_range_i32_v:             # a, n, out
        movd xmm0, dword ptr [rdi]
        pshufd xmm0, xmm0, 0
        movdqa xmm1, xmm0       # the smallest and the largest
        xor eax, eax
        cmp rsi, 4
        jb 3f
        lea rcx, [rsi - 4]
1:      movdqu xmm2, [rdi + 4*rax]
        movdqa xmm3, xmm2       # smaller than the smallest?
        movdqa xmm4, xmm0
        pcmpgtd xmm4, xmm2
        pand xmm3, xmm4
        pandn xmm4, xmm0
        por xmm4, xmm3
        movdqa xmm0, xmm4
        movdqa xmm4, xmm2       # larger than the largest?
        pcmpgtd xmm4, xmm1
        pand xmm2, xmm4
        pandn xmm4, xmm1
        por xmm4, xmm2
        movdqa xmm1, xmm4
        add rax, 4
        cmp rax, rcx
        jbe 1b
3:      cmp rax, rsi            # what is left, one after the other, against all lanes
        jae 5f
        movd xmm2, dword ptr [rdi + 4*rax]
        pshufd xmm2, xmm2, 0
        movdqa xmm3, xmm2
        movdqa xmm4, xmm0
        pcmpgtd xmm4, xmm2
        pand xmm3, xmm4
        pandn xmm4, xmm0
        por xmm4, xmm3
        movdqa xmm0, xmm4
        movdqa xmm4, xmm2
        pcmpgtd xmm4, xmm1
        pand xmm2, xmm4
        pandn xmm4, xmm1
        por xmm4, xmm2
        movdqa xmm1, xmm4
        add rax, 1
        jmp 3b
5:      .irp turn, 0x4e, 0xb1   # the lanes of each against one another
        pshufd xmm2, xmm0, \turn
        movdqa xmm4, xmm0
        pcmpgtd xmm4, xmm2
        pand xmm2, xmm4
        pandn xmm4, xmm0
        por xmm4, xmm2
        movdqa xmm0, xmm4
        pshufd xmm2, xmm1, \turn
        movdqa xmm4, xmm2
        pcmpgtd xmm4, xmm1
        pand xmm2, xmm4
        pandn xmm4, xmm1
        por xmm4, xmm2
        movdqa xmm1, xmm4
        .endr
        movd dword ptr [rdx], xmm0
        movd dword ptr [rdx + 4], xmm1
        ret
