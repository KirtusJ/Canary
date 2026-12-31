# Canary in one page

You write a function as a head and **rows**. Each row becomes a few fixed machine instructions, for x86-64 and for ARM64. Nothing is optimized: what you write is what runs. Then a checker follows the machine code and accepts it only if it can show, for every input the head allows, that all memory is used as promised. It also says whether the function always ends.

```
# The place of the first x in a, or n
fn find(a: read u8[n], n, x: u8) -> size gives result <= n
    i = 0
  link more
    if i >= n -> none
    y = a[i]
    if y == x -> none
    i += 1
    -> more
  link none
    return i
```

**Head.** `fn name(inputs) -> type needs … gives … like …`

| | |
|---|---|
| inputs | at most six: numbers `u8 u16 u32 u64 i8 i16 i32 i64`, no type means 64 bits without a sign; besides them eight fractions `f32 f64`; memory `read T[count]`, `write T[count]` (reading too), `shared T[count]`. Elements can also be `b16 b64`, blocks of so many bytes |
| `below` | `write u32[n] below n`: every element is and stays below n. What is read from it can be used as a place without a comparison. What is written to it has to be shown to be below |
| `keep` | before an input or the first use of a name: it gets a register that outlives calls. Not needed: what is used after a call gets one by itself |
| counts, needs, gives | sums of inputs that are numbers: `2*n + 1`. `needs` and `gives` take comparisons `< <= > >= ==`, with commas between. In `gives` the result is called `result` |
| `like` | `like n = 4, k = 1`: an example that fulfils the head. Only needed if none is found |
| result | a number type, or the name of an input that is memory: its address comes back |

**Names** are registers. A name begins with its first value and keeps its type: `u64` if nothing is said, or `x: u32 = …` with one of `u64 i64 u32 i32`. (Inputs of 8 and 16 bits are names of 32 bits, with a sign if they are `i`.) A name has its register from its first row to the last one that can need it, and after that another name can have it. 13 fit at once, and of those that are needed after a call 6 (ARM64: 26 and 10). If there are too many, the message says which. `drop x` ends a name, so that nothing can use it any more by mistake.

A row takes the numbers of its names, calculates, and the name on the left keeps as many of the lowest bits as it has: everything counts modulo 2^64 or 2^32. Nothing else changes a width or a sign in silence:

- In a row for 64 bits a `u32` stands for its number. An `i32` has to be made `i64` first, and a name of 64 bits has to be cut before it stands in a row for 32: `y: u32 = x`.
- `<` and the others compare numbers, so both sides have a sign or neither (a `u32` may meet an `i64`). `>>` keeps the sign of an `i` name. `/` and `%` are for names without one.
- `x = y`, `x = a[i]` and `x = f(a)` work if every number of the one type is a number of the other. With the type written, `x: u32 = y`, any will do, and the lowest bits are kept.
- Memory, inputs of functions and results take the lowest bits of a name, as many as they have. An `i32` has to be made `i64` before it goes to a place of 64 bits.
- A number has to fit: 0 to 2^64 − 1 for `u64`, −2^31 to 2^31 − 1 for `i32`, and so on. `x: i64 = -5`, `if x < -3 -> l`.

`q = p` gives memory a second name. An address that was calculated says what stands there: `q: u8[] = p + n`, counted in bytes.

**Rows** (one operation on the right side):

| | |
|---|---|
| `x = 5` `x = y` `x = y + z` `x = y - 3` `x += y` | also `* & \| ^ << >> / %`. The first can be a number too: `x = 20 - y`. A name behind `<<` or `>>` counts modulo the width. What divides has to be shown not to be 0 |
| `x y = a * b` `x = top a * b` | the full product of two `u64`, low half in x and high half in y. Only the high half |
| `x y += a b` `x y -= a b` | numbers of 128 bits, low half first |
| `x = a[i]` `x = a[i + 3]` `x = a[7]` | i counts elements. For types see `x = y` |
| `a[i] = x` `a[i + 1] = 0` | takes the lowest bits of x |
| `x = y if a < b else z` | y and z can be numbers. Also `<= > >= == !=` |
| `x = first y` | the place of the lowest bit that is 1. If y is 0, x can be anything |
| `x = rotate y 7` `x = swap y` | turned right by a number; bytes in reverse order |
| `x = f(a, 3)` `f(a, b)` | a function that stands before this one |
| `room: local u64[8]` | memory of its own for the length of the call, at most 4064 bytes in all. Its first contents are not known |

**Links.** `link name` is a place to arrive at, `-> name` goes there, `if a < b -> name` goes there if it holds. The second side is a name or a number. `return x`, or `return`.

**Vectors** have 16 bytes: `u8x16 u16x8 u32x4 u64x2`. `v: u8x16 = a[i]` reads 16 bytes from element i on, and all of them have to be inside. `v: u8x16 = 0`, `splat x`, `v + w` and `- & | ^ ==` lane by lane, `low v` and `high v` make the lower or upper lanes wider, `total v` adds all lanes of `u8x16` or `u64x2`. `==` fills a lane with ones or zeros. `if any v -> name` goes there if some byte of v has its highest bit set, `if none v -> name` if none has. `first v`: the place of the first such byte, or 16.

**Fractions** have 64 or 32 bits and always say so when they begin: `x: f64 = a[i]`, `x: f64 = 1.5`, `x = y * 0.1`, `+ - * /`, `sqrt y`, `abs y`. `y: f64 = x` turns an `f32` or a whole number into one, `n: i64 = whole x` cuts it off towards 0 (x has to be within 64 bits, or the processors differ), `n = bits x` and `x: f64 = bits n` keep the bits. `if x < y -> name` with all six signs. If one is no number, only `!=` holds. Decimal numbers are taken to the nearest fraction. A fraction does not outlive a call.

**Constant tables** stand between functions: `table squares: u8 = 0 1 4 9 16`, on as many lines as needed. In a function `t = squares` gives a name to it, then `x = t[i]`. The checker knows its length and its largest element.

**Shared memory** `c: shared u64[n]` is for several threads. Each row on it is one step nothing can come between, in one order for all: `x = c[i]`, `c[i] = x`, `add c[i] 1`, also `and or xor`, `old = add c[i] x`, `old = exchange c[i] x`, `old = compare c[i] was new` (writes `new` only if `was` stands there; `old == was` says whether). `pause` between two tries. ARM64 needs the LSE instructions for all but reading and writing.

**Names for numbers** also stand between functions: `const PAGE = 4096`, `const WORDS = PAGE / 8`, with `+ - * / << |`, one kind of sign in a line. From the next line on the name is this number, everywhere: `k[p + WORDS]`, `read u64[WORDS]`, `if i >= WORDS -> out`.

**Doors** are functions of the program around it. It promises that they do what their heads say:

```
doors host
  door log(p: read u8[n], n) -> i32 stack 8192 ends many
fn greet(h: host, p: read u8[n], n) -> i32
    r: i32 = h.log(p, n)
    return r
```

`stack` is how much of it they may use (4096 if nothing is said), `ends` that they always return, `many` that several threads may use them at once.

**Machine code.** A body can also be given as the bytes of its instructions, for one processor or for each. The checker treats it like any other. Bytes that no way leads to become instructions that stop, all others stay as they are:

```
fn fits(d: u32) -> u32 gives result <= 1
    on x86-64 81ff95357700 19c0 f7d8 c3
```

**The checker** learns from comparisons: after `if i >= n -> out` it knows i < n. The scout finds what holds at each link, best when a loop counts with an index. If something cannot be shown, you get the place and the sum that would have to be 0 or more.
