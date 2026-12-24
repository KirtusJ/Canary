# 6 Processors

Which instructions exist, and which bits and bytes belong to them, stands in two lists: [x86-64.txt](x86-64.txt) and [arm64.txt](arm64.txt). They are part of the rules. This page says how to read them, and which steps the last word of a line means. What is not in a list, or breaks a condition, is refused.

`result` with nothing behind it is plain. `w` is the width of an operation, `D`, `a`, `b`, `t`, `u` are explained below. A step without a width has the width w. Steps end when one of them ends the way.

# x86-64

## 6.1 One line

`map:prefix:opcode conditions | operands | width | needs | meaning`

| | |
|---|---|
| map | 0 opcodes of one byte, 1 those after `0f`, 2 after `0f 38`, 3 after `0f 3a` |
| prefix | `-` none, `66`, `f3`, `f2`; `o` none or `66` |
| opcode | two hexadecimal digits; two with `-` between, all from the first to the last; `+r` eight in a row, `+c` sixteen; or eight bits, `kkk` any (chooses the meaning) and the last `w` any |
| `/0` to `/7` | the middle field of the ModRM byte (bits 3 to 5) has this value. `/k`: it chooses the meaning |
| `v`, `*`, neither | only with VEX, with or without, only without |
| `m`, `r` | the operand `rm` is in memory, is a register. The lowest field of ModRM is then below: |
| `rm0` … | the lowest field of ModRM has this value (the bit REX.B does not count) |
| `W0 W1 L0 L1` | the bit W (of REX or VEX) or L is 0 or 1 |
| `lock` | with the prefix `f0`. Without this word, never |
| `v3` | the field vvvv of VEX may name a register. Without this word it has to be unused (all ones) |
| `norex` | no REX prefix at all |
| `B0` | REX.B is 0 |
| `fill` | idle prefixes are allowed: `2e`, and `66` more than once |

**Operands**, the first is a, the second b: `reg` the middle field of ModRM, `rm` the other one, `low` the lowest three bits of the opcode, `acc` rax, `vex` the register in vvvv, `one` the number 1, `cl` the register rcx. Then a number of 1 byte (`i8`), of 1, 2, 4, 4 bytes for a width of 8, 16, 32, 64 (`iz`), of 4 bytes, or 8 with W (`iv`); all with a sign. If there is no second operand but a number, b is the number.

**Width**, small letters: `b` 8 bits. `y` 32, or 64 with W. `z` the same, or 16 with the prefix 66 and without W. `g` 8 if the lowest bit of the opcode is 0, otherwise as `z`. `q` 64. A digit 1, 2 or 4 behind it: b has so many bytes, not w.

**Width**, capital letters, for vectors: how many bytes of memory: `B W D Q X` 1, 2, 4, 8, 16. `V` 16, or 32 with L. `H`, `Q4`, `Q8` a half, a quarter, an eighth of `V`. `Dq` 8, or 32 with L. Then `w`: written, not read. `u`: any address. `a`: aligned to its size, also with VEX. Neither `u` nor `a`: without VEX, 16 bytes are aligned to 16; everything else may stand anywhere. w is 32, or 64 with W.

**Needs:** 1 `v2` (SSE3, SSSE3, SSE4.1, SSE4.2, POPCNT), 2 `v3` (AVX, AVX2, BMI1, BMI2, FMA, LZCNT, F16C), 4 `aes` (AES, PCLMUL), 8 `sha`. An instruction with VEX always needs 2, whatever its line says about `v2` and `v3`, and never 1. `i8<8` and the like are conditions for the number.

## 6.2 From bytes to a line

