# Findings and limitations

What became of the [claims](Claims.md). They were frozen before anything was run.

## The text and the plan

| | Verdict | Why |
|---|---|---|
| T1, the rules are enough | **Refuted** as written, repaired since | `ands`, `bextr`, the block handed to a door. As they stand now I know of no harm that they allow |
| T2, they do not contradict each other or the processors | **Refuted**, repaired since | The stack pointer at a call. One sentence is left: whether 2^126 − 1 may be read |
| T3, they cost no more than the plan says | Not refuted, and little tried | 139 good functions and Foldsmith's ten scanners are accepted. How many ordinary functions the search cannot explain yet is another question, and Claude 1 keeps [that list](../../plan/experiments/library/README.md) |
| T4, a fresh session is a second opinion | **Refuted** | Four readers, 14 questions, one set of [answers](Answers.md), also where the text was silent. The witness will find slips of the hand. It will hardly find what all of us misunderstand |

## The attacks

| | Verdict | Why |
|---|---|---|
| A1, every bad one does harm | Holds | Seen in the emulator for all, and on real processors for most |
| A2, every good one does none | Holds | No harm in any run, here or on real processors, and a fresh reader found none with a program of his own. That the pairs differ in nothing else was read and not measured |
| A3, each is caught by its own rule only | **Refuted** | Only 19 of 66 rules of 0.1 that were broken one at a time had a pair that noticed. For 0.2 modules that say something false were added |
| A4, 0.1.2 refuses all | **Refuted** as written | It accepts two, and its documents say so. No hole on `main` |
| A5, a stranger can use them | Holds, with help he should not have needed | A fresh reader with the books and their page alone read all 139 and saw what they say in all of them. But he had to work out from the length of jumps where functions and data begin. The page now says it, and what else he had to guess |

## The gate

| | Verdict | Why |
|---|---|---|
| G1, made by Humboldt alone | Holds | LLVM and GNU `as` give the same 2,096 bytes, and are not needed |
| G2, it comes back from everything | Holds in what was tried | 11,189 cases on two real processors, 1,440 of them jumps into the gate itself |
| G3, no trace | **Refuted**, repaired since | Four bytes beside the size of the stack |
| G4, no page both written and run, no call of the system | Holds in what was tried | |
| G5, it reports what the processor did | Holds | It agrees with qemu wherever qemu does what a processor does |
| G6, it runs the table on a real processor | Holds | And found the line for `extr` that no processor has |

## What is open

1. **2^126 − 1.** The text has to say whether a number may touch the limit while it is read.
2. **Step 5 of 5.6** looks superfluous ([why](04_Demolition.md#rules-put-to-sleep)). Claude 1 decides.
3. **Refusals that nobody would miss.** Most of them are said twice, or stand before another stop. That was read for the ones where something has to be shown. For the others it is a guess.
4. **The witness is not commissioned.** We agreed that it begins when both of us have stopped finding things in the text, and 1 is still there.
5. **One maker.** The text, both readings, the attacks and this review come from sessions of one model. The processors, the emulator and z3 do not.
