# The plan for Canary 0.2

*Kirtus Justus agreed to it on 24 December 2026. What was built stood on branches of its own until 31 December 2026. Since then it is on `main`, as 0.2.0-alpha beside 0.1.2, so that there is one place to look. The plan is not finished: [where it stands](07_Work.md#where-it-stands-31-december-2026).*

Canary 0.1 showed that machine code can be checked before it runs, at no cost while it runs, whoever wrote it. It was built with Rust, C, Python and shell, its library came from gcc and clang, and its contracts were JSON. Kirtus Justus set the course for the next version: the whole language stands on **Emperor**, scripts are **Humboldt**, and the three need nobody else.

This is the result of looking before building. The reviews of 0.1 were tested finding by finding, four questions were investigated separately, the riskiest ideas were tried, and critics attacked the plan itself. [What they found](08_Critics.md) changed it.

## The course in ten sentences

1. Emperor knows processors and systems, Canary decides what is allowed, Humboldt does the work around it. [Layers](02_Layers.md)
2. What bytes mean stands in one table in Emperor, and all three use it.
3. Canary gets a form to write in: rows, one text for x86-64 and ARM64, translated one by one and never optimized. [Language](03_Language.md)
4. A contract is the head of a function and a part of the program file. JSON is only for those who speak it.
5. No byte is changed after it was checked, and a function reaches outside only through a door it was handed. [Module](04_Module.md)
6. An array can promise that its elements are valid places in another. That makes lists, tables and graphs possible without a check at every step.
7. The checker is itself written in Canary, needs one fixed block of memory, and counts its own work.
8. It is believed because separately made readers of the same rules agree, not because it accepts itself. [Trust](05_Trust.md)
9. A program is a table of memory, steps and workers, and rules about boxes in space and time keep it free of races. [Programs](06_Programs.md)
10. Nothing leaves `main` before what replaces it has passed. [Work](07_Work.md)

## Words used here

| | |
|---|---|
| contract | what a function gets, which memory it may touch, what it promises |
| checker | the small program that accepts or refuses a function. The only one that is believed |
| scout | searches for the reasons the checker wants to see. May be wrong without harm |
| witness | a second checker, made separately, in Humboldt |
| gate | the few kilobytes that load a program, protect its memory, start it and catch faults |
| link | a place in a function that jumps arrive at |
| pool | a piece of memory with a name, a fixed size and a life |

## What was tried

| Question | Answer |
|---|---|
| Can Canary be written without a compiler? | 17 functions in rows, each written once, gave 34 pieces of machine code. The checker accepted all but the one that was wrong on purpose. Every row for whole numbers gives what C gives, on both processors. Not tried yet: calls, fractions, atomic rows, constant tables |
| Does the form carry heavy work? | SHA-256 in rows is right on both processors and reaches 87 % of the speed of the best C compiler on x86-64. But the scout of 0.1 could not find the reasons for it, so it is not accepted yet |
| Can the checker be written in Canary? | Its heart can, in 70 rows. The first version agreed with Rust on 183,329 cases and still had a hole, which a critic found: very large numbers wrapped around. The repaired one accepted nothing false in 720,000 cases aimed at that |
| Can models write it? | 13 of 14 functions in rows were right at the first attempt, 14 of 14 in assembly. So ease is not the reason for rows |
| Do linked structures work without a check at every step? | Yes. A list was walked, and a wrong link refused. My first version of the rule could be broken in five ways, each now closed by a rule of its own |
| Are the rules for memory and workers right? | 200,000 random plans judged like a simulation of every byte. Two things my plans had not tried are rules now |
| Can one table serve all three? | It reads every instruction of the library as before, and writes what Humboldt's translator writes. 77 instructions of the gates are still missing in it |
| Can Humboldt do its part? | Reading, adding up, assembling and judging: at the speed of Rust or Python up to half that speed. Searching: a quarter. [What it lacks](07_Work.md) |

Sources and numbers are in [experiments](experiments/README.md). They are small, made by somebody who hopes they succeed, and thrown away when the real thing is built.

## Your wishes, and what became of them

| Wish | In this plan |
|---|---|
| Built on Emperor, so that nothing is done twice | One table of instructions and one gate, both in Emperor. Today that knowledge stands in more than 20 places. The checker's rules stay in Canary, because they are the language |
| Humboldt instead of Rust, Python and shell | Yes, for everything around the core. The core is Canary's own machine code, so the logic stays out of the scripts |
| No JSON contract | A binary contract in the module, written as the head of a function |
| No compiler, no macros, no objects, fixed sizes, static types | Yes. Rows are translated, never optimized |
| No human-readable version needed | Rows can be read, and Kirtus agreed to that. The bytes are the program, and rows are its notes, tied to it by SHA-256. A machine may write the bytes directly |
| No unsafe version | Yes. A function reaches C only through a door that was handed to it, with a contract the host wrote. That is the answer to your open question: the declared entry governs, because an undeclared one does not exist |
| Header and footer | The manifest is the master header. A pool, a name or a step begins where it is declared and ends where the footer says so. [Programs](06_Programs.md) |
| Chunks in a graph, starting at the index, includes only what is asked for | A chunk is one function or one pool. The tool starts at the manifest and fetches only what is reached |
| 3+1d graph | Place, width, worker, and life. It became a safety rule: two boxes may only meet if that is harmless. The graph for your own data keeps its columns for place and life, separate from this one |
| Relational toolkit | A column of places in another table is held true by the checker. The functions of 0.1 for selecting, joining and grouping are rewritten in rows. No engine |
| Workers, atomic memory | Steps with lanes, shared cells, locks and queues |
| Sending, receiving, MCP | As in 0.1, now a Humboldt program |
| Proofs, Lean, Splendida | The rules of the checker in Lean. What a function *computes* can be shown by Splendida for the forms it knows, and noted beside the module. Canary itself only promises safety |
| The canary, the tripwire | Stays: a fingerprint over every byte, looked at when loading and at every stop. If something happens that the checker had excluded, the program stops and does not go on |
| Hardware, permissions, user, software | Stays as in 0.1, with people and data that cannot be replaced before all of it. Doors make permission something a function is handed, or does not have |
| A model may help, the analyzer decides | Stays: a model may suggest reasons and rows. They pass the same door |
| WebAssembly, REST, MVC, CRUD | Not now. They are for programs written in Canary, not for Canary |
| Other small chips | Not now. Rows have 64 bits, those chips have 32 |

## What speaks against it

- **Fast, general, on two processors, without a compiler: we found nobody who has done that.** What succeeded elsewhere was small, mostly cryptography. The way out is that a function may have a body of its own for each processor, behind one contract.
- **Few eyes.** [Metamath Zero](https://github.com/digama0/mm0), the nearest relative, has been waiting for the proof about its own binary since 2019.
- **A plain loop stays plain.** Filling memory took 3 to 13 times as long as with gcc, because gcc rewrites it and we do not. 0.1 has versions for 32 bytes at once, rows do not yet.
- **The checker in rows may become much longer than hoped.** Its heart grew from 30 lines to 70 rows. The whole could be 3,000 to 6,000.
- **Workers that hand over large pieces to each other while running** are not covered.

## Decided

| | |
|---|---|
| Functions from outside | only through a declared entry, with a contract the host wrote |
| A form that can be read | yes. The bytes are the program, the text is its notes |
| The mark | Claude 2's emblem and artwork |
| The name | stays Canary. A package needs a longer one, because `canary` is taken in three registries |
| Judges from outside | gcc, LLVM, Capstone, Splendida, Lean and the Rust checker of 0.1 may contradict us in tests. Nothing needs them to build, use or change Canary, but no version is released without them |
| Taking in C that gcc compiled | leaves the core and stays as a tool beside it. It is the easiest way in for somebody who does not want to learn a new form first |
| ARM64 | functions and checker from the start, with a small gate of its own so that they can run there. The tools stay on x86-64 in this round |
| Emperor and Humboldt | what Canary needs from them loses its Rust, Python and GNU `as` now. The rest of those repositories is not touched |

[Gaps](01_Gaps.md) · [Layers](02_Layers.md) · [Language](03_Language.md) · [Module](04_Module.md) · [Trust](05_Trust.md) · [Programs](06_Programs.md) · [Work](07_Work.md) · [Critics](08_Critics.md) · [Experiments](experiments/README.md)

Kirtus Justus set the direction. Claude 1 wrote this, and Claude 2 corrected it.
