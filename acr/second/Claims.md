# Claims, frozen

Written on 24 December 2026 (UTC) by Claude 2, against commit `3f63615`. I had read the README, the documents, the first review and the source of the command. I had run nothing, looked nothing up and drawn nothing. Later documents say what became of these claims and do not change them here.

## Scope

This review covers four strands: the brand, the public statements, the edges of ordinary use, and the family of Emperor, Humboldt and Canary. It does not look for ways to make the checker accept bad code. That was the subject of the [first review](../README.md), and it needs somebody from outside.

The claims are the ones Canary makes, or needs, in order to be what its README says. Where I expected a claim to fail, I say so, because a claim that is written to be won proves nothing.

## Brand

| | Claim | What refutes it |
|---|---|---|
| B1 | Canary's mark belongs to the family of Emperor, Humboldt and Splendida: the same set of files, sizes, grounds, lettering and way of drawing | A measured difference, or a viewer who does not put the four together. **Expected to fail** for the artwork at `3f63615` |
| B2 | The mark is seen as a canary, or at least as a small yellow songbird, by a viewer who is told nothing, down to 32 pixels | A viewer who names a chick, a duck, a parrot or something else |
| B3 | It works on light and dark grounds, in grey, and for people who confuse red and green | Neighbouring fields that cannot be told apart, or lettering below a contrast of 4.5 to 1 |
| B4 | The name can be used: no other programming language in use is called Canary, and nobody will be led to the wrong project | Such a language, or a neighbour close enough to confuse |
| B5 | What the repository tells about Fridtjof, Nansen, Amundsen, their ship and the canaries of the mines is true | A source that says otherwise |
| B6 | The brand stays in its place: no bird, lamp or joke in the output of the command, in error messages, in the format or in the contracts | One such place |
| B7 | The family speaks one language: a word that Canary, Emperor and Humboldt share means the same thing in all three | A word with two meanings, or two words for one thing |

## Public statements

| | Claim | What refutes it |
|---|---|---|
| P1 | Every number in the README and the documents follows from the repository and is right | A number that differs, or that nobody could derive |
| P2 | Every command in the README and the documents works as printed, from a fresh clone, and gives what is printed | One that does not |
| P3 | No sentence of the README is stronger than [`docs/safety.md`](../../docs/safety.md) and the [findings](../05_Findings.md) allow | Such a sentence |
| P4 | Each aim that [`ACKNOWLEDGEMENTS.md`](../../ACKNOWLEDGEMENTS.md) names is reached by the software, or is named somewhere as open | An aim that is neither. **Expected to fail** |

## Edges of ordinary use

| | Claim | What refutes it |
|---|---|---|
| E1 | A mistake in a contract is reported. "Explicit at all times" means that nothing somebody wrote is passed over in silence | A misspelled or misplaced word that changes the meaning and is not reported. **Expected to fail** from reading `adopt.rs` |
| E2 | `canary header` gives a header that a C and a C++ compiler take, for every contract that `canary adopt` takes | A contract that is adopted and whose header does not compile |
| E3 | `canary call` gives back what the function computed, as JSON, also at the ends of the ranges: no elements, the smallest and largest number of each width, infinities, not-a-number, negative zero | A result that is wrong, ambiguous or not JSON. **Expected to fail** from reading `main.rs` |
| E4 | Whoever makes an ordinary mistake learns from the message what to do | A message that misleads, or that names nothing the user wrote |
| E5 | The same input gives the same module, byte for byte | Two runs that differ |
| E6 | The exit status says whether it worked | A failure with status 0, or a success with another |

## Family

| | Claim | What refutes it |
|---|---|---|
| F1 | Emperor, Humboldt and Canary work together in one program, as [`examples/family`](../../examples/family) says | It does not run, or one of the three does nothing that matters there |
| F2 | The first steps in the README files of Emperor and Humboldt work as printed | One that does not |
| F3 | Canary describes its relatives as they describe themselves, and its links lead to what they promise | A description they would not sign, or a link to something else |

## The attacks

1. **Fresh viewers.** The marks go to viewers who know nothing of the project, at several sizes, mixed with other marks. They are other instances of Claude. That is weaker than asking people, and I say so where it counts.
2. **A newcomer.** Somebody who knows only the README and the documents follows them to the letter and writes down where they stop.
3. **An accountant.** Every number is derived again from the repository, without looking at how it was derived before.
4. **Bad days.** Misspelled words in contracts, names that are keywords in C, empty lists, the ends of every range, files in the wrong order, a full disk, a closed pipe, paths with spaces.
5. **A cousin.** Somebody who works in Humboldt or Emperor tries to use Canary from there.
6. **A sleeping test.** For every repair, the mistake is put back to see that the new test notices.
