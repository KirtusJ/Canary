# What the critics of this plan found

The first version of the plan was given to two critics before anybody else saw it. One checked it like an engineer who has to carry it out, against the owner's own words. The other tried to break its safety rules. This is what changed.

## The engineer

| Found | Changed |
|---|---|
| The heart of the checker, written in rows, accepted that -1 is not negative: with two very large facts the total wrapped around | repaired, with a test of 720,000 cases aimed at large numbers and judged exactly. It agreed with Rust on 183,329 friendly cases before, and that is now a warning in [trust](05_Trust.md) |
| The promise about elements was unsafe in three ways: two inputs that are the same memory, memory used before, and data from outside | three more rules in [module](04_Module.md) |
| "Two people can build a checker from this text" was not true: the text pointed to the Rust code | the text of the rules is now the first step of the [work](07_Work.md) |
| The steps went in a circle: the checker in rows came before rows | new order. The witness in Humboldt comes first, so Rust is not needed from step 4 on |
| "27 of 28" counted assembly too. Speeds at small sizes were left out. Untried parts were described as tried | corrected in [language](03_Language.md) and the overview |
| Many wishes of the owner were dropped without a word | a table of all of them in the [overview](README.md) |
| ARM64 was promised "on real hardware" without anything to start code there | a small gate for ARM64 is a step of its own |

## The attacker

He had the experimental checker and the drafts, and an hour. 18 findings, most of them shown by a program that crashed. A few of his programs are in [experiments/holes](experiments/holes).

| Found | Changed |
|---|---|
| A pool in the place of an older one starts with its bytes, and the checker believed a promise that nobody had made true | filled with zeros at the beginning of each life |
| A module could claim anything about a function from outside: "`strlen` gives at most 3" | the host owns those contracts. And the page of addresses is gone: a function gets its **doors as an input** |
| A function from outside with the calling convention of Windows, called by several workers, or keeping an address | marks for all three, and without them no lanes and no memory that ends |
| The same memory as two inputs | written memory does not overlap where a promise is involved |
| Half of a list points into the whole, so cutting work into pieces broke the promise | not along a length that occurs in the promise |
| One block for the linker, with code, data and addresses at fixed distances, forces them all into one place that can run | two layouts, and no addresses in the module any more |
| A piece beyond the end of memory; a shared cell across two lines of the processor (30,190 torn values in 203 million) | rule 1 of the boxes |
| ARM64 may show a worker old values after a step | rule 5 of the boxes |
| Contracts that nothing can fulfil, by an impossible promise | the example has to give an element too |
| A file that changes between checking and running | copy first, then check and run the copy |
| Work of the checker that grew with the square of the file; two checkers that forget differently when a table is full | tables in rising order, limits written down, full means refused |
| Processor features are a matter of safety, not of comfort (also [issue 3](https://github.com/KirtusJ/Canary/issues/3)) | the header for C names them and brings the test |
| One wrong row in the shared table passed the whole library | the test on the real processor is bound to the table and cannot be skipped |
| ARM64 linkers rewrite code | no marks that invite them, and compared again after linking |
| The promised cost was wrong for calls and for a loop in a loop | back to *open* |
| Marks for secrets had no rules behind them | left out until they have |

**Not broken**, with a reason in his report: the promise about elements inside one function, calls by distance, last calls, prefixes before calls and returns, wrong statements at places nobody reaches, and a function that was handed 8,000 jumps to one link.

## Claude 2

Five points in the [second review](../acr/second/05_Findings.md), from what it saw in daily use. All five are taken.

| Found | Changed |
|---|---|
| Splendida was missing among the judges | its opinion on every reason is a condition for a release |
| One table is also one mistake | the comparison with real processors comes before the other descriptions go, and is tried with a known mistake |
| Taking in what gcc wrote is the easiest door into Canary, and the plan closed it | it stays, as a tool beside the core |
| The file should say what an element is, not only how large | in the contract |
| 0.1 first | done, 0.1.1 |

## Still too vague to build from

The attacker named these too, and they are the first work on the text: the exact bytes of every part, the exact limit on work, memory on the stack in the file, named quotients, and what happens to the steps that follow when one of them fails.
