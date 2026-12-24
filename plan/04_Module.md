# The module, CN02 (draft)

A module is what gets checked, stored and run. This draft says what must be in it and what the checker has to do with it. It is written so that two people can build a checker from it without talking to each other. Where that is not possible yet, the text says *open*.

## Eight rules for the format

Each of them closes a class of mistakes that 0.1 really had. The [gaps](01_Gaps.md) say which.

1. **No checked byte is ever changed.** Not by the loader, not by a linker, not by a tool. The code in the file is the code in memory, distances of calls included.
2. **What the checker can work out is not in the file.** Stack depth, processor features, whether a function ends, what it rests on: the checker says so, the file does not.
3. **Every byte is read, and every byte matters.** There is one way to write each thing. A section nobody knows is refused.
4. **Code and data are never on the same page.** Data cannot run.
5. **The checker counts its own work** and stops at a limit that grows in a straight line with the length of the file.
6. **Whoever loads a module uses the numbers the checker gives,** and calculates with the same exact arithmetic.
7. **Every contract carries one example** of inputs that fulfil it. A contract nothing can fulfil would prove anything.
8. **Everything outside is named,** with what is believed about it.

## The file

All of it is little-endian. Whole numbers have seven bits in each byte, the lowest first, in the shortest form.

| Part | Holds |
|---|---|
| `CN02` | |
| machine | 1 for x86-64, 2 for ARM64 |
| page | 2 to this power is the distance at which data and doors begin: 12 to 16, or 6 where there is no page protection |
| outside | functions somebody else provides: name, contract, how deep a stack they use, whether they end |
| functions | name, where it starts in the code, contract. In the order of the code |
| tables | constant arrays in the data: place, size of an element, how many |
| code | the bytes, once, for all functions |
| data | the bytes |
| claims | for each function: landings and reasons |
| SHA-256 | of everything before |

In memory the code comes first, then on a page of its own the data, then on a page of its own the **doors**: one address of 8 bytes for each outside function. The loader fills in the doors. That is the only thing it writes, and a door is data, not code.

**Calls.** A call names a place. If a function starts there, and it stands before this one, it is a call of that function. So nothing calls itself, and no list of calls is needed. A call through a door is a call of that outside function. A jump to the start of an earlier function, with the stack as it was found, is a last call. Every other jump has to go to a landing of its own function.

**Taking part of a module.** A tool that needs three functions of fifty makes a new module of them, with new distances, and has it checked. The linker of a C program gets that module as one block with names in it. So a program still carries only what it uses, and nobody patches anything.

## A contract

| | |
|---|---|
| input | a number of 8, 16, 32 or 64 bits, with or without a sign; a fraction of 4 or 8 bytes, at most 8 of them; memory |
| memory | to read, to write, or shared; size of an element; length as a sum; and if wanted **the largest number an element may be**, as a sum |
| result | a number, a fraction, the address of an input, or nothing |
| needs, gives | sums that are not negative |
| example | a number for each input and free name that fulfils all of it |
| secret | *open:* marks inputs that must not decide a jump, an address or how long an instruction takes |

**Largest element** is new and does the most. An array of `u32` whose elements are all below `n` can be used as a list of places in an array of `n`: what is read from it needs no comparison. In exchange every write has to show that the new element is below `n`. That makes lists, trees, graphs and tables that refer to each other possible, and the checker keeps the references true. A trial version of the rule walked a linked list without one comparison of a bound, on both processors, and refused the function that stored a wrong link.

## What the checker keeps

Fixed sizes, all of them. In the 163 functions of the library of 0.1 the largest values were:

| | Largest seen | Room |
|---|---:|---:|
| names in one sum | 5 | 6 |
| facts in one reason | 8 | 8 |
| facts known at a place | 191 | 256 |
| names at a place | 84 | 256 |
| values known on the stack | 17 | 32 |
| bits of a number | 97 | 127, or refused |

So the checker needs one block of memory, about 100 KB, that the caller hands over. It never asks for more, and works in a kernel, in firmware, or before there is an operating system.

## What the checker does

As in 0.1: it follows the code once from the start and once from each landing, keeps for registers and stack what they hold as sums, and wherever something must hold it reads a reason and adds it up. The rules are those of `check.rs` in 0.1, without these, which only gcc's code needed:

- the rounded stack pointer (used by 3 of 163 functions),
- a comparison that depends on another one (`ccmp` on ARM64, 12 of 54),
- the lower halves of `v8` to `v15`, which belong to the caller: they are simply not used,
- strings of bytes moved by one instruction (`rep movs`, 2 of 163),
- the red zone.

Each could come back later, one at a time, with a proof, an attack and a reason why it is worth it.

**A reason** is one byte in the usual case. 86 % of the reasons in the library say "this follows from adding up facts, each once", and most name a single recent fact. Written that way the reasons shrink from 57 KB to 19 KB for 13.7 KB of code.

**The answer** is 0 and a record for each function: depth of the stack, features, whether it ends, whether it uses shared memory, which outside functions it rests on, also through others. Or it is a place, a rule and the sum that could not be shown.

## The core, tried

The heart of the checker (does this goal follow from these facts?) was written in 64 rows of Canary: 419 bytes on x86-64, 380 on ARM64. The checker of 0.1 accepted both. On 183,329 cases, real reasons of the library and spoiled ones, it gave the same answers as the Rust version, in 0.2 microseconds each. See [experiments](experiments/README.md).

## Open

- Whether contracts should be able to say "c is a power of two". A queue of one place showed that a sentence in a comment is not enough. Where sizes are fixed in the manifest, the size itself answers it.
- Whether two memories of one call may be the same. 0.1 leaves that to the caller, in words.
- Whether a promised cost can stand in the contract from the start. The rule would be small: at each landing a sum says how many landings can still follow, it has to fall by one on every way, and at the start it must not be above what the contract says, such as `within 3*n + 20`. That is the rule for ending with one number instead of several. Humboldt needs it to charge honestly for a call, and firmware needs it anyway.
