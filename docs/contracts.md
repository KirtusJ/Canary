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

**Types.** `u8` to `u64`, `i8` to `i64`, `size`, `f32`, `f64`. Memory is `read T[count]`, `write T[count]` or `shared T[count]`, and the count is a sum of inputs times numbers: `read f32[4*n + 16]`. `write` includes reading. `shared` is memory other threads use at the same time: it can only be touched by aligned pieces of up to 8 bytes and by indivisible instructions. `v128` and `v256` stand for blocks that are aligned to 16 and 32 bytes.

What a contract says is what C sees: the calling convention is that of the system, System V on x86-64 and AAPCS64 on ARM64. `canary header` writes the declarations. On Windows they carry `sysv_abi`, so the same machine code works there.

## From C

```sh
gcc -O2 -ffreestanding -ffunction-sections -fno-stack-protector -fno-jump-tables -fcf-protection=none -mno-red-zone \
    -fno-ipa-ra -fno-tree-loop-distribute-patterns -c scale.c
canary adopt scale.o scale.json -o scale.canary
canary call scale.canary scale '[[1,2,3],3,7]'
canary object scale.canary -o scale_checked.o
```

Each flag takes away something that a function should not have when it stands alone.

| | |
|---|---|
| `-ffunction-sections` | each function by itself, so a linker keeps only what is used |
| `-ffreestanding -fno-tree-loop-distribute-patterns` | loops do not turn into calls of `memset` and `memcpy`. With the standard library (`--with std`) such calls are allowed: Canary connects them to its own |
| `-fno-stack-protector` | no calls of the C library |
| `-fno-jump-tables` | no jumps through a table of addresses |
| `-fcf-protection=none`, on ARM64 `-ffixed-x18` | nothing that belongs to the system |
| `-mno-red-zone` | nothing below the stack pointer. Needed for Windows and for kernels |
| `-fno-ipa-ra` | gcc: no secret agreements between functions of one file. Mark functions that call each other `noipa`, with clang `noinline` |

Several object files can be given, for example from gcc and clang: for each function the first one counts that is accepted. Raw machine code of one function goes in as `NAME.bin`.

## If it is refused

Canary says where, and what could not be shown:

```
largest    refused at 0x0: nobody could show that n - 1 >= 0
```

There are three possibilities, and all have happened while this was written.

1. **The function is wrong.** An index goes one too far, or a copy of 129 to 159 bytes writes behind the end. Repair it.
2. **The contract is incomplete.** Here the array may be empty. Add `"needs":["n >= 1"]`, or handle the case.
3. **The scout did not find the reason.** Say what you know about the place: `"facts":[{"at":28,"fact":"r1 + 4 <= 4*n"}]`. `r0` to `r31` are the registers of the processor in its own numbering (rax is 0, rcx 1, rdx 2, rbx 3, rsp 4, rbp 5, rsi 6, rdi 7). A fact is tried like everything else and never believed, so a wrong one does no harm. Often it is easier to write the C code in another way: count with the index and not with a pointer, compare with `<` and not with `!=`.

A limit can help as well: `--limit 10000000` lets it search five times as long. With `NOTES=1` before the command the scout says what it tries, at length.

A language model can go this way alone: `canary mcp` offers the same through a tool server.

## In pieces

`"pieces":"n"` says that the work makes sense in parts of `n`. Whether it is safe Canary finds out: everything the function writes has to grow with `n` and only with `n`, and what it needs has to hold for every shorter length too. Then `canary header` writes a second function `NAME_part(…, from, to)`. Parts that do not overlap write nothing another one touches, so they can run at the same time. [`canary_workers.h`](../include/canary_workers.h) shares them out to threads.

What it cannot find out is whether the results of the parts together are the result of the whole. A sum of sums is a sum, but sorted parts are not a sorted array.
