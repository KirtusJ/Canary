# What is safe, and against what

## The promise

If `canary check` accepts a module, then every function in it, called as its contract says,

1. reads and writes only the memory its contract names, and its own part of the stack, no deeper than it says,
2. writes nothing it was given for reading only,
3. touches memory shared with other threads only by aligned pieces of up to 8 bytes or by indivisible instructions,
4. runs only the instructions that were looked at, and no function but those in the module or named as given,
5. gives back the stack pointer and the registers that belong to its caller,
6. keeps what it promises about its result,
7. ends, if the module says so.

This holds for every input the contract allows, whatever stands in memory, and whoever wrote the code, the facts or the reasons. A module is the machine code, so nothing comes between what is checked and what runs. Only the distances of calls are filled in when functions get their places.

It costs nothing while the function runs.

## What it does not promise

- **That the answer is right.** While this was written, the fast version of a comparison forgot some bytes for lengths from 17 to 31. It was perfectly safe and wrong. Tests found it.
- **How long it takes.** "It ends" can mean after a century. And it is said only where it could be shown: on ARM64 five functions of the library for threads go without it, because they try again whenever another thread came in between.
- **Secrets.** What can be learned from the time something takes, from caches, or from what a processor does on a guess, is not looked at. A wrong guess can read outside on the way to nowhere.
- **Races about meaning.** Threads cannot tear a value or write outside. Whether the order of what they do makes sense is up to you.

## What it rests on

| | |
|---|---|
| The caller | keeps the contract: the pointers are right and aligned to the size of an element, the memory is as long as it says, `write` memory is used by nobody else meanwhile, and there is as much stack as the module says. In C nobody checks this. `canary call` and the tool server do |
| A given function | keeps its contract, and uses no more than 4,096 bytes of stack. Nobody looks at it, so a function that calls one is never said to end |
| The checker | 2,700 lines of Rust without `unsafe` and without other packages: `check.rs`, `sum.rs`, `x86.rs`, `arm.rs` and `module.rs` in [`src`](../src). Everything else, the search for reasons above all, can be wrong without harm |
| Its rules | the main ones are [proven in Lean](../proof/Canary.lean) for a smaller processor, for any helper. That the Rust program follows them is seen by reading and by tests |
| The meaning of instructions | taken from the manuals of Intel, AMD and ARM, and compared with real processors, Capstone and LLVM |
| The processor and the system | do what their manuals say. ARM64: unaligned access to normal memory is allowed |
| The loader | brings the bytes to the processor unchanged. `canary call` compares the code in memory with what was checked after every call, by SHA-256 |

## What comes first

Where two things cannot both be had, this is the order: people, data that cannot be replaced, the hardware, permissions, what the user wants, software, and last the language itself.

- **No way out.** There is no `unsafe`, no option and no comment that lets a function pass. What cannot be shown is refused. Where that hurts, the way is to write it differently, to add the missing rule to the checker, with a proof and tests, or to leave the function in C and to call it a *given* one, by name.
- **A helper never decides.** The scout, a language model or a person may say why something holds. The answer goes through the same door as everything else. If they fall silent or lie, a function is refused at worst.
- **The tripwire.** A module carries a fingerprint over every byte, and is refused if one is different. When something happens in a checked function that the checker had excluded, `canary call` stops at once, says so and ends with status 3: then something the promise rests on is broken, such as the memory of the machine, or Canary itself. The same happens if the code in memory is no longer what was checked. This tripwire is in `canary call`, `canary filter` and the tool server. Faults of the processor are caught on Linux; on other systems they end the program without a word. A function that was linked into your own program has no tripwire around it.

## Reporting

A module that is accepted and does one of the things above is a mistake in Canary, whoever wrote the module. Please open an issue with the module.
