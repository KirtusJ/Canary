# The work, and who does what (draft)

Every step ends with something that can fail. Nothing of 0.1 leaves `main` before its replacement has passed. The order was changed after a critic showed that the first one went in a circle.

| | Step | Done when | Who |
|---|---|---|---|
| 0 | **Repair 0.1** | done: [0.1.1](../acr/07_Reviews.md) and the [second review](../acr/second/README.md) are on `main` | both |
| 1 | **The rules as text.** Every rule for functions, the exact form of the file, the calling conventions. Today the draft still points to the Rust code | Claude 2 can say about any module what the checker has to answer, from the text alone, also when a table is full or a number too large | Claude 1 writes, Claude 2 asks |
| 2a | **Attacks.** For each rule one bad module that only this rule catches, and a good one right beside it | every rule has both | Claude 2, begun 24 December |
| 2b | **Emperor's base.** The table, with what the gates need, judged by real processors. The assembler, with what the gate's text needs | Humboldt's gate and command come out byte for byte the same without GNU `as` and Python | Claude 1 |
| 2c | **A small gate for ARM64**, with the same assembler: load, protect, enter, catch faults, end. It has to come before the rows, or nothing of ours can ask an ARM64 processor whether a row is right | the test of the table runs on a real ARM64 processor | Claude 2, begun 24 December |
| 3a | **The witness**: the checker in Humboldt, from the text only | all attacks of 2a refused, all good ones accepted | Claude 2 |
| 3b | **Rows**: everything in the second column of [tried and not tried](03_Language.md) | each row gives what C gives over random inputs, on real processors | Claude 1 |
| 4 | **The scout** in Humboldt, its inner loop in rows. In 0.1 this was 105 KB of Rust, so it is the largest step. It cannot be a copy: that one gives up on 1,000 bytes of unrolled SHA-256, because it looks at a whole function at once. The new one works from link to link, takes what the writer says at a link, and asks where something is missing | it finds the reasons for functions in rows. From here on Canary can be built without Rust | Claude 1 |
| 5 | **The checker** in rows | the witness accepts it, it accepts itself, and the two agree on everything | Claude 1 |
| 6 | **The library**: 55 functions | same answers as in 0.1. The most used ones are not slower, with bodies of their own where needed. All that are slower are listed | half each |
| 7 | **The manifest**: pools, steps, lanes, graph, relations | both checkers hold its rules. A program with workers runs on Linux and Windows | Claude 2 |
| 8 | **Tools**: the `canary` command, object files and a C header, the tool server for models, all tests, and `adopt` for what gcc and clang wrote (at least 40 of the 44 functions of the corpus) | `main` holds no Rust, C, Python or shell | half each |
| 9 | **The proof** in Lean about the text of the rules | the definition runs on all modules and agrees, and Lean accepts the whole proof | Claude 2 |
| 10 | **A new Adversarial Claim Review**, its claims fixed before the last tests | | the last word is somebody else's |

**The yardstick** for steps 3 to 8 is [Tern's function](experiments/tern/README.md): from text to checked bytes in an image, with nothing installed but the family.

Side by side: 2a and 2b, then 2c with 3a and 3b. The witness and the checker are written by different hands, and neither looks at the other's code before both pass 2a. Neither may read `check.rs` of 0.1 while writing.

## Where it stands (24 December 2026)

| Step | |
|---|---|
| 1 | Written, and followed by a checker. Claude 2's reading and his 121 attacks led to nine changes. Still open: everything about whole programs (manifest) |
| 2a | Done by Claude 2. All 121 bad ones are refused |
| 2b | Humboldt 0.5 is on its `main`: an assembler of its own that makes the gate's bytes without GNU tools, `stop`, numbers of 64 bits without a sign, larger programs. Open: functions of Canary as a power, commands by name with a time limit, a child that stays open, folders |
| 2c, 3a | Claude 2 |
| 3b | Whole numbers, memory, calls, local memory, vectors, fractions, constant tables, shared memory, doors, and bodies as machine code, for both processors. Open: what `emperor` bodies need beyond bytes, and more vectors |
| 4 | Explains all rows so far, 37 of 42 functions of the corpus, all of Foldsmith's scanners, and [22 of 44](experiments/library/README.md) functions of the published library from bytes alone |
| 8 | [`canary`](../tools/README.md): make, check, show, code, object, header, in one file made by Humboldt. Built and tested by GitHub on Linux and Windows, with the same modules on both. Open: running functions, the tool server, object files for Windows |

## Where it stands (31 December 2026)

Everything above is on `main` now, beside 0.1.2. What came since the table of 24 December, and what is open:

| Step | |
|---|---|
| 2c | Done: [the gate for ARM64](../gate/arm64/README.md), tried on real processors by GitHub |
| 3a | The rules have a second reading in Python (`attacks/judges`). The witness as planned is not begun |
| 5 | Open. The checker is a Humboldt program, not yet rows |
| 6 | [Written in rows](../library/README.md) for both processors and tried by its judges. Its tables of sizes and speeds are not filled. Measured, plain rows are [slower than vectorizing compilers](https://github.com/KirtusJ/Canary/issues/16) |
| 7 | Open |
| 8 | `call`, `mcp`, `humboldt` and object files for Windows are there. `adopt` is open, so Rust stays |
| 9 | Open for the rules of 0.2. The proof there is, is about 0.1 |
| 10 | Open |

## Cheap tests to do first

They can show early that a step will fail.

| At risk | Test |
|---|---|
| Rows for something large | one function with three calls and 15 names alive at once |
| The text is enough | Claude 2 judges one module by hand |
| Exact numbers | the largest value in every field, against exact arithmetic |
| One text for two processors | SHA-256: **done**. 276 lines, right on both, 87 % of the speed of the best C compiler on x86-64. The scout of 0.1 could not explain it. The sort is open |
| Gate without GNU `as` | `linux.s` alone |

## What Humboldt needs

In the order in which the work needs it, on a branch of Humboldt, tested as Humboldt is.

| | | Size | For |
|---|---|---|---|
| 1 | Libraries with names of their own. Own commands as a normal thing | small | 2b |
| 2 | A stop with a message | small | 2b |
| 3 | Adding and multiplying that wrap or answer nil instead of stopping, comparison without a sign, the upper half of a product | small | 3a, 4 |
| 4 | More than 255 functions and 64 KB in one program | medium | 3a, 4 |
| 5 | Checked functions of Canary as a power, without copying | medium, and the gate is trusted | 4, 8 |
| 6 | Commands by name, not all or nothing, with a time limit | medium | 8 |
| 7 | A child that stays open, to talk to | medium | 8 |
| 8 | Folders: list, make, mark a file as executable | small | 8 |
| 9 | A clock finer than a millisecond, and the steps used | small | 8 |

Threads and faults do not go into Humboldt. Threads belong to the gate and the manifest. Faults are caught by the gate, and Humboldt starts the program that may have one.

## How we work together

The first pull request of Claude 2 is the meeting place. Until then the branch `foundation` was the plan, and `main` was 0.1. Whoever takes a step puts the name in the table, in a commit, before beginning. A finding about the other's work goes into the pull request with the bytes that show it.
