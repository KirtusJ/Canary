// Sources of the bytes for ARM64 in library/given.txt. given.py assembles them. Inputs: x0 to x3, v0. The registers v8 to v15 belong to the caller.
.arch armv8-a+crc+crypto
.text
.globl canary_crc32c_ni
canary_crc32c_ni:               // start, a, n
        mvn w0, w0
        mov x3, #0
        cmp x2, #8
        b.lo 2f
        sub x4, x2, #8
1:      ldr x5, [x1, x3]
        crc32cx w0, w0, x5
        add x3, x3, #8
        cmp x3, x4
        b.ls 1b
2:      cmp x3, x2
        b.hs 4f
3:      ldrb w5, [x1, x3]
        crc32cb w0, w0, w5
        add x3, x3, #1
        cmp x3, x2
        b.lo 3b
4:      mvn w0, w0
        ret

.macro FOUR m, i
        ldr q6, [x3, #4*(\i)]
        add v6.4s, v6.4s, \m\().4s
        mov v7.16b, v0.16b
        sha256h q0, q1, v6.4s
        sha256h2 q1, q7, v6.4s
.endm
.macro NEXT m, n, o, l
        sha256su0 \m\().4s, \n\().4s
        sha256su1 \m\().4s, \o\().4s, \l\().4s
.endm
.globl canary_part_sha_ni
canary_part_sha_ni:                         // state, a, blocks, k
        ldr q0, [x0]
        ldr q1, [x0, #16]
        mov x4, #0
1:      cmp x4, x2
        b.hs 2f
        add x5, x1, x4, lsl #6
        ldr q2, [x5]
        ldr q3, [x5, #16]
        ldr q4, [x5, #32]
        ldr q5, [x5, #48]
        rev32 v2.16b, v2.16b
        rev32 v3.16b, v3.16b
        rev32 v4.16b, v4.16b
        rev32 v5.16b, v5.16b
        mov v16.16b, v0.16b
        mov v17.16b, v1.16b
        FOUR v2, 0
        FOUR v3, 4
        FOUR v4, 8
        FOUR v5, 12
        .irp i, 16, 32, 48
        NEXT v2, v3, v4, v5
        FOUR v2, \i
        NEXT v3, v4, v5, v2
        FOUR v3, \i+4
        NEXT v4, v5, v2, v3
        FOUR v4, \i+8
        NEXT v5, v2, v3, v4
        FOUR v5, \i+12
        .endr
        add v0.4s, v0.4s, v16.4s
        add v1.4s, v1.4s, v17.4s
        add x4, x4, #1
        b 1b
2:      str q0, [x0]
        str q1, [x0, #16]
        ret

.macro CLEAR
        movi v0.2d, #0
        movi v1.2d, #0
        movi v2.2d, #0
        movi v3.2d, #0
        movi v4.2d, #0
        movi v5.2d, #0
        movi v6.2d, #0
        movi v7.2d, #0
.endm
.macro JOIN t
        fadd v0.\t, v0.\t, v2.\t
        fadd v1.\t, v1.\t, v3.\t
        fadd v4.\t, v4.\t, v6.\t
        fadd v5.\t, v5.\t, v7.\t
        fadd v0.\t, v0.\t, v4.\t
        fadd v1.\t, v1.\t, v5.\t
        movi v2.2d, #0
.endm
.globl canary_sum_f64_v
canary_sum_f64_v:               // a, n
        CLEAR
        mov x2, #0
        cmp x1, #16
        b.lo 2f
        sub x3, x1, #16
1:      add x4, x0, x2, lsl #3
        .irp r, 0, 1, 2, 3, 4, 5, 6, 7
        ldr q16, [x4, #16*\r]
        fadd v\r\().2d, v\r\().2d, v16.2d
        .endr
        add x2, x2, #16
        cmp x2, x3
        b.ls 1b
2:      JOIN 2d
        fadd d2, d2, d0
        mov d0, v0.d[1]
        fadd d2, d2, d0
        fadd d2, d2, d1
        mov d1, v1.d[1]
        fadd d0, d2, d1
3:      cmp x2, x1
        b.hs 4f
        ldr d1, [x0, x2, lsl #3]
        fadd d0, d0, d1
        add x2, x2, #1
        b 3b
4:      ret

.globl canary_dot_f64_v
canary_dot_f64_v:               // a, b, n
        CLEAR
        mov x3, #0
        cmp x2, #16
        b.lo 2f
        sub x4, x2, #16
1:      add x5, x0, x3, lsl #3
        add x6, x1, x3, lsl #3
        .irp r, 0, 1, 2, 3, 4, 5, 6, 7
        ldr q16, [x5, #16*\r]
        ldr q17, [x6, #16*\r]
        fmul v16.2d, v16.2d, v17.2d
        fadd v\r\().2d, v\r\().2d, v16.2d
        .endr
        add x3, x3, #16
        cmp x3, x4
        b.ls 1b
2:      JOIN 2d
        fadd d2, d2, d0
        mov d0, v0.d[1]
        fadd d2, d2, d0
        fadd d2, d2, d1
        mov d1, v1.d[1]
        fadd d0, d2, d1
3:      cmp x3, x2
        b.hs 4f
        ldr d1, [x0, x3, lsl #3]
        ldr d2, [x1, x3, lsl #3]
        fmul d1, d1, d2
        fadd d0, d0, d1
        add x3, x3, #1
        b 3b
4:      ret

.globl canary_dot_f32_v
canary_dot_f32_v:               // a, b, n
        CLEAR
        mov x3, #0
        cmp x2, #32
        b.lo 2f
        sub x4, x2, #32
1:      add x5, x0, x3, lsl #2
        add x6, x1, x3, lsl #2
        .irp r, 0, 1, 2, 3, 4, 5, 6, 7
        ldr q16, [x5, #16*\r]
        ldr q17, [x6, #16*\r]
        fmul v16.4s, v16.4s, v17.4s
        fadd v\r\().4s, v\r\().4s, v16.4s
        .endr
        add x3, x3, #32
        cmp x3, x4
        b.ls 1b
2:      JOIN 4s
        .irp r, 0, 1
        fadd s2, s2, s\r
        .irp l, 1, 2, 3
        mov s3, v\r\().s[\l]
        fadd s2, s2, s3
        .endr
        .endr
        fmov s0, s2
3:      cmp x3, x2
        b.hs 4f
        ldr s1, [x0, x3, lsl #2]
        ldr s2, [x1, x3, lsl #2]
        fmul s1, s1, s2
        fadd s0, s0, s1
        add x3, x3, #1
        b 3b
4:      ret

.globl canary_add_f32_v
canary_add_f32_v:               // a, b, n, k
        mov x3, #0
        cmp x2, #16
        b.lo 2f
        sub x4, x2, #16
1:      add x5, x0, x3, lsl #2
        add x6, x1, x3, lsl #2
        .irp r, 0, 16, 32, 48
        ldr q1, [x6, #\r]
        fmul v1.4s, v1.4s, v0.s[0]
        ldr q2, [x5, #\r]
        fadd v2.4s, v2.4s, v1.4s
        str q2, [x5, #\r]
        .endr
        add x3, x3, #16
        cmp x3, x4
        b.ls 1b
2:      cmp x3, x2
        b.hs 3f
        ldr s1, [x1, x3, lsl #2]
        fmul s1, s1, s0
        ldr s2, [x0, x3, lsl #2]
        fadd s2, s2, s1
        str s2, [x0, x3, lsl #2]
        add x3, x3, #1
        b 2b
3:      ret

.globl canary_range_i32_v
canary_range_i32_v:             // a, n, out
        ldr w4, [x0]
        dup v0.4s, w4
        mov v1.16b, v0.16b
        mov x3, #0
        cmp x1, #4
        b.lo 3f
        sub x5, x1, #4
1:      add x6, x0, x3, lsl #2
        ldr q2, [x6]
        smin v0.4s, v0.4s, v2.4s
        smax v1.4s, v1.4s, v2.4s
        add x3, x3, #4
        cmp x3, x5
        b.ls 1b
3:      cmp x3, x1
        b.hs 5f
        ldr w4, [x0, x3, lsl #2]
        dup v2.4s, w4
        smin v0.4s, v0.4s, v2.4s
        smax v1.4s, v1.4s, v2.4s
        add x3, x3, #1
        b 3b
5:      sminv s0, v0.4s
        smaxv s1, v1.4s
        str s0, [x2]
        str s1, [x2, #4]
        ret
