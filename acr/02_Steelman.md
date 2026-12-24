# Steelman

The strongest case for Canary that its evidence carries.

## The claim

> A small checker can decide from the bytes of a function whether the function stays inside the memory its contract names. It does not matter who wrote the function or who explained it. The check happens once, and costs nothing afterwards.

## Why this is a good shape

**The hard part does not have to be right.** Finding out why a loop is safe takes a search with several thousand lines, linear programming, guesses and limits. Checking a reason takes multiplication and addition. So the search can grow, use a language model, or be wrong, and the checker stays 2,700 lines. The idea is Necula's and Lee's from 1996. What is new is how cheap the other half has become: today a scout of 1,300 lines explains machine code of ordinary compilers without their help.

This was not only planned. The scout did give a wrong bound once, when a number overflowed. The checker refused it, and nothing else happened.

**There is no gap between what is checked and what runs.** A checker for a source language has to trust the compiler. One for bytecode has to trust the translator. Here both are pens. They may have bugs, and they may be hostile.

**The contract is what C already has.** An address, a length, and the word for reading or writing. A checked function can replace one in an existing program without anything around it changing, and without a runtime. A program that uses one function carries 201 bytes, all included.

**Refusals teach.** The checker says at which place which sum could not be shown. While the library was written this found a real mistake: a faster copy wrote behind the end for lengths of 129 to 159 bytes. The refusal named the very number, `n - 160`.

## What supports it

| | |
|---|---|
| The rules | For a small processor with 64-bit registers, accepted code never leaves its memory, *for any helper*. [Proven in Lean](../proof/Canary.lean), with nothing but its standard axioms |
| The one way to show something | 20,000 random reasons that the checker takes, each compared with counting out all small numbers: no difference |
| The instructions | Two million random instructions on an x86-64 processor and two million on an ARM64 processor, compared in registers, flags and memory. Two million for each against Capstone and LLVM. No difference that is not explained |
| Everything together | 43,800 changed versions of real functions, on x86-64 and on a real ARM64 processor. The scout explained 6,692 of them anew and the checker accepted them. Those shown to end ran with fenced memory and a stack of exactly the promised size, 714,148 runs in all. No fault |
| The tests themselves | 55 rules were broken on purpose, one at a time. Some test notices each of them |
| Hostile modules | 24,137 functions of the library, each with one thing twisted and with reasons for everything else, are refused. So are 31 modules written to break one rule each, and 30 bad functions with helpers that lie |
| Usefulness | Of 44 functions fixed beforehand, 43 are accepted as gcc writes them and 40 as clang does. For ARM64 it is 44 and 42 |
| Speed | 24 of 37 functions of the library are more than 5 % faster than plain C from the better compiler, 6 are slower |
| Reach | The same modules run on Linux and Windows. Linked with gcc, clang and rustc, on x86-64 and ARM64, with real threads |

## Where it fits

- **Small hot functions** in a program written in something else, where a mistake would otherwise be a hole: parsers, codecs, hashes, kernels of arithmetic.
- **Code that a model wrote.** Nobody has to read it to know that it does no harm. Somebody still has to find out whether it is right.
- **Code that comes from outside**, for example a plug-in: the module is checked where it arrives, in milliseconds.
- **Bare metal.** The checker needs no operating system, and checked functions need nothing at all.

## Compared with what exists

| | |
|---|---|
| WebAssembly and other sandboxes | take any program, and pay for it with checks while running and with a border around it. Canary takes only functions it can explain, and they run at full speed inside the program |
| eBPF | also follows machine-like code, inside the kernel, and searches there itself. Its verifier is much larger, and mistakes in it have been holes in the kernel. Canary keeps the search outside |
| Safe Rust | covers whole programs, and is the better choice for them. Its lowest layer is `unsafe` code that people have read. Canary could be under it: that is the layer where a contract of address and length is all there is |
| A verified compiler or a full proof | says that the answer is right. That is more, and costs weeks for a function. Canary takes seconds |
