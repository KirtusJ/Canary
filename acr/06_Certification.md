# Final checks and certification

## What was run at the end

On 24 December 2026, with the version this file is part of:

| | |
|---|---|
| `tests/run.sh` with two million instructions, on GitHub's x86-64 and ARM64 machines | all right |
| The part for Windows, natively | all right |
| `tests/mutants.py` | 55 broken rules, all noticed. One change that makes no difference, rightly not noticed |
| `lean proof/Canary.lean` | holds, with the axioms `propext`, `Classical.choice` and `Quot.sound`, and nothing left open |
| `proof/weaken.py` | 16 rules taken out one at a time, the proof fails each time |
| A fresh clone, built and tested | all right |
| The checker against its [profile in Emperor](https://github.com/KirtusJ/Emperor/tree/canary/languages/contracts) | the same five files, byte for byte |

## Why this is not a certificate

An Adversarial Claim Review ends with somebody who says: I have checked this, and I stand for it. The one who built a thing can say what he did. He cannot be the one who certifies it. So this stage stays open until somebody else has done it.

What I can say for the work: every claim that did not hold is named as such, every mistake I found is written down, and I know of no way to make Canary accept a function that leaves its memory.

## For whoever reviews it next

If I had a day to break it, I would start here:

1. **What else can a file say?** That question found the worst hole. `Module::read` and `frame` in [`module.rs`](../src/module.rs) and [`check.rs`](../src/check.rs) take several lists from the file. For each one: who looks at it, and when?
2. **The rounded stack pointer** (`round`). It is the rule with the most special cases, and only a few functions use it.
3. **Calls**, above all a last call as a jump, with a part of the stack lent as memory.
4. **Flags after unusual instructions.** The readers say for each instruction whether the flags are a full comparison. One that is said to be and is not would be a hole.
5. **The loader** in [`native.rs`](../src/native.rs). It has `unsafe` in it, and none of it is proven.

A module that is accepted and does something it must not is the shortest possible report.
