# Initial external grounding

Written before any code of Canary existed (23 December 2026). The claims at the end are frozen. Later documents say what became of them and do not change them here.

## The question

Can a language consist of machine code and facts about it, with an analyzer instead of a compiler, so that what is accepted is as safe as its contract and as fast as the best machine code anyone can write?

## What exists already

The idea is not new, and Canary should not pretend otherwise.

| Work | What it shows | What it means here |
|---|---|---|
| [Proof-carrying code](https://www.csd.cmu.edu/sites/default/files/phd-thesis/CMU-CS-98-154.pdf), [Touchstone](https://www.cse.iitd.ac.in/~sbansal/csl862-soft/readings/necula_certifying_compiler_full.pdf), [Typed assembly language](https://www.cs.cornell.edu/talc/papers/tal_scale-tr.pdf), 1996 to 2002 | The producer sends machine code with a proof, the receiver checks it. No cost while running | The foundation. In their [retrospective](https://people.eecs.berkeley.edu/%7Enecula/Papers/certcomp_retrospective.pdf) the authors advise invariants at every join of the control flow, not only at loops. Canary does that |
| [Safety checking of machine code](https://research.cs.wisc.edu/wpis/abstracts/pldi00.abs.html), Xu, Miller and Reps, 2000 | Code of an unmodified compiler can be checked against linear constraints on its inputs | The writer can be any compiler, any assembler or an AI model |
| eBPF in Linux | The most used analyzer of this kind. A [2026 study](https://people.rennes.inria.fr/Jean-Pierre.Talpin/papers/oopsla26.pdf) cites that about 44 % of its reported vulnerabilities from 2021 to 2023 involved the analyzer | An analyzer that has to know everything grows until it is wrong itself |
| [BCF](https://dl.acm.org/doi/pdf/10.1145/3731569.3764796), 2025 | A small checker in the kernel, the search for proofs outside | The right division of work |
| [Keel](https://arxiv.org/pdf/2611.11117), November 2026 | The checker of BCF, about 5,000 lines of C, had 13 mistakes: unsound rules, steps nobody checked, memory errors | A checker must be much smaller, and its core proven. Theirs took about 65,000 lines of proof, so the rules must be few |
| [VeriWasm](https://par.nsf.gov/servlets/purl/10228509), 2021 | Machine code from WebAssembly compilers checked afterwards, because such compilers had let programs out of their box | Check the last product, not the source |
| [s2n-bignum](https://github.com/jargh/s2n-bignum) | Machine code for x86-64 and ARM with proofs that the *result* is right, used in production | The upper end. Canary proves less about each program, and asks much less of its writer |
| WebAssembly | [20 to 55 %](https://arxiv.org/abs/1901.09056v3) slower than native in older measurements, [about 1.6 to 2.4 times](https://00f.net/2026/06/23/webassembly-runtimes-2026/) native time for one cryptographic library in 2026 | The price of portability and of a box around everything. Canary gives up the first: code belongs to one kind of processor, only the contract is portable |
| [SuperCoder](https://arxiv.org/pdf/2505.11480v3), 2025 and 2026 | AI models rewrite the output of `gcc -O3`. The best general model was 1.43 times as fast, with 51.5 % of its programs passing their tests. A model trained for it: 1.46 times and 95 % | **The gap.** Machines can write faster code than compilers, and it is wrong too often to be run unprotected |

## What follows for the design

1. **The program is machine code.** What was accepted is what runs. Nothing is translated, inserted or moved afterwards.
2. **The contract comes first**: which memory a function gets, how long it is, whether it may write there, what it returns. It is the C interface of the function at the same time.
3. **The checker does not search.** It follows the code once and asks for a reason wherever something has to hold. A reason is a sum of facts already known. Checking it is addition and multiplication.
4. **The helper searches.** It can be the built-in scout, an AI model or a person. A wrong reason is refused. So the analyzer can learn anything new without its trusted part changing.
5. **Three answers, never two**: proven, refused with the fact that is missing, or not promised. If a fact cannot be proven the writer adds one comparison, and then it can.

## Where this can fail

- The rules for x86-64 are large. A mistake in reading an instruction makes everything after it worthless.
- The facts are linear. `row * width + column` is not.
- A contract is a promise of the caller. C cannot keep a caller from lying.
- Finding the facts can fail on code that is fine. Then the language is safe and useless.
- "Safe" is not "right". A program can stay inside its contract and compute nonsense.

## Frozen claims

| | Claim | What refutes it |
|---|---|---|
| C1 | An accepted function that is called as its contract says touches only the memory it was given, runs only its own code and the functions it names, and returns with stack and saved registers as they were | One accepted function that does otherwise |
| C2 | A helper can not weaken C1: false facts, false reasons and damaged files are refused or harmless | One accepted file, however made, that breaks C1 |
| C3 | Checking costs nothing while running: the bytes that run are the bytes that were written | Any byte that differs, or a slowdown against the same bytes outside Canary |
| C4 | The functions of the standard library are at least as fast as plain C for the same task, compiled by gcc and by clang with `-O3 -march=x86-64-v3`, and more than half of them are faster than both | The measurement |
| C5 | Unmodified gcc and clang are good enough as writers: of the correct functions in [the corpus](../tests/corpus/corpus.c), fixed before the analyzer existed, at least 80 % are accepted at `-O2` without any hint | The count |
| C6 | What has to be trusted is small: checker and decoder together stay below 3,000 lines without `unsafe`, and the rules of the checker are proven in Lean | The count, a missing proof |
| C7 | An accepted function can be linked into a C program without any runtime, and a program that uses one function carries only that function | A dependency, or a byte of another function |
| C8 | The same contract and the same checker serve a second kind of processor. Only the reading of instructions is new | A change of the rules for ARM64 |
| C9 | A function that is said to end always ends | One that does not |
