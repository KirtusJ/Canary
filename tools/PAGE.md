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
| inputs | at most six: numbers `u8 u16 u32 u64 i8 i16 i32 i64`, no type means 64 bits without a sign; memory `read T[count]`, `write T[count]` (reading too), `shared T[count]`. Elements can also be `b16 b64`, blocks of so many bytes |
| `below` | `write u32[n] below n`: every element is and stays below n. What is read from it can be used as a place without a comparison. What is written to it has to be shown to be below |
| `keep` | before an input or the first use of a name: it outlives calls |
| counts, needs, gives | sums of inputs that are numbers: `2*n + 1`. `needs` and `gives` take comparisons `< <= > >= ==`, with commas between. In `gives` the result is called `result` |
| `like` | `like n = 4, k = 1`: an example that fulfils the head. Only needed if none is found |
| result | a number type, or the name of an input that is memory: its address comes back |

**Names** are registers. A name begins with its first value and has 64 bits, or the type you give it: `x: u32 = a + b`. Names of 32 bits calculate modulo 2^32, and names with `i` compare with a sign. About 12 names fit at once. `drop x, y` ends names and makes room. After a call only names marked `keep` have a value.

**Rows** (one operation on the right side):

| | |
|---|---|
| `x = 5` `x = y` `x = y + z` `x = y - 3` `x += y` | also `* & \| ^ << >>`. `x = 20 - y` too, but not `x = y - x` |
| `x = y / z` `x = y % z` | z is a name and has to be shown not to be 0 |
| `x y = a * b` `x = top a * b` | the full product, low half in x and high half in y. Only the high half |
| `x y += a b` `x y -= a b` | numbers of 128 bits, low half first |
| `x = a[i]` `x = a[i + 3]` `a[i] = x` `a[i + 1] = 0` | i counts elements. Reading fills up to 64 bits, with the sign for `i` elements. Writing takes the low part |
| `x = y if a < b else z` | also `<= > >= == !=` |
| `x = first y` | the place of the lowest bit that is 1. y must not be 0 |
| `x = rotate y 7` `x = swap y` | turned right by a number; bytes in reverse order |
| `x = f(a, 3)` `f(a, b)` | a function that stands before this one |
| `room: local u64[8]` | memory of its own for the length of the call, at most 4064 bytes in all. Its first contents are not known |

**Links.** `link name` is a place to arrive at, `-> name` goes there, `if a < b -> name` goes there if it holds. The second side is a name or a number. `return x`, or `return`.

**Vectors** have 16 bytes: `u8x16 u16x8 u32x4 u64x2`. `v: u8x16 = a[i]` reads 16 bytes from element i on, and all of them have to be inside. `v: u8x16 = 0`, `splat x`, `v + w` and `- & | ^ ==` lane by lane, `low v` and `high v` make the lower or upper lanes wider, `total v` adds all lanes of `u8x16` or `u64x2`. `if any v -> name`, `if none v -> name`. `first v`: the place of the first byte that is not 0, or 16.

**The checker** learns from comparisons: after `if i >= n -> out` it knows i < n. The scout finds what holds at each link, best when a loop counts with an index. If something cannot be shown, you get the place and the sum that would have to be 0 or more.
