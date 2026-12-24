# 3 State

What the checker keeps at each place in a function. All of it is true each time the machine gets there, whatever the inputs are.

## 3.1 The frame

Some names belong to the whole function. In this order:

| Name | Range |
|---|---|
| 0: **S**, the stack pointer when the function starts | 0 to 2^64 − 1 |
| the kept registers as they are when it starts. x86-64: rbx, rbp, r12, r13, r14, r15. ARM64: x19 to x30 | the same |
| the inputs, in order | whole numbers: the range of their kind. Others: 0 to 2^64 − 1 |
| the address of each constant table that is used | 0 to 2^64 − 1 |
| the parts (2.6), in order | from the cut |

A sum of the contract is a sum of the frame, with the name of each input in place of its number in the contract.

**Known from the start**, noted in this order: for each input that is memory its length, then `2^63 − 1 − bytes`, then `2^64 − 1 − address − bytes`; each need; then for each part its sum is cut at its k. That has to make a new name (1.8, step 5), or the part is refused.

A table of doors is memory of 8 bytes for each door. Nothing is noted about it.

**Registers at the start.** Whole numbers, memory and doors come in the registers for inputs, in order: on x86-64 rdi, rsi, rdx, rcx, r8, r9, on ARM64 x0 to x5. A whole number x of 64 bits, or an address, is there as `x (64)`. A narrower one of w bits is there as `x (w)`: what stands above it is not known. The stack pointer holds `S (64)`, the kept registers their names. All others hold *up to 2^64 − 1*. Fractions come in registers the checker does not follow.

## 3.2 What a register holds

There are 34: those of the processor, 0 to 31, and two more, **t** and **u**, for use inside an instruction. On x86-64, 16 to 31 do not exist. On ARM64, 31 is the stack pointer. A register holds one of these:

| | |
|---|---|
| **up to m** | some number from 0 to m. It has no name |
| **s (w)** | the lowest w bits are those of the sum s. w is 8, 16, 32 or 64. If w < 64, nothing is known about the bits above |
| **s (w, clear)** | the same, w < 64, and all bits above are 0 |
| **door** | the address of a door: which one, of which input |

Whenever a sum is put into a register, it is first reduced to w bits. And if in `s (w, clear)` s then has both ends and `lower div 2^w = upper div 2^w = e`, the register holds `s − 2^w·e (64)` instead.

## 3.3 To read an expression

Instructions calculate with **expressions**: `c + k₁·r₁ + k₂·r₂`, two registers or fewer, all numbers from −2^63 to 2^63 − 1. To read one *at w bits* (1 to 64) gives either a sum with a width W ≤ w, or *up to m*.

1. A register in it that holds a door is refused, and so it is wherever a step reads a register or asks for its size. With a door nothing can be done but to call it.
2. If a register in it holds *up to*, none holds a sum, and `c < 0`, or some `k < 0`, or `c + k₁·m₁ + k₂·m₂ > 2^w − 1`: the result is *up to 2^w − 1*. Nothing else happens.
3. Otherwise each register in it that holds *up to m* gets a new name with the range 0 to m, and from now on holds that name (64). First r₁, then r₂.
4. W is the smallest of w and the widths of the registers in it that are not clear.
5. For each register in it that is clear with a width v < W, r₁ first: its sum is made exact without a sign at v bits. If that fails, it is a new name with the range 0 to 2^v − 1. From now on the register holds that (64).
6. `c + k₁·s₁ + k₂·s₂` is reduced to W bits. If it is not long, this sum is the result, with the width W. If it is long and W < w, the result is *up to 2^w − 1*. If it is long and W = w, one byte b is read. 0: *up to 2^w − 1*. 1 to w − 1: the sum is shown, then `2^b − 1 −` the sum, and the result is *up to 2^b − 1*. More: refused.

An expression without registers is a number, with W = w.

**The size** of a register at w bits is a number its lowest w bits do not exceed. *Up to m*: the smaller of m and 2^w − 1. A sum with a width of at least w: reduced to w bits, if it is then within 0 to 2^w − 1, its upper end. In all other cases 2^w − 1. The size of a number is the number mod 2^w. Asking for a size changes nothing.

## 3.4 Stack and memory

**The stack pointer** always holds `S + f (64)` with a number f, −2^30 ≤ f ≤ 0, and f is a multiple of 8 on x86-64 and of 16 on ARM64. An instruction that breaks this is refused. The deepest −f is remembered. When the stack pointer moves, all values at places below it are forgotten.

**Values on the stack** are kept for places `S + f`: 4 or 8 bytes, with what they hold, like a register. At most 32; a 33rd is refused.

**The block** (2.6) is the part of the stack that the function uses as memory. It goes from `S − e − b − 8` to `S − e − 8` on x86-64, and from `S − e − b` to `S − e` on ARM64. So it begins at a multiple of 16.

