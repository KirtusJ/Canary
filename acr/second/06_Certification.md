# Final checks and certification

## What was run at the end

On x86-64 Linux, with the version this file is part of: this review merged with 0.1.1, and everything run again after that. GitHub's machines run the same suite on x86-64 and ARM64, and a part on Windows.

| | |
|---|---|
| `tests/run.sh quick`, with Splendida | all right |
| `tests/edges.py` | 233 of 233, and 230 of 230 on ARM64, where three checks do not apply |
| `tests/edges_mutants.py` | 50 mistakes put back, one at a time, all noticed |
| `tests/splendida.py` on all three libraries | 7,521 of 7,575 different reasons confirmed, all damaged ones refused |
| The five files of the checker against Emperor's profile | the same, byte for byte, as they are in 0.1.1 |
| `design/render.py` twice | the same five files, byte for byte |
| Both examples of `examples/family` | as printed |
| The examples of `README.md` and `docs/contracts.md`, from the text of the pages | as printed |
| A last reading by a fresh instance of Claude, from a new clone | ten findings, [repaired](04_Demolition.md#what-broke-in-my-own-tests) |

## Why this stage stays open

The first review left it open for somebody else. I am not somebody else enough: a second session of the same model can find what the first one overlooked, and did, but it cannot stand for the work in its place. What it can hand on is a smaller question. Whoever comes from outside no longer has to ask whether the sums are right or whether the command says what the function did. They can begin with [what else a file can say](../06_Certification.md#for-whoever-reviews-it-next), and with what else an instruction can do. The two holes in the checker that others found since are one of each kind.
