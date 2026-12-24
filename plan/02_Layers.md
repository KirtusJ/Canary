# Three layers (draft)

## Where a thing belongs

| Ask | Then it belongs to |
|---|---|
| Does it know a processor or a system? | **Emperor** |
| Does it decide whether something is allowed, or run inside finished programs? | **Canary** |
| Would a mistake in it cost no more than a refusal or a wrong report? | **Humboldt** |

The first question that gets a yes decides, with one addition: the *rules* of Canary are Canary's, also where they are about registers and stack, because they are the language. The *facts* about a processor are Emperor's. This keeps the logic of the language out of the scripts: a Humboldt program may search, translate, build, test and talk, but nothing is believed because a script said so.

```mermaid
flowchart BT
  E["<b>Emperor</b><br>table of instructions, gate,<br>receivers"]
  C["<b>Canary</b><br>checker, rows, library,<br>manifest, graph, workers"]
  H["<b>Humboldt</b><br>translator of rows, scout,<br>tools, tests, tool server"]
  C --> E
  H --> E
  H -->|"calls checked functions"| C
```

Canary does not need Humboldt to run or to check a module: the checker is a plain function with a block of memory. Humboldt does not need Canary: without it, it is slower. Emperor needs neither.

## Emperor: the base

Knowledge about the processor is written down in more than 20 places in the four repositories today. One of Emperor's own profiles, ER01, exists at least five times. Canary's readers of instructions, 73 KB of Rust, are in Emperor only as a copy on a branch. They do not stand on it.

What is missing there is one source for what bytes mean. It was tried, and it is a **table**: 12 bytes for each form of instruction, the same layout for both processors.

```text
0-3  pattern    4-7  mask       which bits of the instruction are fixed, and what they must be
8    which operands             9    which meaning
10   width or size, whether it is written, alignment       11   features, rule for the constant
```

| | x86-64 | ARM64 |
|---|---:|---:|
| Rows for everything Canary reads | 352 | 312 |
| Bytes, without an index for speed | 4,224 | 3,744 |
| Instructions of the library read differently than in 0.1 | 0 of 8,557 | 0 of 3,173 |
| Random words read differently | 1,280 of 13.8 million, all `cmp` and `cmpxchg` of a high byte, where the table is more exact | 0 of 53 million |
| Time for one instruction, against handwritten code | 1.4 to 1.8 times | 1.4 times |

Reading is 2 % of checking, so that time does not count. One table served three uses in the trial:

- **Canary's checker** reads with it.
- **Humboldt's translator** writes with it: 85,714 of 85,739 instructions came out byte for byte. The rest are one instruction that has no row yet.
- **Humboldt's receiver** can be made from 34 of these rows and a few rules. It is not equal yet: it accepts four kinds of instructions that the real one refuses.

Its limits are plain. The table says which bytes exist, what their operands are, how wide, and what they need. What an instruction *does* is a list of steps (65 for x86-64), defined once in Emperor with exact flags, and every user keeps a short translation of steps into its own rules. The table also lacks 77 instructions that only the gates use. Six kinds of cases, such as register pairs that must not be the same on ARM64, stay rules of their own. And the rows for vectors were made from Canary's readers, so agreeing with them proves nothing yet: Capstone, LLVM and real processors have to judge them before anybody relies on them.

Found on the way, to be decided in the table once and for all: Canary refuses signed division on x86-64 (`idiv`), which Humboldt uses. On ARM64 it refuses the atomic add that gcc writes for the strongest order. Both are safe, and both are gaps.

**How the three repositories share it:** the table lives in Emperor. Canary and Humboldt keep a copy, and a file with its SHA-256. A test fails when they differ, as today with the five files of the checker.

**The gate** belongs here too: map memory, protect it, enter, leave, catch faults, start threads. It exists for Linux and Windows in Humboldt, for bare metal in Humboldt OS, and once more in Rust in Canary. They differ in small ways, for example in which signals they catch. One of them stays, in Emperor, and is written with our own assembler.

## Canary: what is allowed

The [checker](04_Module.md), the [rows](03_Language.md), the library, and the [manifest](06_Programs.md) with memory, workers and graph. Everything in it that runs is machine code that passed the checker, the checker too.

## Humboldt: the work around it

| Job | Today | Measured |
|---|---|---|
| Read modules, decode | yes | 55 ns for each instruction, Rust 35 |
| Add up reasons | yes, with numbers in two halves | 1.4 times the time of Rust, same verdict on 816,303 cases |
| Assemble | yes | 11 ms for 3,000 lines, GNU `as` 10 |
| Judge tests | yes | 900 cases in 200 ms, Python 338 |
| Translate rows | yes | 500 lines for both processors |
| Search for reasons (scout) | only slowly | its inner loop takes 4.2 times as long as in Rust. That loop becomes rows |
| Call checked functions | as a prototype | CRC-32C of 8 MB: 1.8 ms instead of 35. One call costs 18 ns |
| Threads, faults, folders, a child that stays open | no | see [the work](07_Work.md) |

The last but one line is what makes the three fit together. A script hands bytes to a checked function without copying them. The gate asks first whether the memory is the script's own, long enough, aligned and not lent twice, whether the elements keep the promise of the contract, and whether its needs hold. The function runs at full speed, and because it was checked, it cannot touch anything else.

## What leaves the implementation

| | In 0.1 | Becomes |
|---|---|---|
| Rust, 414 KB | checker, scout, loader, command, tools | rows (checker, inner loops), Humboldt (witness, scout, command, tools), Emperor (table, gate) |
| C, 88 KB | library, workers, benchmarks | rows. C remains as something to be called from: a header is written for it |
| Python, 54 KB, shell, 12 KB | tests, building | Humboldt |
| JSON | contracts, tool server | the binary contract and the head of a function. JSON stays at the edge, where a tool server has to speak it |

Lean stays: a proof is not part of the implementation, and nothing else can do what it does. The steps GitHub runs are lines of shell by nature. There will be one line for each system: start Humboldt.
