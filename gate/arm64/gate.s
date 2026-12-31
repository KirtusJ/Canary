// A small gate for ARM64 and Linux. README.md says what comes in and what goes out.
// It runs machine code that nobody trusts, one case after the other, and says what became of every register and of the memory.
//
// Everything after the start happens inside one signal handler. The way back from a signal sets all registers at once, so that is
// the way in. Whatever ends a case, its last instruction, a fault or the clock, is a signal again and brings all registers with it.
//
// The code shares its memory with the gate, so the gate closes its own while a case runs, and calls the system with a password.
// The kernel asks for the password at every call, and hands it to the handler, where the address to return to would stand.

.equ CODE, 0x1000000000         // 64 KB for the code of a case. Never to be written and run at the same time
.equ REGIONS, 0x2000000000      // four pieces of memory, 64 KB each, 1 MB apart, nothing around them
.equ DATA, 0x500000             // the gate's own memory, 64 KB. Closed while a case runs
.equ STACK, 0x510000            // where the kernel writes what became of a case, 64 KB. It has to stay open
.equ PIECE, 0x10000

// In the gate's own memory
// at 0x1000: a case as it came, 800 bytes and the memory. At 0x8000: the answer, 832 bytes and the memory
// at 0: what holds for all cases of one code, 32 bytes as they came
.equ BYTES, 0                   //   bytes of code
.equ CASES, 4                   //   how many cases are left
.equ LIMIT, 8                   //   milliseconds
.equ COUNT, 12                  //   pieces of memory
.equ SIZE, 16                   //   bytes of each that are used
.equ RIGHTS, 20                 //   bit k: may be written. Bit k + 4: the bytes stand at its beginning and not at its end
.equ RUNNING, 32                // 1 while a case runs
.equ CLOCK, 48                  // four words for the clock
.equ OLD, 80                    // and four for what it said
.equ SECRET, 128                // the password, what the kernel is told about signals, and the wall with the password in it

