# The published library before the new checker

`lib.py` takes the machine code of 0.1's library (x86-64, mostly made by a C compiler) and the contracts as text, from [EC01](#ec01), and gives both to `canary make`. Nothing else: no links, no hints, no reasons. [`results.txt`](results.txt) has a line for each function.

22 of 44 are accepted. 11 more were left out because they use constant tables or call others, which a body given as bytes cannot say yet.

The other 22 are the work list for the scout. No refusal is known to be a mistake of the checker, and none was looked at closely enough to say so of each. What it looks like from the messages, not yet looked into:

| | |
|---|---|
| `rep movs`, `rep stos` and others are not in the list | `move`, `set`, `sha256_end`, `range_i32` |
| blocks of 32 to 128 bytes for each turn, with the place counted from the end or in two registers | `find_u8`, `compare`, `count_u8`, `sum_f64`, `dot_f64`, `dot_f32`, `utf8`, `links` |
| a value in memory that must be below something, passed through the stack or another register | `find_text`, `layers`, `reach`, `map_drop`, `map_put`, `map_find`, `sort_u32`, `sort_u64` |
| too long for a search over the whole function | `json` |

## EC01

EC01 is a binary contract format that another session made on 24 December 2026 and that Kirtus Justus passed on to check against. It has much of the same: numbers in seven bits with one shortest form, sums with rising names and no zero, a concrete example in place of a solver, a text for heads without JSON, and `about` texts outside of what is judged. Its specification names CN01 and CN02 as sources for some of that, so this is agreement and not independent confirmation.

Taken from it: a module now keeps the names of the inputs (2.5), so that a listing and a C header speak as the author did. Not taken: a format of its own beside the module. Here a contract is part of the module, and the text of a head is the only other form.

A second package on the same day adds EV01, a form for the arguments and results of a call, and numbers of up to 100 bits in heads. Looked at, not judged closely. Two points for the work here:

- When `canary` learns to run functions, arguments need a form that loses nothing: all 64 bits of a number, and fractions bit by bit, with infinity and what is no number. Lists in JSON do not give that.
- The rules allow numbers up to 2^126, but `head` reads only 64 bits. A contract with a larger one cannot be written as text yet.

Its three Humboldt programs and Foldsmith's compile under Humboldt 0.5 to the bytes their authors have, though 0.5 is stricter.

## Foldsmith

[Ten small scanners](../foldsmith/scanners.txt) from the same source, made by a Humboldt program: they count line ends, words, brackets and the like without a branch, and carry a state over the edges of a buffer. All ten are accepted at the first attempt from their bytes and contracts. Together with the reasons they take 3,007 bytes, against 17,582 in version 0.1. One of them, `crlf_buggy`, loses a line end on purpose. Canary accepts it, and should: memory is safe and it ends. That it counts wrongly is something only Splendida's comparison of its table of states can say, or a contract that says more than these do.
