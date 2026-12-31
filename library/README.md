# The library, in Canary

The functions of Canary 0.1's library, written in the rows of Canary 0.2: one text for x86-64 and ARM64. The checker accepts all of them on both processors and says of each that it always ends. Each contract is as strong as in 0.1 or stronger.

**Status:** new, of 24 December 2026. Tried by the judges [below](#judges) and by [another review](https://github.com/KirtusJ/Canary/issues/13), which found no wrong result in 503,360 calls, three sentences that said too much, repaired since, and one wrong test, repaired too. Used by nobody yet. The checker shows that memory is used as promised, that the numbers under `gives` hold and that a function ends. It does not show that `sort` sorts. That is what the judges are for, and they only try.

## Use

```
canary make library/memory.txt -o memory.canary       for ARM64: --for arm64
canary object memory.canary -o memory.o
canary header memory.canary -o memory.h
```

```c
#include <stdio.h>
#include "memory.h"
int main(void) {
    char t[] = "canary in a mine";
    canary_move((uint8_t *)t + 10, (uint8_t *)t, 6);
    puts(t);                                           // canary in canary
}
```

`gcc program.c memory.o` is all it takes. The object file needs no other library. Each text stands alone; `given.txt` repeats the constants of SHA-256.

**The caller has to see to it** that the pieces of memory are as long as the contract says, that what stands behind `needs` holds, and that the processor has what the function needs. The header says all three. Pieces of memory should not overlap, except in `canary_move`. If they do, the functions stay inside of them, but the result can be anything.

**Names.** They kept the prefix `canary_`. An object file has one space for names with the whole program, and without the prefix the library would have a `random` that takes the place of the C library's, and an `add`, `next`, `hash` and `place` that collide with others. A program that uses 0.1 can also go on as it is. Functions named `canary_part_…` are only for the others in the same file.

## Functions

Bytes and stack: x86-64 / ARM64. Speed: nanoseconds for one call on x86-64, in brackets the version of 0.1 for x86-64-v3 (compiled C with AVX2). More [below](#speed).

<!-- functions -->
Not filled yet: `judge/table.py` writes this table, and has not been run.
<!-- end -->

## What is different from 0.1

- **Stronger contracts.** `compare` promises −255 to 255. `same`, `hex_read`, `links`, `try_lock`, `ring_put`, `ring_take` promise 0 or 1, `queue_put` and `queue_take` −1 to 1. `count_u8` promises at most n, `base64_read` at least −1. `needs` are the same everywhere.
- **`sum_f64`, `dot_f64`, `dot_f32`** add in eight rows. 0.1 adds in 16 or 32. Fractions are rounded after each step, so the last digits can differ. The versions in `given.txt` have the order and the results of 0.1, bit by bit.
- **`json`** tells the place of a wrong digit behind `\u` also if the text ends right after it. 0.1 gives the end of the text then.
- **`hex_write`, `hex_read`, `base64_*`, `crc32c`** choose places in tables by the bytes they get. Whoever shares the processor's cache can learn something about those bytes. Not for secrets. `same` is for secrets.
- **Shared memory** is used in one order for all threads. 0.1 uses weaker steps where they are enough. On ARM64 the LSE instructions are needed, except for `unlock` and the ring.
- **`crc32c`** needs no special instruction, and is 8 times slower for it. `crc32c_ni` is the fast one.
- `sha256_blocks_ni` exists for ARM64, too.

## Speed

Intel Xeon (family 6, model 207, 2.1 GHz nominal), one core of a machine with other work on it, the best of 40 tries. gcc 13.3.0. "gcc -O2": the C source of 0.1 for every x86-64. Nanoseconds for each call. ARM64 was not measured: there was only qemu.

<!-- speed -->
Not filled yet: `judge/table.py` writes this table, and has not been run. The factors in notes/language.md are from a run of `judge/speed.c` before the last changes to `memory`, `search`, `text`, `tables` and `graph`.
<!-- end -->

## Judges

They are in [`judge`](judge) and not part of the library: C and Python that try whether the functions do what their descriptions say.

## Notes

[What the scout did not see](notes/scout.md). [What the language lacks](notes/language.md).
