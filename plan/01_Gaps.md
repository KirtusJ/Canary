# Gaps of 0.1

*This page is being completed: the list of repairs follows with the repairs themselves.*

The reviews of commit `3f63615` found holes. What matters for the plan is not the single hole but the class it belongs to, and the rule that makes the class impossible.

| Class | Examples in 0.1 | Rule in 0.2 |
|---|---|---|
| Bytes changed after they were checked | a jump of two bytes was accepted as a call, and the loader wrote four bytes of distance over what stood behind it | no checked byte is changed, by nobody |
| Something declared that nobody compares with the truth | processor features of called functions, a list of calls that were no calls, how deep a stack an outside function uses and whether it ends | the checker works it out and reports it. The file does not say it |
| A rule that is right for the model and wrong for the processor | a bit search with a source of 0 leaves the register as it was. The checker believed the upper half was cleared (found by Claude 2) | every row of the table is compared with real processors at its edges: 0, 1, the largest value, leftovers in the upper half |
| Numbers that wrap | the loader calculated a contract's needs in 128 bits without looking, and a function ran outside its contract | one exact way to calculate, used by checker and gate alike |
| A second meaning for the same bytes | a yes-or-no byte of 2 was read as no | one way to write each thing, everything else refused |
| A place nobody thought about | a landing in the middle of a jump stopped the checker with a crash | the checker is itself checked code: it cannot read outside, and it ends |
| A sentence where a rule is needed | "c is a power of two", "the time does not depend on secrets", "no two callers get the same" | what cannot be checked is not promised, or is bounded by the manifest |