start:
        mov     x0, #CODE
        mov     x1, #PIECE
        mov     x2, #3                  // to read and to write
        bl      map
        mov     x0, #REGIONS
        mov     x1, #0x400000
        mov     x2, #0                  // nothing at all
        bl      map
        mov     x28, #DATA
        add     x19, x28, #SECRET
        mov     x0, x19
        mov     x1, #8
        mov     x2, #0
        mov     x8, #278                // getrandom
        svc     #0
        cmp     x0, #8
        b.ne    fail
        ldr     x29, [x19]              // from now on the password is here
        // both tables are copied, because the password has to be written into them
        adr     x0, action
        add     x1, x19, #16
        mov     x2, #160
        bl      copy
        str     x29, [x19, #32]
        str     w29, [x19, #76]
        mov     x3, #32
        lsr     x3, x29, x3
        str     w3, [x19, #92]
        // is there a wall already? An emulator does not know this question. It cannot do everything that is asked for here
        mov     x0, #21
        mov     x8, #167                // prctl
        svc     #0
        mov     x27, x0
        adr     x0, stack
        cbz     x27, 5f
        adr     x0, simple
5:      mov     x1, #0
        mov     x8, #132                // sigaltstack
        svc     #0
        cbnz    x0, fail
        // every signal that can end a case
        adr     x20, signals
1:      ldrb    w0, [x20], #1
        cbz     w0, 2f
        add     x1, x19, #16
        mov     x2, #0
        mov     x3, #8
        mov     x8, #134                // rt_sigaction
        svc     #0
        cbnz    x0, fail
        b       1b
        // away with everything that the system has put into this process: its first stack, the clock. An emulator would lose itself
2:      cbnz    x27, 4f
        mov     x20, #0x1000000000000
        mov     x21, #1
3:      mov     x0, #REGIONS
        add     x0, x0, #0x400, lsl #12
        cmp     x20, x0
        b.lt    fail
        sub     x1, x20, x0
        mov     x8, #215                // munmap
        svc     #0
        lsr     x20, x20, x21           // not all processors have so many addresses
        cbnz    x0, 3b
        // the wall: six things may be asked of the system, with the password
4:      mov     x0, #38                 // no new privileges
        mov     x1, #1
        mov     x2, #0
        mov     x3, #0
        mov     x4, #0
        mov     x8, #167
        svc     #0
        cbnz    x0, fail
        add     x3, x19, #64
        str     x3, [x19, #56]
        mov     x0, #22                 // a filter
        mov     x1, #2
        add     x2, x19, #48
        mov     x3, #0
        mov     x4, #0
        mov     x8, #167
        svc     #0
        cmp     x0, #0
        cset    w1, eq                  // the one who asks is told whether the wall stands
        mov     w2, #0x4743             // CG01
        movk    w2, #0x3130, lsl #16
        add     x0, x28, #8, lsl #12
        stp     w2, w1, [x0]
        stp     xzr, xzr, [x0, #8]
        mov     x1, #16
        bl      send
        brk     #0                      // into the handler, for good

// ---- What ends a case comes here. x0: the signal, x1: about it, x2: all registers, x30: the password
event:
        mov     x29, x30
        mov     w20, w0
        mov     x21, x1                 // also where the kernel left all this, and the stack pointer
        mov     x19, x2
        msr     tpidr_el0, xzr          // the only register that code can change and that is not in x2
        mov     x0, #DATA
        mov     x2, #3
        bl      protect
        mov     x28, #DATA
        ldr     w3, [x19, #464]         // the record of the vectors has to come first
        mov     w4, #0x8001
        movk    w4, #0x4650, lsl #16
        cmp     w3, w4
        b.ne    fail
        // the clock stands still. If it still had time, its signal is a late one that belongs to an earlier case
        adr     x1, zero
        add     x2, x28, #OLD
        bl      clock
        cmp     w20, #27
        b.ne    1f
        ldp     x3, x4, [x28, #96]
        orr     x3, x3, x4
        cbz     x3, 1f
        add     x1, x28, #OLD
        b       back
1:      ldr     w3, [x28, #RUNNING]
        cbz     w3, next
        str     wzr, [x28, #RUNNING]

        // the answer: x0 to x30, sp, pc, flags
        add     x22, x28, #8, lsl #12
        add     x0, x19, #184
        mov     x1, x22
        mov     x2, #272
        bl      copy
        ldr     x3, [x22, #256]         // pc as a distance from the beginning of the code
        mov     x4, #CODE
        sub     x3, x3, x4
        str     x3, [x22, #256]
        ldr     x3, [x22, #264]
        and     x3, x3, #0xf0000000
        str     x3, [x22, #264]
        add     x0, x19, #480
        add     x1, x22, #272
        mov     x2, #512
        bl      copy
        add     x26, x22, #784
        ldr     x3, [x19, #472]         // what the numbers with a fraction left behind, and how they were rounded
        stp     x3, xzr, [x26]
        ldr     w3, [x21, #8]           // why the signal came, and an address
        stp     w20, w3, [x26, #16]
        ldr     x3, [x21, #16]
        str     x3, [x26, #24]
        stp     xzr, xzr, [x26, #32]
        // the memory
        add     x23, x22, #832
        mov     x24, #0
2:      ldr     w3, [x28, #COUNT]
        cmp     x24, x3
        b.hs    3f
        bl      window
        mov     x0, x9
        mov     x1, x23
        mov     x2, x10
        bl      copy
        mov     x23, x1
        bl      outside
        add     x3, x22, #816
        str     w0, [x3, x24, lsl #2]
        add     x24, x24, #1
        b       2b
3:      mov     x0, x22
        sub     x1, x23, x22
        bl      send
        ldr     w3, [x28, #CASES]
        sub     w3, w3, #1
        str     w3, [x28, #CASES]

// ---- The next case
next:
        ldr     w3, [x28, #CASES]
        cbnz    w3, 2f
        // new code
        mov     x0, x28
        mov     x1, #32
        bl      take
        cbz     x0, leave               // nobody asks any more
        cmp     x0, #32
        b.ne    fail
        // everything that came is looked at before it is used
        ldr     w3, [x28, #BYTES]
        cbz     w3, fail
        tst     w3, #3
        b.ne    fail
        mov     w4, #0xfffc             // the last word stays free
        cmp     w3, w4
        b.hi    fail
        ldr     w4, [x28, #CASES]
        cbz     w4, fail
        ldr     w4, [x28, #LIMIT]
        sub     w4, w4, #1
        mov     w5, #10000
        cmp     w4, w5
        b.hs    fail
        ldr     w4, [x28, #COUNT]
        cmp     w4, #4
        b.hi    fail
        ldr     w4, [x28, #SIZE]
        tst     w4, #15
        b.ne    fail
        cmp     w4, #1, lsl #12
        b.hi    fail
        ldr     x4, [x28, #24]
        cbnz    x4, fail
        mov     x0, #CODE
        mov     x2, #3
        bl      protect
        mov     x0, #CODE               // filled with stops
        mov     x1, #0xd4200000
        movk    x1, #0xd420, lsl #48
        mov     x2, #PIECE
        bl      fill
        mov     x0, #CODE
        ldr     w1, [x28, #BYTES]
        mov     x25, x1
        bl      take
        cmp     x0, x25
        b.ne    fail
        // what was written as data has to arrive where instructions are read
        mov     x3, #CODE
        mov     x4, #PIECE
1:      dc      cvau, x3
        dsb     ish
        ic      ivau, x3
        add     x3, x3, #16
        subs    x4, x4, #16
        b.ne    1b
        dsb     ish
        isb
        mov     x0, #CODE
        mov     x2, #5                  // to read and to run
        bl      protect
        // pieces of memory that this code does not have are closed
        mov     x24, #0
6:      bl      window
        mov     x0, x11
        ldr     w3, [x28, #COUNT]
        cmp     x3, x24
        cset    w2, hi
        add     w2, w2, w2, lsl #1
        bl      protect
        add     x24, x24, #1
        cmp     x24, #4
        b.ne    6b

2:      ldr     w3, [x28, #COUNT]
        ldr     w4, [x28, #SIZE]
        mul     w25, w3, w4
        add     w25, w25, #800
        add     x26, x28, #1, lsl #12
        mov     x0, x26
        mov     x1, x25
        bl      take
        cmp     x0, x25
        b.ne    fail
        // the memory: all of a piece is filled, and then the bytes of the case are put into it
        add     x23, x26, #800
        mov     x24, #0
3:      ldr     w3, [x28, #COUNT]
        cmp     x24, x3
        b.hs    5f
        bl      window
        mov     x0, x11
        mov     x2, #3
        bl      protect
        mov     x0, x11
        mov     x1, #0x5555555555555555
        mov     x2, #PIECE
        bl      fill
        mov     x0, x23
        mov     x1, x9
        mov     x2, x10
        bl      copy
        mov     x23, x0
        ldr     w3, [x28, #RIGHTS]
        lsr     w3, w3, w24
        tbnz    w3, #0, 4f
        mov     x0, x11
        mov     x2, #1                  // only to read
        bl      protect
4:      add     x24, x24, #1
        b       3b
        // the registers
5:      mov     x0, x26
        add     x1, x19, #184
        mov     x2, #272
        bl      copy
        ldr     x3, [x19, #440]
        mov     x4, #CODE
        add     x3, x3, x4
        str     x3, [x19, #440]
        ldr     x3, [x19, #448]
        and     x3, x3, #0xf0000000
        str     x3, [x19, #448]
        add     x0, x26, #272
        add     x1, x19, #480
        mov     x2, #512
        bl      copy
        ldr     x3, [x26, #784]
        str     x3, [x19, #472]
        mov     w3, #1
        str     w3, [x28, #RUNNING]
        // the clock counts how long this process works, not how long others do
        ldr     w3, [x28, #LIMIT]
        mov     w4, #1000
        udiv    w5, w3, w4
        msub    w6, w5, w4, w3
        mul     w6, w6, w4
        stp     xzr, xzr, [x28, #CLOCK]
        stp     x5, x6, [x28, #64]
        add     x1, x28, #CLOCK

// ---- Back into a case. x1: how much time it has
back:
        mov     x26, x1
        // The case can read the stack of the handler, so nothing of an earlier one may be left there. What the kernel reads is written
        // anew, with no vectors longer than 16 bytes and nothing about the last signal
        mov     x0, #STACK
        mov     x1, #0
        sub     x2, x21, x0
        bl      fill
        mov     x2, #144
        bl      fill
        add     x0, x19, #48            // between the two it says which stack to use next time
        mov     x2, #128
        bl      fill
        str     wzr, [x19, #28]         // four bytes there are never written by the kernel
        str     xzr, [x19, #176]
        str     xzr, [x19, #456]
        add     x0, x19, #992
        mov     x1, #0
        mov     x2, #STACK
        add     x2, x2, #0x10, lsl #12
        sub     x2, x2, x0
        bl      fill
        mov     x1, x26
        mov     x2, #0
        bl      clock
        mov     x0, #DATA
        mov     x2, #0
        bl      protect
        mov     sp, x21
        mov     x5, x29
        mov     x8, #139                // rt_sigreturn
        svc     #0

fail:   mov     x0, #2
leave:  mov     x5, x29
        mov     x8, #94                 // exit_group
        svc     #0

// ---- Small things
// x1 bytes at x0 that did not exist, with the rights x2
map:    mov     x3, #0x22               // private, of nobody's file
        movk    x3, #0x10, lsl #16      // there or not at all
        mov     x4, #-1
        mov     x5, #0
        mov     x6, x0
        mov     x8, #222                // mmap
        svc     #0
        cmp     x0, x6
        b.ne    fail
        ret
// the 64 KB at x0 get the rights x2
protect:
        mov     x1, #PIECE
        mov     x5, x29
        mov     x8, #226                // mprotect
        svc     #0
        cbnz    x0, fail
        ret
// piece x24: x11, where its used bytes stand: x9, how many: x10
window: mov     x11, #REGIONS
        add     x11, x11, #0x80, lsl #12
        mov     x9, #0x100000
        mul     x9, x9, x24
        add     x11, x11, x9
        ldr     w10, [x28, #SIZE]
        mov     x9, x11
        ldr     w3, [x28, #RIGHTS]
        lsr     w3, w3, w24
        tbnz    w3, #4, 1f
        add     x9, x9, #0x10, lsl #12
        sub     x9, x9, x10
1:      ret
// is there anything new in piece x11 outside of the used bytes? x0: 1 or 0
outside:
        mov     x3, #0x5555555555555555
        mov     x0, #0
        mov     x4, x11
        add     x5, x11, #0x10, lsl #12
        add     x6, x9, x10
1:      cmp     x4, x9
        b.ne    2f
        mov     x4, x6
2:      cmp     x4, x5
        b.hs    3f
        ldr     x7, [x4], #8
        cmp     x7, x3
        b.eq    1b
        mov     x0, #1
3:      ret
// x2 bytes, a multiple of 16, from x0 to x1. Both move on
copy:   cbz     x2, 2f
1:      ldp     x3, x4, [x0], #16
        stp     x3, x4, [x1], #16
        subs    x2, x2, #16
        b.ne    1b
2:      ret
// x2 bytes at x0 become x1, over and over. x0 moves on
fill:   stp     x1, x1, [x0], #16
        subs    x2, x2, #16
        b.ne    fill
        ret
// the clock gets the time at x1 and leaves what it had at x2
clock:  mov     x0, #2                  // what the process works, and the kernel for it
        mov     x5, x29
        mov     x8, #103                // setitimer
        svc     #0
        cbnz    x0, fail
        ret
// x1 bytes come to x0. Gives how many: all, or fewer at the end
take:   mov     x3, x0
        mov     x4, x1
        mov     x6, x1
1:      cbz     x4, 2f
        mov     x0, #0
        mov     x1, x3
        mov     x2, x4
        mov     x5, x29
        mov     x8, #63                 // read
        svc     #0
        cmp     x0, #0
        b.lt    fail
        b.eq    2f
        add     x3, x3, x0
        sub     x4, x4, x0
        b       1b
2:      sub     x0, x6, x4
        ret
// x1 bytes at x0 go out
send:   mov     x3, x0
        mov     x4, x1
1:      mov     x0, #1
        mov     x1, x3
        mov     x2, x4
        mov     x5, x29
        mov     x8, #64                 // write
        svc     #0
        cmp     x0, #0
        b.le    fail
        add     x3, x3, x0
        subs    x4, x4, x0
        b.ne    1b
        ret

        .balign 8
stack:  .quad   STACK
        .quad   0x80000000              // the kernel begins at its end each time, wherever the code left its stack pointer
        .quad   0x10000
simple: .quad   STACK, 0, 0x10000
zero:   .quad   0, 0, 0, 0
action: .quad   event
        .quad   0x0c000004              // tell more, use the other stack, and what follows is the password
        .quad   0
        .quad   -1                      // no other signal while the handler works
        .quad   13                      // the wall has 13 lines
        .quad   0
        // Each line: what to do, how many lines to pass over if so and if not, and a number.
        .word   0x00000020, 56          // the password, in the sixth thing that is handed over
        .word   0x09000015, 0
        .word   0x00000020, 60
        .word   0x07000015, 0
        .word   0x00000020, 0
        .word   0x00060015, 63
        .word   0x00050015, 64
        .word   0x00040015, 226
        .word   0x00030015, 103
        .word   0x00020015, 139
        .word   0x00010015, 94
        .word   0x00000006, 0x00030000  // a signal
        .word   0x00000006, 0x7fff0000  // allowed
        .quad   0
signals:
        .byte   4, 5, 7, 8, 11, 27, 31, 0
