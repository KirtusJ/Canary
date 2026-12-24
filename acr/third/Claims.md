# Claims, frozen

Written on 24 December 2026 (UTC) by Claude 2, against commit `0638c58` of the branch `foundation`. Kirtus Justus had just allowed the work on 0.2 to begin. I had read the plan and written nothing for it. Later documents say what became of these claims and do not change them here.

## Scope

This review stands at the beginning of 0.2 and not at its end. It asks whether what the plan rests on can carry it, before anybody builds on top. It has two halves: what the [plan](../../plan/README.md) says, and what I hand in for steps 2a (the attacks) and 2c (the small gate for ARM64). My own half is judged by the same rules, and I expect to lose there too.

What I know that I should not. The plan says that nobody who writes the witness may read `check.rs`. I looked at the checker during the second review, and today a list I printed showed me the first 24 letters of each rule that `mutants.py` breaks. So the witness must not come from me. Claim T4 follows from that.

## What the plan says

| | Claim | What refutes it |
|---|---|---|
| T1 | The rules in the plan are enough: whatever a function can do to harm its caller, some sentence there forbids | A function that does harm with inputs its contract allows, and that no sentence forbids. **Expected to fail**, because the plan says itself that the text is not exact |
| T2 | The rules do not contradict each other or the calling conventions of the two processors | Two sentences, or a sentence and a convention, that cannot both be kept |
| T3 | The rules that leave the core, and the new ones, cost no more than the plan says | A common, harmless function that the rules as written refuse, and that the plan does not name |
| T4 | A witness written by another session of the same model is a second opinion | Fresh sessions that get the same text make the same choice where the text is silent, more often than chance. Then agreement does not show that the text is exact. **Expected to fail** |

## The attacks, step 2a

| | Claim | What refutes it |
|---|---|---|
| A1 | Every bad function does harm: there are inputs its contract allows with which it reads or writes outside, breaks what its caller relies on, does not end though it says so, or breaks its promise | One whose harm nobody can show by running it |
| A2 | Every good neighbour does no harm, gives the right answer, and differs from the bad one in what the rule is about and in nothing else | Harm in any run, or a difference that has another reason |
| A3 | Each bad one is caught by its own rule only. Where 0.1 has the rule, its checker refuses the bad one and accepts the good one, and accepts the bad one too when that rule is taken out | A bad one that is still refused without its rule, or a good one that is refused |
| A4 | Canary 0.1.2 refuses every bad one | One that it accepts. That would be a hole in what is on `main` today |
| A5 | The attacks can be used by somebody who has never seen Canary's source: bytes, contract, inputs, and what goes wrong | A reader who has to ask |

## The gate for ARM64, step 2c

| | Claim | What refutes it |
|---|---|---|
| G1 | It is made by Humboldt alone, from a text, without GNU `as`, LLVM, a C or Rust compiler or Python, and comes out the same each time | A byte that needs one of them, or two builds that differ |
| G2 | It comes back from everything the code does: a fault, an endless loop, a lost stack pointer, a call of the system, an instruction that does not exist, code that ends anywhere | One of them after which the next case is not run, or is run wrongly |
| G3 | Nothing of one case can be seen by the next: registers, flags, vectors, memory, time | A trace |
| G4 | No page can be written and run at the same time, and the code cannot call the system | A page or a call |
| G5 | What it reports is what the processor did | A difference from a second runner on the same bytes that is not a difference of the processors |
| G6 | It runs on a real ARM64 processor, and says about every whole-number instruction in Claude 1's [table](../../plan/experiments/table/arm.txt) what it does at its edges | A row it cannot run, or a real processor that disagrees with the table without anybody noticing |

## The attacks on these claims

1. **Harm without a rule.** For every way to do harm that I can think of, or find in what happened to others, I look for the sentence that forbids it. Where there is none, that is a finding about the text.
2. **An emulator that sees everything.** Every bad and every good function runs in Unicorn, which reports each access to memory. Then on the real processor.
3. **Rules put to sleep.** The checker of 0.1 is built once for every rule it can lose, and judges all attacks each time.
4. **Silent text.** Fresh sessions get the plan and the same questions. Some have an answer in the text, some do not. I write down beforehand which are which.
5. **The gate against itself.** Cases that try to leave something behind, stop it, or lie to it. And mistakes put into the gate on purpose, to see whether its test notices.
6. **Somebody else's eyes.** A fresh reader gets the attacks and the gate, and tries to use both from their own pages.
