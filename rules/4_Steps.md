# 4 Steps

An instruction is a few steps (page 6). Each step has two meanings: what it does to the **machine**, and what it does to the **state**. The checker is right if after every step what the state says is true of the machine.

d is a register, written as a whole. x and y are expressions (3.3), mostly a register or a number. w is 8, 16, 32 or 64. *Fails* and *made exact* are from 1.8 and 1.9. "d holds *up to m*" and so on mean 3.2.

A step that writes the stack pointer obeys 3.4.

## 4.1 Moving and adding

**`set d = x, k`** (1 ≤ k ≤ 64) Machine: d becomes x mod 2^k. State: x is read at k bits.

- *Up to m*: d holds it.
- A sum s with W = k: if k is 64, d holds `s (64)`; if k is 8, 16 or 32, `s (k, clear)`. For another k, s is cut at k, and d holds the rest r (64); if the cut fails, *up to 2^k − 1*.
- A sum with W < k: if k is 32 or 64, d holds `s (W)`. Otherwise *up to 2^k − 1*.

**`merge d = x (w)`** (w is 8 or 16) Machine: the lowest w bits of d become those of x, the others stay. State: x is read at w bits. Let H = N − N mod 2^w, if d held a number N (64), counted from 0 to 2^64 − 1. If it held one: from *up to m*, d holds *up to H + m*; from a sum with W = w that is within 0 to 2^w − 1, d holds `H + s (64)`. In all other cases: from a sum, d holds `s (W)`, and from *up to m*, *up to 2^64 − 1*.

**`some d ≤ m`** Machine: d becomes some number from 0 to m. State: d holds *up to m*.

**`sign d = x, k (w)`** (k < w, w ≥ 32) Machine: the lowest k bits of x are taken as a number with a sign. d becomes that mod 2^w. State: x is read at k bits. A sum with W = k is made exact with a sign: d holds that as (64), or as (32, clear) if w = 32. Otherwise, or if it fails: d holds *up to 2^w − 1*.

## 4.2 Shifting

In these, 1 ≤ k < w.

**`shr d = x, k (w)`** Machine: d becomes (x mod 2^w) div 2^k. State: if x is a register that holds *up to*: d holds *up to* (size of x at w bits) div 2^k. Otherwise x is read at w bits, made exact without a sign and cut at k: d holds q (64). If W < w, or something fails: d holds *up to* (2^w − 1) div 2^k.

**`sar d = x, k (w)`** (w ≥ 32) Machine: the lowest w bits as a number with a sign, div 2^k, then mod 2^w. State: x is read at w bits, made exact with a sign and cut at k: d holds q (64), or q (32, clear) if w = 32. If W < w, or something fails, or x gave no sum: *up to 2^w − 1*.

**`align d = x, k (w)`** Machine: d becomes (x mod 2^w) − (x mod 2^k). State: if x is a register that holds *up to m*: d holds *up to* its size at w bits. Otherwise x is read at w bits to a sum s with W = w. If w < 64, it is made exact without a sign. Then it is cut at k, and d holds `s − r` (64). If W < w, or something fails, or the sum is long: *up to 2^w − 1*.

(To shift left is `set d = 2^k·x, w`. A factor of 2^63 is −2^63.)

## 4.3 Bit by bit

w is 8 to 64. Machine: d becomes x mod 2^w and, or, exclusive or, y mod 2^w. If x is a number and y is not, they are exchanged first. "All ones" is 2^w − 1. b is y mod 2^w if y is a number.

**`and d = x, y (w)`** State, the first that fits:

1. x and y the same register: `set d = x, w`.
2. y a number: b = 0: d holds 0 (64). All ones: as in 1. b = 2^k − 1: `set d = x, k`. b = 2^w − 2^k: `align d = x, k (w)`. Otherwise *up to* the smaller of b and the size of x.
3. Both hold *up to*: *up to* the smaller of the sizes.
4. Otherwise: m is the smaller of the sizes. x and y are read at w bits. v is a new name, 0 to m. Then for x, and then for y: if the reading gave a sum with W = w, it is made exact without a sign, and unless that fails, `that − v` is noted. d holds v (64).

**`or d = x, y (w)`** State:

