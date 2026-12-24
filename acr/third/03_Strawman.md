# Strawman

Weaker and louder versions that must not be mistaken for the case.

| Said too loudly | What is true |
|---|---|
| "Two independent checkers agree" | They are two sessions of one model. [Four fresh ones](Answers.md) answered 14 questions alike, also where they said themselves that the text is silent |
| "The rules are proven" | They were tried. The proof is step 9 |
| "Tested on real processors, so it is right" | A processor sees harm only where a page ends or a register is lost. Six of 75 bad functions pass on an x86-64 unnoticed |
| "All attacks are refused, so the checker is safe" | They were refused before the hole was found too. A checker has to be told something false to show whether it looks |
| "An accepted function does what it should" | It does no harm. `crlf_buggy` from [Foldsmith](Outside.md) counts wrongly and is accepted |
| "The gate locks code in" | It keeps the next case clean and calls no system. Whoever wants to measure time through it can |

And the other way round, too quiet: "it is all one model, so none of it counts." The slips it found were real, and each comes with bytes that anybody can run.
