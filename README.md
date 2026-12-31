<picture>
  <source media="(prefers-color-scheme: dark)" srcset="design/dark.png">
  <source media="(prefers-color-scheme: light)" srcset="design/light.png">
  <img alt="Canary" src="design/light.png" width="720">
</picture>

# Machine code with a contract, checked before it runs

You say which memory a function gets and what it may do with it. Canary follows every way through the machine code and accepts the function only if it touches nothing but that and its own stack, whatever its input is, as long as its caller keeps the contract. The bytes that were checked are the bytes that run, with only the distances of calls filled in. There is no compiler behind them and no runtime around them, and being checked costs nothing while they run.

## Two versions, both here

| | **0.2.0-alpha, the current one** | 0.1.2 |
|---|---|---|
| What it does | You write functions in [rows](tools/PAGE.md), one text for x86-64 and ARM64, or give them as bytes. It makes machine code and checks it | It checks what gcc, clang or an assembler made (`adopt`) |
| Where it is | [`tools`](tools/README.md), [`rules`](rules/README.md), a [library in rows](library/README.md) | [`src`](src), [`docs`](docs/contracts.md), the [standard library](std/std.json) as machine code |
| Made with | [Humboldt](https://github.com/KirtusJ/Humboldt) 0.6 or later | Rust |
| Its modules | CN02 | CN01, also a [profile of Emperor](https://github.com/KirtusJ/Emperor/tree/main/languages/contracts) |
| Used by | Tailorbird OS, Doom Canary | whoever has compiled code to check |

Take 0.2 for new work. 0.1.2 stays until 0.2 can do everything it does: 0.2 has no `adopt` and no `graph`, and [accepts less of what compilers write](https://github.com/KirtusJ/Canary/issues/16). Both commands are called `canary`, and neither reads the modules of the other. `canary version` tells which one you have.

Version 0.2, from this folder, with Humboldt's repository beside it:

```sh
sh tools/dev/build.sh ../Humboldt/humboldt ../Humboldt canary
./canary page
```

Version 0.1.2, which the rest of this page is about:

```sh
cargo build --release
./target/release/canary call std canary_sum_u32 '[[1,2,3],3]'
```

Canary today is an analyzer for machine code and a language for contracts. A program is machine code with contracts, and has no other source text. The writer can be gcc, clang, an assembler, a language model or you, and none of them has to be trusted.

```c
#include <stddef.h>
void clear(unsigned *a, size_t n) { for (size_t i = 0; i <= n; i++) a[i] = 0; }
```
```json
{"functions":[{"name":"clear","in":[["a","write u32[n]"],["n","size"]]}]}
```
```
$ gcc -O2 -ffreestanding -fcf-protection=none -c clear.c
$ canary adopt clear.o clear.json
clear                    refused at 0x13: nobody could show that n - 1 >= 0
```

The array can be empty, and this function writes to it anyway. With `<` instead of `<=` it is accepted and always ends. `-o clear.canary` then writes a module, and `canary object clear.canary -o clear_checked.o` makes it ready for a linker.

[Write for it](docs/contracts.md) · [What is safe](docs/safety.md) · [The file](docs/format.md) · [The reviews](acr/README.md) · [The proof](proof/Canary.lean) · [Tests](tests/README.md) · [Artwork](design/README.md) · [License](LICENSE)

Both versions are alphas. The [first reviews by others](acr/07_Reviews.md) found serious holes in 0.1, and they are closed. A [second review](acr/second/README.md) looked at ordinary use and at what is said here, and a [third](acr/third/README.md) at the rules of 0.2 before most of it was built. As far as we know, all of these reviews were made by AI models, and no person has examined either checker yet. [What 0.2 still lacks](plan/07_Work.md#where-it-stands-31-december-2026) is in its plan, and its [known limits](tools/README.md#known-limits) beside the tools. Do not rely on either where a mistake would hurt. The current state is on `main`; the other branches are earlier work that it contains.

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

The **scout** searches, and may be wrong. For every access to memory it needs a reason: a few facts that add up to "this is inside". You or a language model can give it **hints**, facts to try. The **checker** only adds. It believes nobody, not the scout, not a model and not a file, and has 2,700 lines without `unsafe` and without a package. A **module** is the file that comes out: machine code, contracts and reasons. Whoever gets it can check it again without the scout. For the whole library that takes 10 to 30 milliseconds.

The main rules are [proven in Lean](proof/Canary.lean) for a small processor: whatever the scout says, accepted code stays inside its memory.

## What is in it

**A standard library** of 54 functions, all of them checked: memory and text, numbers, JSON, Base64, UTF-8, sorting, hashing, CRC-32C, SHA-256, a hash map, joins and sums over tables, graphs, and what threads need to share work. [`std/std.json`](std/std.json) lists them. There is a version for x86-64 with SSE4.2, a faster one for AVX2, with one more function for processors that have instructions for SHA-256, and one for ARM64. A program that uses one function carries that one and no runtime: a whole program that adds four numbers has 201 bytes of code on x86-64.

**Workers.** [`canary_workers.h`](include/canary_workers.h) shares work out to threads. It is C that you compile, so Canary has not checked it. Where a contract shows that parts of an array are enough, `canary header` writes a function for parts, and parts that do not overlap can run at the same time. A lock, a ring from one thread to another and a queue for any number of them are in the library.

**A tool server** for language models, `canary mcp`: list, call, adopt, drop. It speaks the Model Context Protocol of July 2026 and the versions before it. A model that is refused reads what is missing and can try again. To give it to Claude Code: `claude mcp add --transport stdio canary -- /path/to/canary mcp`.

**A graph** of what calls what, `canary graph`. Every function in it has a position in space, a size and a life: from when it was there, and until when. In a module, time is the order of its functions. In the tool server it counts what was adopted and dropped. `--at` shows a moment. The same functions are in the library for your own graphs, which have nothing to do with this one.

**Its relatives.** Canary belongs to [the Emperor family](https://github.com/KirtusJ/Emperor-Family). [Humboldt](https://github.com/KirtusJ/Humboldt) is a small language for programs that machines write. [Emperor](https://github.com/KirtusJ/Emperor) is a protocol that decides from exact bytes whether a function is *right*, for the few shapes it knows. [Splendida](https://github.com/KirtusJ/Splendida) proves such claims, or finds the smallest input that contradicts them. Canary decides whether a function of any shape can do *harm*. In [`examples/family`](examples/family/README.md) all four answer their question about the same eight bytes. Splendida also gave a [second opinion](examples/family/README.md#a-second-opinion-on-canary-itself) on the arithmetic in Canary's library. The five files of Canary's checker are also a [profile of Emperor](https://github.com/KirtusJ/Emperor/tree/main/languages/contracts), a set of rules with a receiver of its own.

## Numbers

Of 44 functions that were written before the checker existed, so many are accepted without a hint, compiled with the flags of [the guide](docs/contracts.md#from-c):

| | gcc 13 | clang 18 |
|---|---:|---:|
| x86-64 | 44 | 42 |
| ARM64 | 44 | 42 |

With nothing but `-O2` it is 43 and 40 on x86-64. There the compilers call `memcpy` and `memset`, which the standard library can stand in for.

37 functions of the library were timed against the same task as a C programmer writes it, a plain loop, `qsort` or `memmove`, compiled with `-O3 -march=x86-64-v3`, on one Intel Xeon. How many times faster than the better of gcc and clang, as the geometric mean over sizes from 16 to 16,384. Bold is slower:

| Task | times | Task | times |
|---|---:|---|---:|
| find a byte | 12 | sort `u32` | 5.0 |
| check UTF-8 | 11 | read hex | 9.5 |
| CRC-32C | 19 | binary search | 5.2 |
| sum of fractions | 4.6 | SHA-256 | 1.03 |
| **move memory** | **0.92** | **take elements by a list of indices** | **0.87** |

24 of the 37 are more than 5 % faster, 7 the same, 6 slower. Most of that is not magic: the library uses vectors and better methods where a plain loop does not, and sums of fractions are added in another order. [All numbers](bench/README.md).

## Limits

It is for functions over arrays: indices, lengths, offsets. Refused are lists with pointers, recursion, system calls, jumps through a table or a register, and an index that is the product of two unknown numbers.

A function that is accepted is safe to call as its contract says, and it can still be wrong. In C nobody checks that a caller keeps a contract: `canary call` and the tool server do. [More about that](docs/safety.md).

## Tests

`tests/run.sh` runs what takes minutes. [`tests/README.md`](tests/README.md) says what each part can find, and what it cannot.

It is named after the canaries of the mines, and its bird, [Fridtjof](design/README.md#fridtjof), after Fridtjof Nansen and Roald Amundsen, who had a canary of that name on board the *Fram*. Kirtus Justus created and named it. [AI acknowledgements](ACKNOWLEDGEMENTS.md)