1. **Prefixes** in any order: `66` (a second one is idle), one of `f3` and `f2` (at most one), `f0` (at most one), `2e` (idle).
2. **VEX.** If the next byte is `c5` or `c4`, there must have been no prefix. `c5` takes one byte more, `R vvvv L pp`; map is 1. `c4` takes two, `R X B mmmmm` and `W vvvv L pp`; map is mmmmm, from 1 to 3. R, X, B and vvvv are stored inverted.
3. Otherwise `66` and one of `f3`, `f2` together are refused. A byte `40` to `4f` is **REX**, `0100 W R X B`. Then come the opcode bytes. `0f`, `0f 38`, `0f 3a` choose the map.
4. If a line for this map and opcode has an operand `reg` or `rm`, **ModRM** follows. (All lines for one map and opcode agree in this.) The line is the one whose conditions all hold. There is never more than one.
5. If the highest two bits of ModRM are not `11`, `rm` is in memory. Its address:
   - lowest field 4: a byte **SIB** follows, `scale index base`: index (with X) times 1, 2, 4, 8; index 4 without X: none. Base (with B); base 5 with the highest two bits of ModRM `00`: none, and 4 bytes follow.
   - lowest field 5 with `00`: 4 bytes follow, added to the place behind this instruction (**a place in the data**, 6.4).
   - otherwise the register in the lowest field, with B.
   - highest two bits `01`: 1 byte more, `10`: 4 bytes, both with a sign, added.
   - An address without base, index and place is refused.
6. The number, if the line has one. The whole instruction has at most 15 bytes.

A register of 8 bits with the number 4 to 7 without REX is one of `ah ch dh bh`, for w = 8 and for b of one byte: bits 8 to 15 of rax, rcx, rdx, rbx. It can only be read, as b, or as a in ALU 7 (cmp) and TEST. Before the steps comes `shr t = rax …, 8 (16)`, and t takes its place. Refused: as any other a; if the other operand is in memory, except for MOV; if the other one is such a register too, except in TEST the same one; in LOCKED, XCHG, XADD and CMPXCHG.

## 6.3 What the meanings are

**a and b in memory.** If the steps below name b as something to read, and b is in memory, `load t = [b], bytes of b` comes first, and b is t. The same for a. (Only one of them can be in memory.)

**D and `put`.** If a is a register and w ≥ 32, D is a, and `put` is nothing. Otherwise D is t, and `put` is `merge a = t (w)` for a register and `store [a], w/8 = t` for memory. a as something written may not be rsp, except in `ALU` with w = 64, `LEA` with w = 64, and `MOV` between registers with w = 64.

