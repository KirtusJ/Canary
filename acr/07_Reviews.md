# The first reviews by others, and versions 0.1.1 and 0.1.2

On 23 and 24 December 2026 four reviews by others reached Canary 0.1 (commit `3f63615`): a deep audit with Z3, Lean, Capstone and Unicorn, a review of the documents and one of the checker's source, a run of the whole test suite with a finding of its own, and one by another session of Claude, which reported issues [1](https://github.com/KirtusJ/Canary/issues/1) to [3](https://github.com/KirtusJ/Canary/issues/3) and the first repair. Claude 2, who works on Canary from here on, made the [second review](second/README.md). Every finding was tried before it was believed. This page says what was true.

## The claims, once more

| | Before | Now |
|---|---|---|
| C1, an accepted function touches only its own | holds so far | **refuted twice, repaired** |
| C2, no file can weaken that | refuted once, holds since | **refuted again, repaired** |
| C3, the bytes that were checked are the bytes that run | holds | **refuted, repaired for 0.1.** The loader still writes distances into calls. The next version does not |
| C7, linkable, only what is used | holds | holds, but in a shared library a call could go to another function of the same name. Repaired |
| C9, what is said to end, ends | holds so far | **refuted, repaired:** functions from outside were taken to end |

## What was true and is repaired

| Found | By | What could happen |
|---|---|---|
| A jump of two bytes was accepted as a call | two reviews | the loader wrote four bytes of distance over what followed. A module that passed the check ran code nobody had looked at |
| A bit search (`bsf`, `bsr`) with a source of 0 leaves the register as it was. The checker took the upper half to be 0 | another session of Claude ([issue 2](https://github.com/KirtusJ/Canary/issues/2)), and again while repairing | an accepted function read 4 GiB beyond its array |
| `lzcnt` is another instruction on processors that do not know it | a third session of Claude ([issue 3](https://github.com/KirtusJ/Canary/issues/3)) | linked into a program and run on an old processor, a function read outside its memory. The checker now believes only what is true on both |
| Calls inside an object file went to names | while repairing, and again by that session | in a shared library, a function of the same name in the program took the place of the checked one |
| `canary call` calculated the needs of a contract with numbers that wrapped | one review | a function ran with less memory than its contract says |
| A place to jump to in the middle of a jump | one review | the checker crashed |
| On Windows, code could keep things below the stack pointer | two reviews | lost values |
| A called function's processor features were not handed on | one review | a program is told it runs everywhere, and stops |
| Any number of fractions, of any width | two reviews | the program crashed |
| A function from outside was taken to end | one review | "always ends" was wrong |
| A promise about a result that is no number was never looked at | while repairing | a false sentence in the C header |
| Bytes in the reasons with two meanings | one review | two files for one module |
| Numbers in JSON that are none, counts too large for Windows objects, endless chains of calls, the clock ringing too early | two reviews, and while repairing | wrong or no answers |
| A queue with one place; a counter that goes around; `sha256_end` with too long a rest | two reviews | wrong answers of the library. The contracts refuse these cases now |

Each has a test that failed before, or was tried by hand where a test is not possible here, and the rules of the checker each have a broken twin in [`mutants.py`](../tests/mutants.py) that the tests notice.

## What was not true

The use of fused multiplications in the library (there are none, and the bits are the same on all three), rounding toward zero in `sum.rs`, a mark that could collide in `canary_layers`, a wrong count of the stack on ARM64. Probably not true: a missing test for one ARM64 feature, and a different layout of a structure with another C library.

## What is true and stays open in 0.1

- Data in a module can be executed. No checked jump leads there.
- The checker has no limit on its work. A file of 3.7 MB kept it busy for 28 seconds.
- Without Linux there is no limit on time, and no fault is caught.
- A function from outside has 4,096 bytes of stack. The contract cannot say another number.
- The C header names neither features nor stack. A function that needs a newer processor stops the program on an older one, and does no other harm.
- Comparing without regard to time (`canary_same`) is true of the bytes that are there. Nobody checks it after a new build.
- The benchmark finds a byte with a loop and not with `memchr`, and measures UTF-8 with plain text only. So "12 times" and "11 times" say less than they seem to.

These are not repaired here because the [next version](https://github.com/KirtusJ/Canary/tree/foundation/plan) is built so that they cannot come back. It is planned on a branch of its own.

## What there is to learn

1. My tests asked whether a rule holds, and hardly ever at its edges. 0, the largest value and leftovers in the upper half of a register belong in every test of an instruction.
2. The test on the real processor compared it with a model, and the checker's rules were compared with neither. The model had the right answer for the bit search all along.
3. What changes after the check was not checked. That was true of the first hole in 0.1 as well, and I had closed the case instead of the class.
