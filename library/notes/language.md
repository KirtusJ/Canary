# What the language lacks, and where the page misled

Collected while the library was written, on 24 December 2026. The factors are times of rows against the best of 0.1 (compiled C for x86-64-v3) and gcc -O2, from the table in [the README](../README.md#speed).

## Missing rows, by how much they would help

1. **Fractions in vectors.** `f64x2`, `f32x4` with `+ - *`, `splat`, and a way to add the lanes or take one out. `dot_f32` 5 times slower, `add_f32` 6, `sum_f64` and `dot_f64` 3. The versions given as bytes show that 16 bytes are enough to be as fast as 0.1 for every x86-64.
2. **Comparing lanes, or the smaller and larger of two lanes.** Only `==` exists. `range_i32` 9 times slower. With `<` filling lanes as `==` does, `&`, `|` and `^` choose, so one row would be enough. SSE2 has it with a sign for 8, 16 and 32 bits; the smaller and larger for all kinds need SSE4.1.
3. **Bytes of a vector by a table of 16** (`pshufb`, `tbl`), and **shifts of lanes by a number.** `hex_write` 6 times slower, `hex_read` 5. Also for base64 and for other checks of letters. `pshufb` needs SSSE3. Shifts alone exist everywhere and would already do for `hex_write`.
4. **A mask as a number**: `m = mask v`, one bit for each byte (`pmovmskb`; on ARM64 four bits for each byte, or the `shrn` way), with a count of ones. Then counting is one row, and after a candidate that fails the search goes on in the same block instead of reading it again.
5. **CRC-32C.** 8 times slower with a table than with the instruction. As a row only if more people need it; given as bytes it works today.
6. **Weaker steps on shared memory**: reading that sees all that was written before (`acquire`) and writing after all before (`release`). Now writing is one step in one order for all, which is `xchg` on x86-64: `unlock` 4 times slower, `ring_put` 2. A lock and a ring need no more than the weaker ones.
7. **32 bytes.** `set`, `same`, `sum_u32`, `find_u8` take 1.5 to 3 times as long as 0.1 with AVX2. Against 0.1 for every x86-64 and against gcc -O2 the rows are as fast or faster. So this matters less than it looks.
8. **A choice by a comparison of fractions**: `z = 1 if x < y else 0` is refused ("a whole number is needed"). And **the opposite of a comparison**: `if not x < y -> next`. With what is no number `x >= y` is not the same. `within` needs a jump over a jump for each of its six comparisons, and is 2 times slower.
9. **The highest bit that is 1** (`last y`), as `first y` is the lowest. For the number of digits, for sizes, for the logarithm.
10. **Reading eight bytes anywhere.** `q: u64[] = a + i` and then `x = q[0]` is two rows, one name more and one instruction more. This was needed in 11 functions. `x: u64 = a[i …]` for a `u8[]` would do.

## Functions and files

11. **A function that is only for its neighbours.** `canary object` and `canary header` show all functions. `eight`, `home` or `zeros` would collide in a larger C program, so the parts here are called `canary_part_…`.
12. **Rows for one processor, bytes for the other.** A body is either rows for both or bytes. A function with a good instruction on one processor needs bytes for both.
13. **Bytes cannot use a constant table and cannot call.** The 64 constants of SHA-256 come as an input from a function in rows, which costs a call. That works well.
14. **One text cannot use another.** `order_u32` has to stand in the file of `sort_u64`, and `sha256_end` cannot call `move`.

## Where the page or the command misled

15. **`x >> k` with a name k needs an x86-64-v3 processor.** The page only says so of shared memory on ARM64. The first version of `sort` needed AVX2 because of it, and only the last line of `canary make` told. (It says "AVX2"; what is used is BMI2.) `sort` now reads the byte from memory. There should be a form for every x86-64: a shift by `cl`, or a sentence on the page.

        fn f(x, k) -> u64
            y = x >> k
            return y

16. **`keep` before memory of its own is ignored**, and then the message says "Write keep m where it begins", which is what stands there. A second name helps: `own: local u64[2]`, `keep m = own`.

        fn g(x) -> u64
            return x
        fn f(x) -> u64
            keep m: local u64[2]
            m[0] = x
            y = g(x)
            m[1] = y
            return y

17. **One text, two answers.** `y: f32 = x` with x of 64 bits without a sign is accepted for ARM64 and refused for x86-64 ("make it f64 or i64 first").
18. **Bytes on more than one line** need `on x86-64` on each line. The page shows only one line. The message for a second line without it is "fn is needed here, and not: f7d8".
19. **`-1 - x` for a `u64`** is refused, as the page says. `x ^ 0xffffffffffffffff` is the way. A sentence would help, because `not x` is asked for often.
20. **"About 12 names fit at once"**: on x86-64 13, of them 6 kept. An address cannot be put into memory of its own and taken back, so a function with calls can have at most 6 pieces of memory, counts and other kept names together. `json` has to keep one of its counts in memory and compare it again after each reading.
21. **The message of a refusal** names the sum, but with the names x10, x11. The names of the text (`i`, `e`) would say at once what is missing. Once the sum was one that no program could fulfil (`-x15 - 79228162458924105381005230080 >= 0`, `reach` without its `if tail >= n`).

## What was good

Both processors from one text worked at the first attempt for nearly every function: no function has a line for one processor only, and the judges found no difference between them. All bodies given as bytes, 8 for each processor, were accepted at once. The judge found one mistake in them (a constant read from the wrong place), which is inside of the memory of the contract, so no checker could see it.