| Meaning | Steps |
|---|---|
| ALU 0 add | `carry a, b` · `set D = a + b, w` · `result D` · put |
| 1 or | `or D = a, b` · `result D` full · put |
| 2 adc | `set u = a + b, w` · `pick t = below ? 1 : 0 (64)` · `set D = u + t, w` · lost · put |
| 3 sbb | a and b the same register: `pick t = below ? 1 : 0 (64)` · `set D = −t, w`. Otherwise `set u = a − b, w` · `pick t = below ? 1 : 0 (64)` · `set D = u − t, w`. Then lost · put |
| 4 and | `and D = a, b` · `result D` full · put |
| 5 sub | `compare a, b` · `set D = a − b, w` · put |
| 6 xor | `xor D = a, b` · `result D` full · put |
| 7 cmp | `compare a, b` |
| LOCKED 0 to 6 | `shared [a], w/8` · lost. 7: refused |
| LOCKED1, INC, DEC, NOT, NEG with `lock` | the same |
| TEST | the same register twice: `compare a, 0`. Otherwise `and t = a, b` · `result t` full |
| INC, DEC | `set D = a ± 1, w` · `result D` · put |
| NEG | `set D = −a, w` · `result D` · put |
| NOT | `set D = −1 − a, w` · put |
| SHIFT 4 (left), 5 (right), 7 (right with sign) | by a number, k = its value mod 64 if w = 64, mod 32 otherwise; k = 0 or k ≥ w is refused. 4: `set D = 2^k·a, w`. 5: `shr D = a, k`. 7: `sar D = a, k`, with w < 32 `some D ≤ 2^w − 1`. Then `result D` · put. By `cl`: 5: `under D = a, a`, others `some D ≤ 2^w − 1`. Then lost · put |
| SHIFT 0, 1 (turn around) | `some D ≤ 2^w − 1` · lost · put. a is still loaded. Others are refused |
| MOV | b a register or number, a in memory: `store [a], w/8 = b`. b in memory: w ≥ 32: `load a = [b], w/8`; w < 32: `load t = [b], w/8` · `merge a = t`. Otherwise w ≥ 32: `set a = b, w`, w < 32: `merge a = b` |
| MOVZX, MOVSX | n the bytes of b. In memory: `load a = [b], n`, with zeros or the sign to w bits. Otherwise `set a = b, 8n` or `sign a = b, 8n (w)` |
| LEA | `set a =` the address `, w` |
| PUSH | `set rsp = rsp − 8, 64` · `store [rsp], 8 = a`, or the number (of 4 bytes). a may not be rsp |
| POP | `load a = [rsp], 8` · `set rsp = rsp + 8, 64`. a may not be rsp |
| LEAVE | `set rsp = rbp, 64` · then POP of rbp |
| XCHGA | a register with rax: `set u = a, 64` · `set a = b, w` · `set b = u, w` |
| XCHG | a register: w ≥ 32, as XCHGA; w < 32: refused. a in memory (with or without `lock`): `shared [a], w/8` · then b: w ≥ 32: `some b ≤ 2^w − 1`, otherwise `some b ≤ 2^64 − 1` |
| XADD | `shared [a], w/8` · b as in XCHG · lost |
| CMPXCHG | `shared [a], w/8` · `some rax ≤ 2^64 − 1` · lost |
| IMUL | with a number: `mul a = b, number`. Without: `mul a = a, b`. Then lost |
| MUL (f7/4, f7/5) | f7/4: `under u = rax, a` · `mul rax = rax, a` · `under rdx = u, u`. f7/5: `some rax ≤ 2^w − 1` · `some rdx ≤ 2^w − 1`; a in memory is still loaded. Then lost |
| DIV | `zero rdx` · `divide rax, rdx = rax, a` stops · lost |
| DIV8 | (w = 8) `set t = a, 8` · `divide u, t = rax, t (16)` stops · 255 − u is shown, or the processor could stop there · `set u = u + 256·t, 64` · `merge rax = u (16)` · lost |
| CWDE | `sign rax = rax, w/2 (w)` |
| CDQ | `sar rdx = rax, w − 1` |
| CMOV | `pick a = c ? b : a`. b in memory is always loaded |
| SETCC | `pick t = c ? 1 : 0 (64)` · put. (w = 8, D = t) |
| LOST | b or a in memory is loaded · lost |
| ONES, FIRST, TOP | `ones`, `first`, `top a = b` · lost |
| SOME, SOMEL, SOMER | `some a ≤ 2^w − 1`. b in memory is loaded. SOMEL: then lost. SOMER: then `result a` |
| CRC | as SOME, with 2^32 − 1 |
| UNDER, UNDERR | `under a = b, b`. UNDERR: then `result a` |
| MULX | `some` third register `≤ 2^w − 1` · `some a ≤ 2^w − 1`. b in memory is loaded |
| NOP | nothing |
| JCC, JMP, CALL | `jump c`, `go`, `call` to the place behind the instruction plus the number |
| CALLX | a in memory: loaded first. `call a` |
| RET | `return` |
| VEC | if a or b is in memory: `touch` it, as many bytes and aligned as the width says, written or read |
| VECL | the same · lost |
| MASK1, MASK4, MASK8 | `some a ≤ 2^(V bytes / 1, 4, 8) − 1` |
| EXTRACT | a in memory: `touch`. Otherwise `some a ≤ 2^(8·bytes) − 1` |
| CVT | b in memory: `touch` · `some a ≤ 2^w − 1` |

