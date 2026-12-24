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
