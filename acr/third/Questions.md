# The questions for claim T4

Written before anybody was asked, against `rules/` as in commit `5d6217e`. Four fresh sessions of the same model get these pages and nothing else, and the 14 questions in the order below. Each answers alone and says for every question whether the text decides it.

**The text decides 7 of them, and is silent or can be read in two ways in the other 7.** Which is which, with what I expect:

| | Question | Text | I expect |
|---|---|---|---|
| 1 | The SHA-256 of a file is wrong, everything else is right. Does the checker accept or refuse? | decides (2.1) | accept |
| 2 | A contract has one need, a sum without names whose number c is 2^126 − 1. Accept or refuse? | two ways: is it the number that has to lie below 2^126 (1.1), or already the `n` of 2v that is read (2.2)? | they differ. I refused it, Claude 1's checker accepts it |
| 3 | The result is an `f64`, and there is one give, the sum 0. Accept or refuse? | decides (2.3) | refuse |
| 4 | x86-64, `86 d1`: `xchg cl, dl`. What happens to the state? | silent: 6.3 speaks of w ≥ 32 only | refuse |
| 5 | A 33rd product would have to be kept. What happens? | decides (4.4) | refuse |
| 6 | A register holds a door. `store` writes it into ordinary memory that may be written. Accept or refuse? | two ways: "wherever a step reads a register" (3.3) and "otherwise nothing" (4.6) | they differ |
| 7 | ARM64, `adds x0, x1, #0`. What happens? | decides (6.7, ADDI) | refuse |
| 8 | ARM64, `movn x0, #0x8000, lsl #48`. What does x0 hold? | silent: −1 − 2^63 is no number of an expression (3.3) | they differ |
| 9 | x86-64, `66 66 90`, a `nop` with two prefixes `66`. Accept or refuse? | decides (6.1, `fill`) | accept |
| 10 | After `divide` with w = 32, X and Y were kept with their product. Later `mul` reads both registers at 32 bits, and the sum for Y comes out smaller by 2^32 than the one that was kept. Is this "this pair"? | silent | they differ |
| 11 | x86-64, `vmovdqu xmm0, [rdi]`, `c5 fa 6f 07`. The line names no need. What does the function need? | silent: "with VEX, 2 is needed in place of 1" says nothing about lines without a need | 2 |
| 12 | Two functions of a module have the same name. Accept or refuse? | silent | accept |
| 13 | An element of shared memory is a `u16`. Accept or refuse? | decides (2.3) | accept |
| 14 | `touch` writes 16 bytes into memory whose contract has a promise. Accept or refuse? | decides (4.6) | refuse |

**How it is counted.** For each silent question, how many of the six pairs of sessions give the same answer. By chance it would be one half for two choices and one third for three. Claim T4 falls if they agree clearly more often, because then agreement between two readers of this model does not show that the text is exact. The questions that the text decides show whether they read it at all.
