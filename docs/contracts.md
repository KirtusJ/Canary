# Writing for Canary

Canary has no source language. What goes in is machine code and a contract. The machine code can come from a compiler, an assembler, a language model or a person. Nobody has to be trusted for that: Canary looks at the bytes.

## A contract

```json
{"functions":[
{"name":"scale","about":"a := a * k","in":[["a","write u32[n]"],["n","size"],["k","u32"]],"needs":["n <= 1000000"]}
]}
```

| | |
|---|---|
| `name` | as in the object file |
| `in` | names and types, in the order of the C function |
| `out` | the type of the result, or the name of an input: then the same address comes back |
| `needs` | what the caller promises, as comparisons of sums: `2*n + 1 <= m` |
| `gives` | what the function promises about its `result` |
| `free` | names that are not inputs but occur in sums: `["n"]` for text whose length is known in another way |
| `ends` | `true`: refuse the function if nobody can show that it always ends |
| `pieces` | the length by which work can be shared out to several workers |
| `given` | `true`: not in the object file, but provided by whoever runs the module. It has to do with 4,096 bytes of stack |
| `optional` | `true`: not an error if no object file has it |
| `facts` | hints for a hard case, see below |
| `about` | one line for readers |

A word that is not in this table is a mistake, and Canary says which one was probably meant. If `"end": true` were passed over in silence, somebody would rely on a promise that nobody checks. Names of inputs are letters, digits and `_`, and do not begin with a digit.

**Types.** `u8` to `u64`, `i8` to `i64`, `size`, `f32`, `f64`. Memory is `read T[count]`, `write T[count]` or `shared T[count]`, and the count is a sum of inputs times numbers: `read f32[4*n + 16]`. `write` includes reading. `shared` is memory other threads use at the same time: it can only be touched by aligned pieces of up to 8 bytes and by indivisible instructions. `v128` and `v256` stand for blocks that are aligned to 16 and 32 bytes.

What a contract says is what C sees: the calling convention is that of the system, System V on x86-64 and AAPCS64 on ARM64. `canary header` writes the declarations. On Windows they carry `sysv_abi`, so the same machine code works there.

## From C

This is `scale.c`:

```c
#include <stddef.h>
#include <stdint.h>
void scale(uint32_t *a, size_t n, uint32_t k) { for (size_t i = 0; i < n; i++) a[i] *= k; }
```

With the contract from above in `scale.json`:

```sh
gcc -O2 -ffreestanding -ffunction-sections -fno-stack-protector -fno-jump-tables -fcf-protection=none -mno-red-zone \
    -fno-ipa-ra -fno-tree-loop-distribute-patterns -c scale.c
canary adopt scale.o scale.json -o scale.canary
canary call scale.canary scale '[[1,2,3],3,7]' --contracts scale.json
canary object scale.canary -o scale_checked.o
canary header scale.json -o scale.h
```

The object file and the header go into a program in C or C++ like any others.

This is for gcc. clang does not know the two flags marked with gcc below, and does without them. Each flag takes away something that a function should not have when it stands alone.

| | |
|---|---|
| `-ffunction-sections` | each function by itself, so a linker keeps only what is used |
| `-ffreestanding`, gcc: `-fno-tree-loop-distribute-patterns` | loops do not turn into calls of `memset` and `memcpy`. With the standard library (`--with std`) such calls are allowed: Canary connects them to its own |
| `-fno-stack-protector` | no calls of the C library |
| `-fno-jump-tables` | no jumps through a table of addresses |
| `-fcf-protection=none`, on ARM64 `-ffixed-x18` | nothing that belongs to the system |
| `-mno-red-zone` | nothing below the stack pointer. Needed for Windows and for kernels |
| `-fno-ipa-ra` | gcc: no secret agreements between functions of one file. Mark functions that call each other `noipa`, with clang `noinline` |

Object files are ELF for x86-64 or ARM64, as compilers make them on Linux. Elsewhere clang makes them with `--target=x86_64-linux-gnu` or `--target=aarch64-linux-gnu`. Several can be given, for example from gcc and clang: for each function the first one counts that is accepted. Raw machine code of one function goes in as `NAME.bin`, where `NAME` is the name in the contract.

If nothing is accepted, `-o` leaves the file that was there as it is.

## Calling

`canary call MODULE NAME ARGUMENTS` runs a function. The arguments are a JSON list in the order of the contract. The answer is JSON too: `result`, and as `a0`, `a1` and so on the memory that was written.

| | |
|---|---|
| whole numbers | as they are. From 2^53 on as texts, `"9007199254740993"`, in both directions, because many programs round such numbers in JSON |
| fractions | as they are, and `"NaN"`, `"Infinity"` and `"-Infinity"`, for which JSON has no numbers |
| memory | a list of numbers, a text (its bytes in UTF-8), or `{"zero": 40}` for 40 elements that are 0. Blocks of 16 or 32 bytes are given and shown as bytes |

A whole number that does not fit its type is refused. It is never cut. A fraction is rounded to the nearest one its type has, and refused if it is too large.

A module knows how *large* the elements of its memory are, but not whether they are fractions or have a sign: for the question whether a function stays inside, that makes no difference. The contract knows it, so give it along with `--contracts`. Without it Canary goes by what it is given: a list with one fraction in it is a list of fractions, and one with a negative number has signs. Everything else is taken as whole numbers without a sign, and for elements of 4 and 8 bytes Canary says so. The functions of the standard library, in whatever file they are, and what a language model adopts in the tool server bring their contracts with them.

The exit status is 0 if all is well, 1 if something was refused, 2 if the question could not be answered, such as a missing file or a mistake in a contract, and 3 if something happened that the checker had excluded.

## If it is refused

Canary says where, and what could not be shown:

```
largest    refused at 0x0: nobody could show that n - 1 >= 0
```

There are three possibilities, and all have happened while this was written.

1. **The function is wrong.** An index goes one too far, or a copy of 129 to 159 bytes writes behind the end. Repair it.
2. **The contract is incomplete.** Here the array may be empty. Add `"needs":["n >= 1"]`, or handle the case.
3. **The scout did not find the reason.** Say what you know about the place: `"facts":[{"at":"0x1c","fact":"r1 + 4 <= 4*n"}]`. The place has to be one where a jump arrives, in hexadecimal as a text or as a number. For any other, the refusal says that the fact was not used, and where jumps do arrive. `r0` to `r31` are the registers of the processor in its own numbering (rax is 0, rcx 1, rdx 2, rbx 3, rsp 4, rbp 5, rsi 6, rdi 7). A fact is tried like everything else and never believed, so a wrong one does no harm. Often it is easier to write the C code in another way: count with the index and not with a pointer, compare with `<` and not with `!=`.

A limit can help as well: `--limit 10000000` lets it search five times as long. With `NOTES=1` before the command the scout says what it tries, at length.

A language model can go this way alone: `canary mcp` offers the same through a tool server.

## In pieces

`"pieces":"n"` says that the work makes sense in parts of `n`. Whether it is safe Canary finds out: everything the function writes has to grow with `n` and only with `n`, and what it needs has to hold for every shorter length too. Then `canary header` writes a second function `NAME_part(…, from, to)`. Parts that do not overlap write nothing another one touches, so they can run at the same time. [`canary_workers.h`](../include/canary_workers.h) shares them out to threads. It needs one function of the library: `canary object std canary_next -o next.o`.

What it cannot find out is whether the results of the parts together are the result of the whole. A sum of sums is a sum, but sorted parts are not a sorted array.
