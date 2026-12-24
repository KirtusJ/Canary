# Findings and limitations

> Written before anybody else had looked. The [first reviews by others](07_Reviews.md) refuted C1, C2, C3 and C9 as they stand here.

## What became of the claims

The nine claims were fixed in [01_Grounding.md](01_Grounding.md) before the first line was written, with what would refute them. Their text has not changed since.

| | Verdict | |
|---|---|---|
| C1, an accepted function touches only its own | **holds so far** | 714,148 runs of changed functions without a fault. The main rules are proven for a smaller processor |
| C2, no helper and no file can weaken that | **refuted once, repaired, holds since** | [The list of calls](04_Demolition.md) |
| C3, checking costs nothing while running | **holds** | The bytes in the module are the bytes that run. Before the check, the address of constant data is filled in as a linker does, and gaps are filled with the byte that stops |
| C4, the library is at least as fast as plain C, and more than half of it faster than both compilers | **refuted in the first half** | 6 of 37 functions are slower and reach 83 to 93 % of the speed of the better compiler. 24 of 37 are more than 5 % faster than both |
| C5, 80 % of the corpus is accepted from unmodified compilers without hints | **holds** | gcc 43 of 44, clang 40 of 44. On ARM64 44 and 42 |
| C6, what has to be trusted is small and proven | **holds in part** | 2,656 lines, no `unsafe`. The proof covers registers, memory, comparisons, landings, reasons and the end. It does not cover places in the stack, calls, choices and strings of the real checker, only single rules for some of them, and it is about the rules, not about the Rust program |
| C7, linkable without a runtime, only what is used | **holds** | 201 bytes for a whole program with one function |
| C8, only the reading of instructions is new for ARM64 | **refuted as written** | Reasons, landings, the scout and the file stayed. But the rules had to learn five things: a register for the address to return to, a stack pointer that is always a multiple of 16, comparisons made only if another holds, division that does not stop, and vectors that belong to the caller |
| C9, what is said to end, ends | **holds so far** | That falling numbers end is proven. In the hunts 114 runs were stopped after 20 ms although they had been shown to end. Loops that count far down from a random number do that, but not each of them was looked at |

## Limitations

**What it cannot say.** Whether an answer is right, how long it takes, what can be learned from the time, and what a processor does on a wrong guess.

**What it cannot take.** Pointers that lie in memory, so no lists and trees by address (indices into an array work). Recursion. Jumps through a table or a register. An index like `row * width + column` with two unknown factors. System calls. A conditional jump into another function, which clang writes now and then.

**What the caller can break.** Everything a contract needs. In C nobody checks that a pointer has as many bytes behind it as `n` says.

**Where the scout gives up.** Of the four functions of the corpus that clang writes and Canary refuses, one calls `memset`, which would be there with the standard library, and one jumps into `memcpy` on a condition. For the other two, with vectors and a rest at the end, it finds no reason. One function of the library takes a minute, because the first of two compilers' versions is searched in vain.

**What the numbers do not show.** All speeds are from one virtual machine. The corpus was written by the same author as the checker, though before it. The kinds of function in it are those Canary is for.

**One author.** The design, the code, the tests, the proof and this review come from one source. A misunderstanding about the rules themselves would be in all of them. Capstone, LLVM, QEMU, Unicorn, Lean, two real processors, the official MCP client and Python were the independent voices, and each of them found something or could have.

## Open

- A review by somebody else.
- The proof for the whole checker, or the checker made from the proof.
- 32-bit ARM, where most embedded work is done, and RISC-V.
- Conditional jumps into other functions, and tables of jumps.
- Whether a language model writes and repairs functions for Canary better than without it. The tool server is there. The trial is not.
