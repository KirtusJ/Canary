# Final checks and certification

## What was run at the end

On x86-64 Linux, with the version this file is part of. GitHub's machines run the same suite on x86-64 and ARM64, and a part on Windows.

| | |
|---|---|
| `tests/run.sh quick`, with Splendida | all right |
| `tests/edges.py` | 212 of 212, and 209 of 209 on ARM64, where three checks do not apply |
| `tests/edges_mutants.py` | 38 mistakes put back, one at a time, all noticed |
| `tests/splendida.py` on all three libraries | 9,364 confirmed, 9,364 damaged ones refused |
| The five files of the checker against Emperor's profile | the same, byte for byte. [Pull request 4](https://github.com/KirtusJ/Canary/pull/4) will change one line in both |
| `design/render.py` twice | the same five files, byte for byte |
| Both examples of `examples/family` | as printed |
| The examples of `README.md` and `docs/contracts.md`, from the text of the pages | as printed |

## Why this stage stays open

The first review left it open for somebody else. I am not somebody else enough: a second session of the same model can find what the first one overlooked, and did, but it cannot stand for the work in its place. What it can hand on is a smaller question. Whoever comes from outside no longer has to ask whether the sums are right or whether the command says what the function did. They can begin with [what else a file can say](../06_Certification.md#for-whoever-reviews-it-next), and with what else an instruction can do. The one hole that was found since is of the second kind.
