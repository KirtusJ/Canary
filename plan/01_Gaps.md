# Gaps of 0.1

Four reviews and our own repairs found 47 points in version 0.1, and nine more that nobody had named. The [list](../acr/07_Reviews.md) is on `main`, with what is repaired in 0.1.1 and what stays open. The [second review](../acr/second/README.md) adds what went wrong in ordinary use.

For the plan the single hole matters less than the class it belongs to, and the rule that makes the class impossible.

| Class | In 0.1 | Rule for 0.2 |
|---|---|---|
| **Bytes change after the check** | a jump of two bytes was accepted as a call, and the loader wrote four bytes of distance over what stood behind it. A call in a shared library went to another function of the same name | no checked byte is changed. A call goes to a place, never to a name |
| **Declared, and never compared with the truth** | features of called functions, stack and ending of outside functions, promises about a result that is no number | the checker works it out and says so. What it cannot work out is a door with a contract, and visible |
| **A rule that is right for the model and wrong for the processor** | a bit search with a source of 0 leaves the register as it was. The checker believed that its upper half was cleared | every row of the table is compared with real processors, first of all at its edges |
| **Two ways to calculate** | the loader worked out a contract's needs with numbers that wrap, the checker with exact ones | one exact way, for all |
| **Two meanings for the same bytes** | a yes-or-no byte of 2 was read as no, a broken answer as none | absent, right and broken are three things, and broken is always refused |
| **The file decides how much work there is** | 28 seconds for 3.7 MB. A long chain of calls ended the program | the work is counted, tables have a fixed size, nothing calls itself |
| **A place nobody thought about** | a jump into the middle of a jump stopped the checker with a crash | the checker is itself checked code: it cannot read outside, and it ends |
| **A number in too small a field** | object files with more parts than their count can say | does not fit means refused |
| **A sentence where a rule is needed** | "c is a power of two", "no two callers get the same", "for secrets" | what cannot be checked is not promised, or its size is fixed in the manifest |
| **Lost at a border** | features, stack and kinds of elements are not in the C header | the header is made from the checked module and says all of it |
| **The safety net was never tested** | the clock that stops endless functions could itself hang the program | every tripwire is set off once on purpose |
| **Words nobody knows are passed over** | `"need"` for `"needs"` was silently ignored | a head that is not understood is refused, with the place |

## What was missing, apart from holes

- **A form to write in.** Without gcc or clang there was hardly a way in.
- **Programs.** There were functions, and nothing for memory that lives for a while, steps, or a border to the outside.
- **Anything with links.** Only arrays, with a comparison at every step.
- **Independence.** 414 KB of Rust, 88 KB of C, 54 KB of Python, 12 KB of shell, and JSON as the contract.
- **A foundation in Emperor.** The checker was copied there, and did not stand on anything there.