1. The same register, or b = 0: as in 1 above.
2. b all ones: d holds b (64).
3. y a number, x a register that holds a sum: let 2^L be the smallest power of two above b. x is read at w bits to s with W = w, and all `a` in s are multiples of 2^L: with c₀ = c mod 2^L, d holds `s − c₀ + (c₀ or b)` as (w, clear) or (64).
4. y a number: v is a new name, from b to 2^L − 1, with 2^L the smallest power of two above both sizes. d holds v (64).
5. Otherwise *up to 2^L − 1*, with the same L.

**`xor d = x, y (w)`** State:

1. The same register: d holds 0 (64). b = 0: as in 1 of `and`.
2. b all ones: `set d = −1 − x, w`.
3. b = 2^k − 1, x a register that holds a sum: x is read at w bits to s with W = w, and s is within 0 to b: d holds `b − s` (64).
4. As 5 of `or`.

In 3 of `or` and of `xor`, if the last condition is not met, the reading stays done, and what follows is tried.

## 4.4 Multiplying, dividing, counting

**`mul d = x, y (w)`** (w ≥ 32) Machine: d becomes x·y mod 2^w. State: if one is a number c from −2^63 to 2^63 − 1: `set d = c·x, w`. If both are registers that hold sums: both are read at w bits. If both give sums with W = w and one of them has no names, y looked at first, then x, its number is c, and the step is `set d = c·` the other register`, w`. If both give sums with W = w and this pair, in one order or the other, is kept as a product (below), d holds that product as (w, clear) or (64). (A sum is the same as one that is kept if their difference, reduced to w bits, is 0.) Otherwise: the sizes of both multiplied, if that is at most 2^w − 1: d holds *up to* it; if not, *up to 2^w − 1*.

**`under d = x, y (w)`** Machine: d becomes some number that is above neither x mod 2^w nor y mod 2^w. (The upper half of a product is one, and so is x shifted right by an unknown distance.) State: d holds *up to* the smaller of the sizes.

**`divide d, e = x, y (w)`**, *stops* or not (w ≥ 32) Machine: d and e become quotient and rest, without a sign. If y mod 2^w is 0: with *stops* the processor stops the program; without, d becomes 0 and e becomes x. State:

1. x is read at w bits and made exact without a sign: X. The same with y: Y. If one gives no sum with W = w, or fails, refused.
2. With *stops*: Y − 1 is shown. Without: if Y has a lower end of at least 1, nothing. Otherwise one byte: 1, and Y − 1 is shown; or 0, and then d holds *up to* the size of x, e *up to 2^64 − 1*, and the step is over.
3. hx is the smaller of 2^w − 1 and the upper end of X, if there is one; hy the same for Y; ly the larger of 1 and the lower end of Y, if there is one. q is a new name, 0 to hx div ly. r is a new name, 0 to the smaller of hx and hy − 1.
4. Y a number: noted are X − Y·q − r and Y·q + r − X. Otherwise X − q, X − r and Y − 1 − r.
5. Kept as a product: q times Y is X − r, unless that is long. At most 32 are kept, a 33rd is refused.
6. d holds q (64), e holds r (64).

**`zero x (w)`** Machine: nothing, but the instruction may stop if x mod 2^w is not 0. State: x is read at w bits. It has to be the number 0 with W = w. Otherwise refused.

**Counting.** *Not 0* means here: x is a register that holds a sum; read at w bits it gives s with W = w; and s is within 1 to 2^w − 1. `bits(m)` is the number of binary digits of m; bits(0) = 0.

| Step | Machine: d becomes | State: d holds *up to* |
|---|---|---|
| **`ones d = x (w)`** | how many of the lowest w bits are set | bits(size of x) |
| **`first d = x (w)`** | the place of a bit that is set in x mod 2^w; if none is, anything | *not 0*: bits(upper end of s) − 1. Otherwise 2^64 − 1 |
| **`top d = x (w)`** | a number below w if x mod 2^w is not 0, otherwise anything | *not 0*: w − 1. Otherwise 2^64 − 1 |
| **`zeros d = x (w)`** | how many of the w bits stand above the highest that is set; w if none is | *not 0*: w − bits(lower end of s). Otherwise w |
| **`turn d = x (w)`** | the w bits in reverse order | *not 0*: no *up to*: a new name, 1 to 2^w − 1, as (64). Otherwise 2^w − 1 |

(`first` is `bsf`, `bsr` and `tzcnt`; `top` is `lzcnt`. On processors that do not know the last two they run as the first two.)

## 4.5 Choosing

**`pick d = c ? x : y (w)`** (w ≥ 32) Machine: d becomes x mod 2^w if the condition holds, and y mod 2^w if not. State:

