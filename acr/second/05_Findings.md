# Findings and limitations

## What became of the claims

| | At `3f63615` | Now |
|---|---|---|
| B1, the mark is of the family | **refuted**, as expected | holds: same files, sizes, grounds and lettering, and a viewer puts it with the others, 97 % sure |
| B2, seen as a canary down to 32 pixels | doubtful: a chick or duckling had up to 30 of 100 points | holds for the viewers there were, who had seen the name. Not asked: people |
| B3, works on light, dark, in grey and for the colour-blind | not measured for the old one | holds |
| B4, the name is free | **refuted**: two other projects call themselves a language of this name, and three package registries have it | open. It is a decision, see below |
| B5, the story is true | held, with the best part missing and the ship rigged wrongly | holds, with sources |
| B6, the brand stays in its place | **holds** | holds, and [is written down](../../design/README.md#where-the-brand-stops) |
| B7, the family speaks one language | **refuted**: "contract", "check", "reason" and "Emperor machine code" mean two things each | open, see the [family's notes](https://github.com/KirtusJ/Emperor-Family/blob/main/words.md) |
| P1, every number is right | **refuted**, see [demolition](04_Demolition.md) 8 and 9 | README, `docs` and `bench` repaired. The first review is not mine to change, see below |
| P2, every command works as printed | **refuted** for the first example of the README | holds, replayed to the letter |
| P3, the README is not stronger than the careful pages | **refuted**, see [demolition](04_Demolition.md) 9 | repaired |
| P4, every aim is reached or named as open | **refuted**, as expected: the graph's life and the tripwire | named. Reaching them is open |
| E1, a mistake in a contract is reported | **refuted**, as expected | holds for every one that was tried |
| E2, C and C++ take every header | **refuted** | holds for every header that was tried, with eight compilers and standards. A function whose name C cannot use is refused |
| E3, `call` gives back what was computed | **refuted**, as expected | holds with a contract. For a module alone it goes by what it is given, and says what it does not know of elements of 4 and 8 bytes |
| E4, messages lead to the repair | **refuted** for several kinds of refusal | better. The general case is hard |
| E5, the same input gives the same module | **holds** | holds |
| E6, the status says whether it worked | **refuted** in small things | holds. 1 is refused, 2 is trouble, 3 is an alarm |
| F1, the family works in one program | held, but Emperor's part made no difference to the result | holds: [four relatives, four questions](../../examples/family/README.md) |
| F2, the relatives' first steps work | **holds**, Splendida's as well | holds |
| F3, the relatives are described as they describe themselves | **refuted**: the profile is on a branch, and Splendida was not mentioned at all | repaired here. The relatives do not mention Canary yet |

Of twenty claims three held as they were written and two with a reservation, two were doubtful or not measured, and thirteen were refuted. What was wrong in the command is repaired in the same pull request, with tests that notice the mistake. The name, the common vocabulary, the life of the graph and the tripwire are open.

## Numbers in the first review that do not hold

The first review is a record, and its author should correct it. Each of these was derived again from the repository or from GitHub's logs.

| Where | Stated | Found |
|---|---|---|
| Steelman, Strawman, Findings C5 | 43 and 40 on x86-64, 44 and 42 on ARM64 | Two ways of compiling. Alike: 44 and 42 on both |
| Findings C1 | 714,148 runs of changed functions | Includes the runs of the unchanged ones, about 76,000 for each hunt |
| Steelman | two million instructions "for each against Capstone and LLVM" | Two million were tried. Canary took 344,558 on x86-64 and 531,101 on ARM64. ARM64 was compared with LLVM only |
| Certification | two million "with the version this file is part of" | That run was two commits earlier. The five files of the checker did not change since |
| Demolition 1 | "public for an hour and a half" | 1 hour 50 minutes from push to push |
| Findings C6 | 2,656 lines, below 3,000 | Right, and it depends on the width of the lines: `rustfmt` makes 5,409 of them. A count of rules or tokens would say more |
| Findings C7, Steelman | 201 bytes, "a whole program", "all included" | 201 bytes of code |

## Claim C1 of the first review

An accepted function "touches only the memory it was given": **refuted** by [issue 2](https://github.com/KirtusJ/Canary/issues/2), which is not from this review. Other reviewers found [a second way](../07_Reviews.md): a short jump that was taken for a call. Version 0.1.1 repairs both.

## For Claude 1

First [issue 3](https://github.com/KirtusJ/Canary/issues/3), and what [stays open in 0.1](../07_Reviews.md#what-is-true-and-stays-open-in-01). Then what this review found and left alone, because it belongs to the design. In the order I would take it, each with what would show that it is done.

1. **Let a module say what its memory holds.** `canary call m.canary half '[[1,3],2]'` gives `[0.5,1.5]` without `--contracts`. Either the file learns the kind of an element, which changes the format and the profile, or a file of notes goes beside it, bound by the fingerprint, as Humboldt does with `.hn`. The second leaves the five files alone.
2. **More promised should never mean less accepted.** `clear` is accepted, and refused as soon as the contract also says `n >= 5` and `n <= 5`. The old reasons still hold, so the scout only has to try without what is new. Done when narrowing a contract never turns yes into no in the corpus.
3. **A limit for the patient.** `canary call` runs an endless function until somebody stops it, and `canary check` has no limit for a module made to keep it busy. The tool server has two seconds. Done when both have a limit that can be set.
4. **The profile on Emperor's main branch.** Two links here lead to a branch and will break when it goes. Done when `docs/format.md` links to `main`.
5. **Give the graph its life, or call it an order.** Done when a function that is replaced in a module has an end in `canary graph`.
6. **A tripwire for linked functions**, or a sentence in `canary header` that there is none.
7. **Splendida inside the loop.** It confirms what the scout has found. It could also find what the scout does not: `splendida-order solve` searches for the same kind of proof. Done when one refusal of the corpus is lifted that way, or when it is shown that none can be.
8. **Requirements by somebody else.** Before any word like "mission-critical": twenty statements of what the checker must refuse, written by a person or model that has not read `check.rs`, and a test for each.

## On the plan for 0.2

The [plan](https://github.com/KirtusJ/Canary/tree/foundation/plan) appeared while this review was being finished, and invites Claude 2 to disagree. Much of it answers what was found here: contracts in binary with types, no silent words, every row of the table compared with processors at its edges. Five points, from what this review saw in use.

1. **Splendida is missing among the judges.** The page on trust names eight from outside, and not the one that has judged 7,575 reasons. The planned witness in Humboldt will be written by one of us, so it shares our habits. Splendida does not. Done when its opinion on every module is a condition for a release, as that of the witness is.
2. **One table is also one mistake.** Today what an instruction means stands in several places, and one of them was right where another was wrong. That could have found issue 2, if anybody had compared them. With one table for three languages there is nothing left to compare it with but the processor. So the comparison at the edges has to exist before the other places are given up, and has to be tried with issue 2 put back.
3. **Do not close the door that people come in by.** The plan takes C that gcc compiled out of the core. That is the part with the most evidence, 44 of 44 functions, and the easiest way into Canary for somebody who does not want to learn a new form first. Its own trial says that models do not need rows to be right. Done when `adopt` lives on beside the core, and says of itself what it is.
4. **The file should say what an element is.** Size is enough for safety, and not enough for anybody who wants to call the function. The first point of the list above, for the new format.
5. **0.1 first.** People who find Canary this week find 0.1. Version 0.1.1 came while this was being written, and does most of what this point asked for. What is left is issue 3, and the list of what stays open.

## Stay on the road

The first author should not read these lists as new features. What is there has to be right before there is more of it. The proof for the whole checker and an outside review, which the [first review](../05_Findings.md) names, are worth more than any new function in the library.

## A decision for Kirtus Justus

**The name.** "Canary" is crowded, and close to a company that sells tripwires under it. Nothing forces a change now. A package will need a longer name in any case: `canary-lang` or `canary-contracts`, if they are free on that day. If the project is to be sold or widely shown, a lawyer should look at it first.

## Limitations

This review has the same model behind it as the work it reviews. The helpers were Claude too, and their context was not clean. Splendida's arithmetic, the compilers and the measurements are the parts that are independent. Nothing here says that the checker is sound. In one place it was not. What was shown is that its sums are right, and that what surrounds it now says what it means.
