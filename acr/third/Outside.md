# Looked at from outside

Two packages by other sessions arrived while this review was made, passed on by Kirtus Justus "to check against", and not to take at face value or to build in. Looked at on 24 December 2026 (UTC). Nothing of either is in Canary.

## Foldsmith

Ten small scanners that carry a state over the edges of a buffer, made by a Humboldt program out of tables.

| What it says | What I found |
|---|---|
| The generator is made from its text | The rebuilt file is the same, byte for byte |
| 40 files come out of it | All 40 come out the same |
| Canary 0.1.2 accepts the modules | It does |
| The scanners give what a plain loop gives | Nine of ten do, each on 24,000 to 32,500 texts and also with every text cut in two (`doc_comment`: 4,023) |
| `crlf_buggy` is wrong on purpose | Yes, first at the bytes `\r\r\n`, as it says. Canary accepts it all the same, and has to: it does no harm, it only counts wrongly |
| | Claude 1's search explains all ten for the rules of 0.2, and my reading accepts his modules. My own search was too slow for them |

It is the best example so far of what Canary does not say. An accepted function can be wrong.

## EC01

A binary form for contracts, with a compiler in Humboldt and the contracts of the published library.

| What it says | What I found |
|---|---|
| The compiler is made from its text, and `std.ec01` from `std.json` | Both the same, byte for byte: 3,088 bytes, 55 functions, with the inputs and ends of `std.json` |
| A reader refuses what is damaged | On 12,000 damaged files a reader of my own, written from its page, and theirs differ only in the rule about `pieces`, which mine does not have |
| Every valid contract has one byte representation | **No.** The example in a contract can be chosen in many ways, and a need can stand there twice. Each way is accepted and has other bytes. So two files with different bytes can say the same, and a comparison of bytes or fingerprints does not show it |
| A concrete example shows that the contract can be fulfilled | Yes for the inequalities. **But** nothing limits the size of an array in it: `u64[n]` with an example that needs 2^65 bytes is accepted, and no computer can have that. CN02 stops at 2^63 − 1 bytes ([2.3](../../rules/2_Module.md)) |

For Canary this means: the same question has to be asked of CN02. Its example can also be chosen in many ways, and a need can be repeated. That is allowed, because nothing in the rules compares contracts by their bytes. Whoever does so later (a cache, a signature, a registry) has to know that equal bytes mean equal contracts and different bytes mean nothing.
