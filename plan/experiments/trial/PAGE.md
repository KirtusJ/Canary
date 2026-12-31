# Rows, in one page

A function is a head and rows. Each row becomes a few fixed instructions, for x86-64 and for ARM64. Nothing is optimized:
what you write is what runs. Afterwards a checker follows the machine code and accepts it only if it can show, for every
input the head allows, that all memory accesses are inside the arrays and that the function ends.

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

HEAD    Inputs are numbers (u8 u16 u32 u64 i8 i16 i32 i64 size; no type means size, 64 bits) or arrays:
        `read T[count]`, `write T[count]` (write includes reading). Counts and `needs`/`gives` are sums of inputs.
        `write u32[n] below n`: every element is and must stay below n, so an element can be used as an index unchecked.
        A `below` array may only be written with numbers the checker can show to be below.
NAMES   A name is a register. It begins with its first assignment and is a 64-bit number, or say the type: `x: u32 = a + b`.
        32-bit names calculate modulo 2^32, i64 and i32 names compare with sign. About 12 names fit at once (x86-64);
        `drop x, y` ends names, their registers can be used by later names.
ROWS    x = 5    x = y    x = y + z    x = y - 3    x += y    and the same with - * & | ^ << >>
        x = y / z    x = y % z    z must be a name, and shown not to be 0
        x y = a * b     the full product: low half in x, high half in y
        x = top a * b   only the high half
        x = a[i]    x = a[i + 3]    a[i] = x    a[i + 1] = 0      i counts elements. Reading fills up to 64 bits,
                    with the sign for i8 to i32 arrays. Writing takes the low part of x.
        x = y if a < b else z
        x = first y     the place of the lowest bit that is set in y
        if a < b -> name       == != < <= > >=     the second side is a name or a number
        link name              a place to jump to        -> name    go there
        return x               return
        On the right side there is one operation only. x = y - x is refused (on x86-64 it would destroy x): use another name.
VECTORS 16 bytes: u8x16 u16x8 u32x4 u64x2.
        v: u8x16 = a[i]      reads 16 bytes from element i on (all must be inside)      a[i] = v
        v: u8x16 = 0         v: u8x16 = splat x        all lanes x
        v = v + w    - & | ^ ==      lane by lane; == gives all ones or all zeros
        v: u16x8 = low w     w: u8x16. The lower 8 lanes made wider. `high w` the upper 8. u16x8 to u32x4, u32x4 to u64x2 too
        x = total v          the sum of all lanes, for u8x16 and u64x2
        if any v -> name     if none v -> name      is any byte not zero?
        x = first v          place of the first byte that is not 0, 16 if there is none
CHECKER It learns from comparisons: after `if i >= n -> out` it knows i < n. It finds loop rules itself, best when loops count
        up with an index and compare with < or >=. It says where it failed and what it could not show.