**To reach** n bytes at an address, to read or to write, aligned to z (1 if nothing is said):

1. The address is read at 64 bits. It has to be a sum a with W = 64.
2. If `a = S + f` with a number f, and the bytes f to f + n do not touch the block: this is a **place on the stack**. f must not be below the stack pointer. f + n must not be above 0. (On x86-64 the address to return to stands there. It belongs to the caller, and only the return itself reads it.) On x86-64 f + 8, on ARM64 f must be a multiple of z. Done.
3. Otherwise a needs exactly one *base*: a term with `a = 1` whose name is S, an input that is memory or doors, or a constant table. (Terms of such names with other factors do not count.) The memory belonging to it is meant; S means the block. If there is no block, or the stack pointer is above its beginning, that is refused.
4. The *offset* is a without the base, and for the block without the distance of its beginning from S.
5. To write needs memory to write, shared memory, or the block. Shared memory is read and written in whole elements only: n has to be the size of the element, and z is raised to n if it is less.
6. If `offset` and `bytes − offset − n` both have a lower end of at least 0, nothing is read. Otherwise one byte: 0 to go on, or 1, and then a sum t follows, and `offset − 2^64·t` is the offset from here on. Then `offset` and `bytes − offset − n` are shown.
7. If z > 1: the memory has to begin at a multiple of z, and all numbers of the offset have to be multiples of z. Memory of the contract begins at a multiple of the size of its element, the block at a multiple of 16, constant tables at a multiple of 64, doors at a multiple of 8.

The offset and the sums in step 6 may be long. *A whole element* means: n is the size of the element, and all numbers of the offset are multiples of n.

## 3.5 Flags

The flags hold one of these:

| | |
|---|---|
| nothing | |
| a comparison | of two sums x and y, at w bits |
| the result in a register d | at w bits, *plain*, *signed* or *full* (4.7). After an addition perhaps with its *carry*: a comparison (4.7). When d is written again, the flags hold nothing |

Together with a comparison or a result up to four **choices** are kept (step `pick`, 4.5). They are forgotten when the flags are set again.

**Conditions** are: equal, not equal; without a sign: below, below or equal, above, above or equal; with a sign: less, less or equal, greater, greater or equal, minus, plus; and unknown, for all others the processors have. Each has an opposite. Minus is the opposite of plus.

**To ask for a condition c:**

1. If the flags hold a result with its carry, and c is below or above or equal: from now on they hold that comparison, and only for these two conditions. Otherwise, if they hold the result in d: if d holds *up to m*, it gets a new name first, 0 to m, and from now on holds that (64). Then d is read at w bits. If that is a sum with W = w, the flags from now on hold the comparison of it with 0, plain, signed or full as before. If not, they hold nothing. A comparison made by the step `compare` is full.
2. If they hold nothing, or c is unknown, nothing is learned. The same if the comparison is plain and c is none of equal, not equal, minus, plus; or if it is signed and c is one of the four without a sign. The same if c is minus or plus and y is not the number 0, or if the comparison is a carry and c is neither below nor above or equal.
3. The two sums become numbers that can be compared, x first:
   - equal, not equal: if both, reduced to w bits, are within 0 to 2^w − 1, or both within −2^(w−1) to 2^(w−1) − 1, that is what they are. If not, both are made exact without a sign.
   - without a sign, with a sign: both are made exact so.

   If the flags were asked in this way before (one of the three), the numbers from then stay. If one fails, the flags from now on hold nothing.

**What is learned** if c holds, with X and Y for these numbers, noted in this order:

| c | noted |
|---|---|
| equal | X − Y, Y − X |
| not equal | see below |
| below, less | Y − X − 1 |
| below or equal, less or equal | Y − X |
| above, greater | X − Y − 1 |
| above or equal, greater or equal | X − Y |
| minus | −X − 1 |
| plus | X |

*Not equal:* with D = X − Y: if D has a lower end of at least 0, D − 1 is noted. If not, but −D has, −D − 1. If neither, one byte is read: 0, nothing is learned; 1, D is shown and D − 1 noted; 2, −D is shown and −D − 1 noted; 3, X and then Y are made exact without a sign (1.9) at w bits, D becomes the difference of the two answers, is shown, and D − 1 is noted. If one of the two fails, nothing is learned.

Then, for each choice that is kept, oldest first, made by the same condition: v − X and X − v, with the v and X of the choice. If it was made by the opposite condition: v − Y and Y − v.

If nothing is learned because of step 2 or 3, the choices tell nothing either.

## 3.6 As it was before

Some rules look at something only for a while and then say that everything is *as it was before*: names, ranges, facts, registers, cuts, products, choices, flags. Answers that were read stay read.