Everywhere: a register written with w ≥ 32 may not be rsp except where 6.3 says so; a register written with w < 32 by a step other than `put` or MOV does not occur.

**Conditions** by the lowest four bits of the opcode: 0, 1 unknown · 2 below · 3 above or equal · 4 equal · 5 not equal · 6 below or equal · 7 above · 8 minus · 9 plus · a, b unknown · c less · d greater or equal · e less or equal · f greater.

## 6.4 Places in the data

An address made from the place of an instruction is a place p in memory, counted from the first byte of the code. The data begins at the distance that the layout says (2.1). There has to be a constant table among those the function uses (2.6) with `beginning ≤ p < end`. The address is then the sum `name of the table + (p − beginning)`. If there is none, it is refused.

On x86-64 the address has no register in it. On ARM64 the same holds.

# ARM64

## 6.5 One line

`pattern | condition | needs | meaning`

The pattern has the 32 bits of the instruction, the highest first. 0 and 1 have to be there. Letters and dots may be anything. There is never more than one line that fits.

| Condition | |
|---|---|
| shift | bits 22, 23 are not 3 |
| dmb | bits 8, 9 are not 0 |
| crc | bits 10, 11 are 3 exactly if bit 31 is 1 |
| rev | bit 31 is 1, or bits 10, 11 are not 3 |
| not3 | bits 30, 31 are not 3 |
| sw | bits 23, 24 are not 0 |
| ldst | bits 30, 31 are below 2, or bits 22, 23 are not 3 |
| ldstv | bit 23 is 0, or bits 30, 31 are 0 |
| twos | bits 10, 11 are not 3, or bit 30 is 1 |
| extr | bit 22 is what bit 31 is, and if that is 0, bit 15 is 0 |

**Needs:** 1 lse, 2 crc, 4 aes, 8 sha (sha2).

## 6.6 Fields

d is bits 0 to 4, n bits 5 to 9, m bits 16 to 20. w is 64 if bit 31 is 1, otherwise 32, unless something else is said.

- As something read, register 31 is the number 0. Where the text says **n or sp**, it is the stack pointer.
- As something written, register 31 is u (the result is lost), and register 18 is refused. Where the text says **d or sp**, 31 is the stack pointer, and then w has to be 64.
- Places of jumps are counted in instructions of 4 bytes from the instruction itself. Numbers have a sign where the text says so.

**Conditions:** 0 equal · 1 not equal · 2 above or equal · 3 below · 4 minus · 5 plus · 6, 7 unknown · 8 above · 9 below or equal · 10 greater or equal · 11 less · 12 greater · 13 less or equal · 14, 15 always.

**m moved** (LOGIC, ADD): kind in bits 22, 23, k in bits 10 to 15, k < w. k = 0: m. Kind 0: the expression 2^k·m. Kind 1: `shr u = m, k`, and u. Kind 2: `sar u = m, k`, and u. Kind 3: `some u ≤ 2^w − 1`, and u.

**m widened** (ADDX, INDEX): kind in bits 13 to 15. 3 and 7: m. 0, 1, 2: `set u = m, 8·2^kind`, and u. 4, 5, 6: `sign u = m, 8·2^(kind − 4) (64)`, and u. Then times 2^k.

## 6.7 What the meanings are

