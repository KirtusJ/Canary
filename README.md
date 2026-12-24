<img alt="Fridtjof the Canary on skis in the polar night, with a miner's lamp" src="design/fridtjof.svg" width="100%">

# Canary

**Machine code with a contract, checked before it runs.**

Miners took a canary along because it noticed first. This one looks at machine code. You say which memory a function gets and what it may do with it. Canary follows every way through the bytes and accepts the function only if it can never touch anything else. What was checked is what runs: there is no compiler behind it, no runtime, and no cost.

```sh
cargo build --release
./target/release/canary call std canary_sum_u32 '[[1,2,3],3]'
```

There is no source language. The writer can be gcc, clang, an assembler, a language model or you, and none of them has to be trusted.

```c
void clear(unsigned *a, size_t n) { for (size_t i = 0; i <= n; i++) a[i] = 0; }
```
```json
{"functions":[{"name":"clear","in":[["a","write u32[n]"],["n","size"]]}]}
```
```
$ canary adopt clear.o clear.json
clear     refused at 0x13: nobody could show that n - 1 >= 0
```

The array can be empty, and this function writes to it anyway. With `<` instead of `<=` it is accepted, always ends, and is ready for a linker.

[Write for it](docs/contracts.md) · [What is safe](docs/safety.md) · [The file](docs/format.md) · [The review](acr/README.md) · [The proof](proof/Canary.lean) · [Artwork](design/README.md)

> This is a first version, 0.1.1. The [first reviews by others](acr/07_Reviews.md) found serious holes in 0.1, and they are closed. The next version is [being planned](https://github.com/KirtusJ/Canary/tree/foundation/plan). Do not rely on it where a mistake would hurt.

## How it works

```mermaid
flowchart LR
  W["gcc, clang, assembler,<br>language model, person"] -->|machine code| S
  C["contract"] --> S
  S["scout<br>looks for reasons"] -->|"code + reasons"| K{"checker<br>adds them up"}
  H["hints"] -.-> S
  K -->|holds| M["module"]
  K -->|does not| R["place and<br>missing fact"]
  M --> L["linker, C, Rust,<br>tool server"]
```

The **scout** searches, and may be wrong. For every access to memory it needs a reason: a few facts that add up to "this is inside". The **checker** only adds. It believes nobody, not the scout, not a model and not a file, and has 2,700 lines without `unsafe` and without a package. The reasons are stored in the module, so whoever gets it can check it again in milliseconds, without the scout.

The main rules are [proven in Lean](proof/Canary.lean) for a small processor: whatever the helper says, accepted code stays inside its memory.

## What is in it

**A standard library** of 55 functions, all of them checked: memory and text, numbers, JSON, Base64, UTF-8, sorting, hashing, CRC-32C, SHA-256, a hash map, joins and sums over tables, graphs, and what threads need to share work. [`std/std.json`](std/std.json) lists them. For x86-64 (all since about 2009, and a faster version for AVX2) and ARM64. A program that uses one function carries that one: 201 bytes for a sum on x86-64, program and all.

**Workers.** [`canary_workers.h`](include/canary_workers.h) shares work out to threads. Where a contract shows that parts of an array are enough, `canary header` writes a function for parts, and parts that do not overlap can run at the same time. A lock, a ring and a queue for any number of threads are in the library.

**A tool server** for language models, `canary mcp`: list, call, adopt, drop. It speaks the Model Context Protocol of July 2026 and the versions before it. A model that is refused reads what is missing and can try again. To give it to Claude Code: `claude mcp add --transport stdio canary -- /path/to/canary mcp`.

**A graph** of what calls what, `canary graph`. Every function in it has a place, a size and a life: from when it was there, and until when. `--at` shows a moment. The same functions are in the library for your own graphs, which have nothing to do with this one.

**Its relatives.** Machine code of [Emperor](https://github.com/KirtusJ/Emperor) can be adopted directly, and the checker itself is an Emperor profile, byte for byte. Programs of [Humboldt](https://github.com/KirtusJ/Humboldt) can call Canary's functions. [`examples/family`](examples/family) does all three in one program.

## Numbers

Of 44 functions that were written before the checker existed, compiled at `-O2` without hints:

| | gcc 13 | clang 18 |
|---|---:|---:|
| x86-64 | 43 | 40 |
| ARM64 | 44 | 42 |

The library against the same task as a plain loop in C, compiled with `-O3 -march=x86-64-v3`, on one Intel Xeon. How many times faster than the better of gcc and clang, on average over sizes from 16 to 16,384:

| | | | |
|---|---:|---|---:|
| find a byte | 12 | sort numbers | 5.0 |
| check UTF-8 | 11 | read hex | 9.5 |
| CRC-32C | 19 | binary search | 5.2 |
| sum of fractions | 4.6 | SHA-256 | 1.03 |
| **move memory** | **0.92** | **take by index** | **0.87** |

24 of 37 functions are more than 5 % faster, 7 the same, 6 slower. Most of that is not magic: the library uses vectors and better methods where a plain loop does not, and sums of fractions are added in another order. [All numbers](bench/README.md).

## Limits

It is for functions over arrays: indices, lengths, offsets. Refused are lists with pointers, recursion, jumps through a table, and an index that is the product of two unknown numbers. A function that is accepted is safe to call, and can still be wrong. [More about that](docs/safety.md).

## Tests

`tests/run.sh` runs what takes minutes. [`tests/README.md`](tests/README.md) says what each part can find, and what it cannot.

Kirtus Justus had the idea, and named the language and its bird. [Claude](ACKNOWLEDGEMENTS.md), by Anthropic, designed and built it. MIT license.
