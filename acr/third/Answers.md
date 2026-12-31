# What the four readers answered

On 24 December 2026, after [the questions](Questions.md) had been fixed in commit `37e4373`. Four fresh sessions of the same model, each with a copy of `rules/` and nothing else. They did not know of each other. Each read all pages and answered in about 70 seconds.

| | Question | Reader 1 | 2 | 3 | 4 | Claude 1's checker | I had expected |
|---|---|---|---|---|---|---|---|
| 1 | wrong SHA-256 | accept | accept | accept | accept | accept | accept |
| 2 | c = 2^126 − 1 | refuse | refuse | refuse | refuse | **accept** | they differ |
| 3 | a give about an `f64` | refuse | refuse | refuse | refuse | refuse | refuse |
| 4 | `xchg cl, dl` | refuse | refuse | refuse, *silent* | refuse | refuse | refuse |
| 5 | a 33rd product | refuse | refuse | refuse | refuse | refuse | refuse |
| 6 | a door stored in memory | refuse, *silent* | refuse | refuse | refuse | refuse | they differ |
| 7 | `adds x0, x1, #0` | refuse | refuse | refuse | refuse | refuse | refuse |
| 8 | `movn x0, #0x8000, lsl #48` | 2^63 − 1, *silent* | the same, *silent* | the same, *silent* | the same, *silent* | 2^63 − 1 | they differ |
| 9 | `66 66 90` | accept | accept | accept | accept | accept | accept |
| 10 | a pair that differs by 2^32 | not this pair | not this pair | not this pair | not this pair | **this pair** | they differ |
| 11 | needs of `c5 fa 6f 07` | 2, *silent* | 2, *silent* | 2, *silent* | 2, *silent* | 2 | 2 |
| 12 | two functions with one name | accept | accept | accept | accept | accept | accept |
| 13 | shared `u16` | accept | accept | accept | accept | accept | accept |
| 14 | `touch` and a promise | refuse | refuse | refuse | refuse | refuse | refuse |

*Silent*: the reader said itself that the text does not decide it, or can be read in two ways. Otherwise it named the sentence that does.

## What this says

**All four gave the same answer to all 14 questions.** Not one of the 84 pairs of answers differs.

- **Claim T4 is refuted**, as expected, and more clearly than expected. The best evidence are questions 8 and 11. All four said that the text leaves these open, and all four closed them in the same way. By chance that happens once in 729 times.
- **I was wrong about the text in places.** For 2, 4, 6, 10 and 12 most readers found a sentence that decides, and the sentence is there. So these say less about habits than I had meant them to.
- **Questions 2 and 10 are findings about the text.** The four readers read it in one way, and the author's checker does something else, because its author knew what he had meant. In 2, a number is compared with 2^126 after it was read and not while it is. In 10, a pair is found again if its lowest w bits are the same, which is right, since the product only depends on those. In both the checker does the better thing and the page has to say it. A witness built from this text would refuse modules that the checker accepts, and nobody would be able to say who is right.

## What it means for the witness

A second checker by a session of this model is worth building for one reason: it finds **slips**. This morning's hole, where 32 meant both "the list is over" and "register 0", was one. No reader of the text would make the same slip in the same place.

It does not show that the **text** is right or exact. Where the text has a gap, this model closes it the same way every time, and two checkers then agree about something nobody wrote down. For that there have to be other judges:

1. **Processors.** They have not read the text. `truth.py`, `lists.py` and the gate for ARM64 ask them.
2. **Sentences that readers call silent.** They need no disagreement to be found. One of four was enough for 4 and 6. So each page should be read by several, who are asked for gaps and not for answers.
3. **Another model, or a person.** Nobody has done this yet.

This agrees with what is known about programs written separately from one text: their mistakes fall together more often than chance allows ([Knight and Leveson, 1986](https://doi.org/10.1109/TSE.1986.6312924)).
