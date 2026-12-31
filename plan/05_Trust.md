# What has to be believed (draft)

If Canary is written in Canary, who checks the checker? This page says what each piece of evidence is worth, and in which order they are built.

## A checker that accepts itself

It proves less than it sounds. If the accepting run was right, the checker's own code stays in its memory, ends, and gives back the stack. It does not prove that "accepted" means "safe": a checker that accepts everything accepts itself too. Of the 13 mistakes that [Keel](https://arxiv.org/abs/2611.11117) found this autumn in BCF, a certificate checker made for the Linux kernel, self-acceptance would have caught about four, by our count. So it is a health check, and we will not call it more.

What stands behind the checker is something else: three readers of the same rules, made separately.

| | Written in | Made by | For |
|---|---|---|---|
| **The checker** | Canary rows | one of us | daily use. A plain function without an operating system |
| **The witness** | Humboldt | the other of us, from the [text of the format](04_Module.md) alone | a second opinion on every module, and the first run |
| **The definition** | Lean | later | the theorem: what the definition accepts stays inside. And a third opinion, because a definition in Lean can be run |
| **Splendida** | its own Rust, by another model | it exists | the sums only. It has judged 7,575 different reasons of the library and confirmed 7,521. The other 54 it could not be asked |

**The checker decides.** It is what runs in a kernel, on ARM64 and in firmware, where no witness is. But no version of it is released unless the witness agreed with it on every module we have, and Splendida on every reason in them, on hostile ones, and on thousands of spoiled ones. A difference is a mistake in one of them or in the text, and all three are possible.

**What the three do not catch:** a mistake they share. They share two things. One is the text of the rules, which is why the Lean proof is about the text and not about a program. The other is the table of instructions. A wrong row is wrong for all of them, so every row has to agree with a real processor, at the edges too: 0, 1, the largest value, and leftovers in the upper half of a register. That test carries the SHA-256 of the table, and a table without it is not used. It cannot be skipped, and it has to exist before the other places that describe instructions are given up. One table is also one mistake: in 0.1 the model in the tests was right about a bit search where the checker was wrong, and only a comparison of the two would have shown it. So the first use of the new test is to put that mistake back and see it noticed. A critic marked one store of 8 bytes as one of 4: all 109 functions of the library for x86-64 still passed, and only the test on the processor noticed.

A warning from the first day: the heart of the checker, written in rows, agreed with the Rust version on 183,329 cases, and had a hole. Two facts with very large numbers made its total wrap around, and it accepted that -1 is not negative. A critic found it, not a test. Agreement on friendly cases is worth little. For each rule there has to be a test that aims at that rule, and the rule has to be broken on purpose once to see whether the test notices.

## Starting without Rust or C

1. The Humboldt command exists. It builds itself, and its own receiver of 1,432 bytes judges every program it runs.
2. The witness runs in it. Nothing the witness does can leave its cell.
3. From then on Canary can be built without Rust: the witness is the first checker.
4. The witness accepts the machine code of the checker in rows.
5. That checker accepts itself, and agrees with the witness on everything else.

Nothing in this chain was made by a C or Rust compiler. But some bytes in Humboldt today came out of GNU `as`, started by a Python script: the gate (4,576 bytes on Linux, 5,952 on Windows), the fixed routines of its translator, and the list of Windows functions. That has to go first. An assembler of 12 KB in Humboldt gives the same bytes as GNU `as` for the 68 instructions it knows. It cannot read the gate yet: names for constants, and about 77 instructions, are missing.

## What remains

| Has to be right | How large | How we know |
|---|---|---|
| What each instruction means | a table, one per processor | compared with real processors, Capstone and LLVM, as in 0.1 |
| The rules | the checker. Its heart took 70 rows for 30 lines of Rust. The whole may be 3,000 to 6,000 rows | witness, Lean, one attack for each rule, and mutation: break one rule at a time and see whether a test notices |
| The gate: copies and checks a module, protects pages, hands over doors, looks at data from outside, enters, catches faults, starts threads | about 5 KB per system | the smallest list we can make, by address. What in it only calculates moves out and becomes a checked function |
| The processor and the system | | their manuals |

## Judges from outside

GNU `as`, gcc, clang, Capstone, LLVM, QEMU, Lean, and the Rust checker of 0.1 stay useful, as opponents. None of them is needed to build, use or change Canary, and none is in it. They run in a test job of their own, started by Humboldt, which is skipped where they are missing and says so. The test on the real processor is not one of them: it needs nothing but the gate. The Rust checker stays where it is now, under the tag `v0.1`, and judges from there.