1. If both are registers that hold *up to*: d holds *up to* the larger of the sizes. The step is over.
2. x is read at w bits, then y. If one gives no sum with W = w, d holds *up to 2^w − 1*, and the step is over. X and Y are the sums. If they are the same, d holds X as (w, clear) or (64), and the step is over.
3. If X or Y lacks an end, d holds *up to 2^w − 1*, and the step is over.
4. c is asked for (3.5).
5. v is a new name, from the smaller of the lower ends to the larger of the upper ends.
6. One byte n is read, at most 8, then n sums, which may use v.
7. What is learned if c holds is noted, and each of the n sums is shown, with X in place of v. Then everything is as it was before.
8. The same with the opposite of c, and Y.
9. The n sums are noted.
10. If fewer than four choices are kept with the flags, and the flags hold a comparison, this one is kept: c, v, X, Y.
11. d holds v as (w, clear) or (64).

## 4.6 Memory

n is 1, 2, 4 or 8 for `load`, `store` and `shared`, and up to 64 for `touch`.

**`load d = [x], n`**, with zeros, or with the sign to 32 or 64 bits. Machine: d becomes the n bytes at x, extended so; what stands above 32 bits is 0. State: n bytes are reached (3.4) to read. Then, the first that fits:

1. A place on the stack, a value kept for this place with this size, extended with zeros: d holds what it holds.
2. Doors: n = 8, and the offset is a number, a multiple of 8: d holds the door with this place in its table. Otherwise refused.
3. A constant table, a whole element, extended with zeros: *up to* its largest element.
4. Memory with a promise, a whole element, extended with zeros: v is a new name, 0 to 2^(8n) − 1. `B − 1 − v` is noted. d holds v (64).
5. Extended with zeros: *up to 2^(8n) − 1*.
6. With the sign: v is a new name, −2^(8n−1) to 2^(8n−1) − 1. d holds v (64), or v (32, clear).

**`store [x], n = y`** Machine: the n bytes at x become the lowest of y. State: n bytes are reached to write. Then:

- A place on the stack: all values that share a byte with it are forgotten. If n = 8 and y is a register or a number, the place holds what y holds. If n = 4, y is read at 32 bits; *up to m*, or a sum with W = 32, as (32, clear), is what the place holds.
- Memory with a promise: it has to be a whole element. y is read at 8n bits, has to be a sum with W = 8n, and is made exact without a sign; if that fails, refused. `B − 1 −` that is shown.
- Doors: refused.
- Otherwise nothing.

**`touch [x], n`**, to read or to write, aligned to z. Machine: n bytes at x are read, or become anything. State: they are reached. To write at a place on the stack: all values that share a byte with it are forgotten. To write to memory with a promise, and any touch of shared memory or doors, is refused.

**`shared [x], n`** Machine: n bytes at x are changed in one step that cannot be divided, seen by all processors. State: they are reached to write. It has to be shared memory.

## 4.7 Flags

**`compare x, y (w)`** Machine: the flags say how x and y are related at w bits, for all conditions. State: x is read at w bits, then y. If a reading gives no sum, and what was read is just a register r, r gets a new name with the range 0 to 2^w − 1 and from now on holds it (w), or (64) if w is 64; that is then what the reading gave. If both give sums with W = w, the flags hold their comparison. Otherwise nothing.

**`result d (w)`**, *plain*, *signed* or *full*. Machine: the flags say whether the lowest w bits of d are 0, and what the highest of them is. That is plain. If signed, they answer the conditions with a sign as a comparison with 0 would. If full, all conditions. (On ARM64 `ands` clears the carry where a comparison with 0 would set it. So it is signed and not full.) State: the flags hold the result in d.

**`carry x, y (w)`** Machine: nothing yet. The next `result` comes from the addition x + y at w bits, and then *below* is true if `(x mod 2^w) + (y mod 2^w)` reaches 2^w, and *above or equal* if not. State: x is read at w bits, then y. If both give sums with W = w, the flags get with that result, as its carry, the comparison of `−1 − y` with x, if that is not long. (The addition reaches 2^w exactly if 2^w − 1 − y is below x.) Otherwise nothing.

**`lost`** Machine: the flags become anything. State: they hold nothing.

## 4.8 Going elsewhere

They are explained on [page 5](5_Walk.md).

**`jump c, place`**, **`go place`**, **`call place`**, **`call x`** (a door), **`return`**, and **`needs k`**: the instruction exists only on some processors.