| Meaning | Steps |
|---|---|
| ADR | i = bits 5 to 23 times 4 plus bits 29, 30, with a sign (21 bits). `set d =` the place in the data at this instruction plus i `, 64` |
| ADDI | i = bits 10 to 21, times 4096 if bit 22 is 1. o = bit 30, S = bit 29. S = 0: `set d or sp = (n or sp) ± i, w`, minus if o. S = 1, o = 1: `compare (n or sp), i` · `set d = (n or sp) − i, w`. S = 1, o = 0: i = 0 is refused; `compare (n or sp), −i` · `set d = (n or sp) + i, w` |
| ADD | y is m moved. As ADDI with n and y; no sp. S = 1, o = 0: `set d = n + y, w` · `result d`. (`result u` if d is 31) |
| ADDX | k = bits 10 to 12, at most 4. y is m widened, times 2^k. n or sp; d or sp if S = 0. S = 1, o = 0: as in ADD |
| LOGICI | b is the pattern of N (bit 22), r (16 to 21), s (10 to 15), see below. As LOGIC with b; S = 0: d or sp |
| LOGIC | y is m moved. If bit 21 is 1, y is −1 − y. Unless y is a number or just a register: `set t = y, w`, and y is t. By bits 29, 30: 0 `and d = n, y` · 1 `or d = n, y` · 2 `xor d = n, y` · 3 `and d = n, y` · `result d` signed. If n is 31 and the operation 1 or 2, instead of all this `set d = y, w`, with y as the expression |
| MOVE | v = bits 5 to 20, s = 16 times bits 21, 22, s < w. By bits 29, 30: 0: `set d = −1 − v·2^s, w`. 2: `set d = v·2^s, w`. 3: `set u = d, 64` · then if u holds a number, `set d =` that number with bits s to s + 15 replaced by v `, w`; otherwise `some d ≤ 2^w − 1`. 1: refused. Numbers are taken with the sign of their 64 bits, so that they lie from −2^63 to 2^63 − 1 |
| FIELD | r = bits 16 to 21, s = bits 10 to 15, both below w; bit 22 equals bit 31; else refused. By bits 29, 30: **2**, without sign: s = w − 1: r = 0: `set d = n, w`, else `shr d = n, r`. Else s ≥ r: `set u = n, s + 1` · r = 0: `set d = u, 64`, else `shr d = u, r (64)`. Else s + 1 = r: `set d = 2^(w−r)·n, w`. Else `set u = n, s + 1` · `set d = 2^(w−r)·u, w`. **0**, with sign: s = w − 1: r = 0: `set d = n, w`, else `sar d = n, r`. Else `sign u = n, s + 1 (64)` · s ≥ r: if r > 0 `sar u = u, r (64)` · `set d = u, w`. s < r: `set d = 2^(w−r)·u, w`. **1**: `some d ≤ 2^w − 1`. 3: refused |
| CARRY | `some d ≤ 2^w − 1`; bit 29: lost |
| SELECT | c by bits 12 to 15 (14, 15 refused). y: bit 30, bit 10: 0 0 m · 0 1 m + 1 · 1 0 −1 − m · 1 1 −m. `pick d = c ? n : y` |
| DIVIDE | bit 10 = 0: `divide t, u = n, m`, does not stop · `set d = t, 64`. 1: `some d ≤ 2^w − 1` |
| SHIFTR | `under d = n, n` |
| SOME, SOME8, SOME16, SOME32, SOME64 | `some d ≤ 2^w − 1`, or 2^8 − 1 and so on |
| TURN, ZEROS | `turn`, `zeros d = n` |
| MADD | a = bits 10 to 14, bit 15 for minus. a = 31 and plus: `mul d = n, m`. Otherwise `mul u = n, m` · `set d = a ± u, w` |
| MADDL | bit 23: without sign. `set t = n, 32` · `set u = m, 32`, or with sign `sign t = n, 32 (64)` · `sign u = m, 32 (64)`. Then as MADD with t and u, all at 64 bits: a = 31 and plus: `mul d = t, u`. Otherwise `mul u = t, u` · `set d = a ± u, 64` |
| HIGH | `under d = n, m` |
| B, BL | `go`, `call`; the distance is bits 0 to 25, with a sign |
| BLR | `call n`; 31 is refused |
| RET | `return` |
| BCOND | `jump c`, c by bits 0 to 3 (14, 15 refused); the distance is bits 5 to 23, with a sign |
| CBZ | `compare d, 0` · `jump equal` (bit 24: not equal), distance as BCOND · lost |
| TBZ | k = bits 19 to 23, plus 32 if bit 31. The distance is bits 5 to 18, with a sign. k = 31 or 63: `compare d, 0 (k + 1)` · `jump` greater or equal (bit 24: less). Otherwise `set u = d, k + 1` · if k > 0 `shr u = u, k (64)` · `compare u, 0 (64)` · `jump` equal (bit 24: not equal). Then lost |
| LOST | lost |
| NOP | nothing |

**Numbers and vectors in memory.** Bit 26 = 1 means a vector register. Reading then is `touch … read`, writing `touch … write`, aligned to 1. A vector register that is written, by reading memory or by V, may not be one of 8 to 15: their lower halves belong to the caller. Refused. For numbers, reading is `load`, writing `store` of the register (31: the number 0), and "size" is 2^(bits 30, 31).

| Meaning | |
|---|---|
| LITERAL | the place in the data at this instruction plus bits 5 to 23 times 4, with a sign. Numbers: bits 30, 31: 0 4 bytes, 1 8 bytes, 2 4 bytes with the sign to 64. Vectors: 4, 8, 16 bytes |
| OFFSET | the address is n or sp, plus bits 10 to 21 times the size |
| OFFSET9 | plus bits 12 to 20, with a sign |
| INDEX | plus m widened, times the size if bit 12 is 1 |
| POST | at n or sp; afterwards `set (n or sp) = (n or sp) + bits 12 to 20, 64` |
| PRE | `set (n or sp) = (n or sp) + bits 12 to 20, 64`; then at n or sp |
| | For these: numbers, by bits 22, 23: 0 write, 1 read with zeros, 2 read with the sign to 64, 3 to 32. Size 8 with 2 is a hint: nothing happens, but in POST and PRE it is refused. Vectors: the size is 16 if bit 23 is 1; bit 22: read. In POST and PRE a number's register may not be n (unless n is sp), and n may not be 18 |
| PAIR | two of the same size, the second register t₂ in bits 10 to 14. Numbers: 8 bytes with bits 30, 31 = 2, otherwise 4 (1: read with the sign to 64; writing refused). Vectors: 4, 8, 16. Bit 22: read. i = bits 15 to 21, with a sign, times the size. Bits 23, 24: 0, 2 at n or sp plus i; 1 at n or sp, afterwards added; 3 added first. If read, the two may not be the same; if added, neither may be n (numbers; unless n is sp), and n not 18. If two numbers are read without adding, first `set u =` the address `, 64`, and u is used |
| LDXR | `shared [n or sp], size` · `some d ≤ 2^(8·size) − 1` |
| STXR | `shared [n or sp], size` · `some m ≤ 1`. m may not be d or n, unless it is 31 |
| LDAR | `load d = [n or sp], size`, aligned to it |
| STLR | `store [n or sp], size = d`, aligned to it |
| LSE | `shared [n or sp], size` · `some d ≤ 2^(8·size) − 1` |
| CAS | `shared [n or sp], size` · `some m ≤ 2^(8·size) − 1` |
| MULTIPLE | `touch` at n or sp: r registers of 8 or 16 bytes (bit 30), r by bits 12 to 15: 0, 2: 4 · 4, 6: 3 · 7: 1 · 8, 10: 2. Bit 22: read, registers d and the r − 1 behind it are written. If bit 23: afterwards added to n or sp: m, or if m is 31, the bytes. n not 18 |
| SINGLE | r = 2·bit 13 + bit 21 + 1 elements. Bits 14, 15: 0 1 byte · 1 2 · 2 4, or 8 if bit 10 · 3 2^(bits 10, 11). The rest as MULTIPLE |
| V | vector register d is written |

**The pattern of a number** (LOGICI): e = the place of the highest bit set in `N·64 + (63 − s)`. e has to be at least 1, and with w = 32 N has to be 0. Elements have 2^e bits. S = s mod 2^e, not 2^e − 1; R = r mod 2^e. An element is S + 1 ones at the bottom, turned right by R within its 2^e bits. It is repeated to fill w bits.
