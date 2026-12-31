# Experiments

Made to answer questions of the plan, on 24 December 2026, on an Intel Xeon with two cores and with QEMU for ARM64. None of this is part of Canary.

| Folder | Question | Result |
|---|---|---|
| [rows](rows) | Can one text give accepted machine code for two processors, translated row by row in Humboldt? | `rows.txt` is the translator, 510 lines. `lib.txt`: six functions, both processors accepted. `core.txt`: the heart of the checker, both accepted. Its first version had a hole, see [critics](../08_Critics.md); this is the repaired one: 720,000 cases aimed at large numbers, 0 false ones accepted. It refuses 14 of 33,162 true ones from the library, because it takes factors below 2^30 only. `list.txt`: four functions on linked places, judged by the checker of 0.1 with `below.patch`: three accepted, and `wrong` refused as it should be. `kinds.txt`: every kind of row for whole numbers, 300,000 rounds against C on both processors, 0 wrong |
| [sha](sha) | Does the form carry something heavy? | SHA-256, one block, 276 lines, 13 numbers held at once. Right on x86-64 and on ARM64 in an emulator. 268 ns a block, the best of gcc and clang 234. The scout of 0.1 found no reasons for it, even with a hint, so these bytes are measured and not accepted |
| [boxes](boxes) | Do three rules about boxes keep memory and workers apart? | 200,000 random plans, 53,160 safe, 0 judged differently by a simulation of every byte. Two bent rules were noticed (252 and 1,836 differences in 50,000) |
| [table](table) | Can one table say what instructions are? | See [layers](../02_Layers.md). `x86.txt` and `arm.txt` are the rows, `means.txt` the steps, `length.txt` a reader in Humboldt |
| [humboldt](humboldt) | Can Humboldt read, add up, assemble, judge, and call checked functions? | `decode`, `walk`: every instruction of the library, and 2.4 million random lines like the Rust reader. `holds`, `cases`: 816,303 sums like Rust. `asm`: 241 texts byte for byte like GNU `as`. `runner`: 900 cases in 200 ms. `gate.patch`: six checked functions as a power |
| [trial](trial) | What do models write best? | Seven tasks. `PAGE.md` is the whole language. Right at the first attempt: Haiku 5.5 7 of 7 in rows and 7 of 7 in assembly, Sonnet 5.6 6 of 7 and 7 of 7. Before one missing sentence was added to the page for assembly, both failed at first and needed up to five attempts |
| [library](library) [foldsmith](foldsmith) | Does the scout explain machine code it was not made for? | 22 of 44 functions of the published library, from bytes and contracts alone, and all ten of Foldsmith's scanners. The other 22 are its work list |
| [tern](tern) | Can a contract say exactly what a small function does? | Yes, with two sums. Tern's eleven bytes are accepted, and both of its one-byte mistakes, which 0.1 accepted with the contract `result <= 1`, are refused. It is also the yardstick for how much outside machinery is left |
| [holes](holes) | What did the attacker break? | Some of his programs, as he left them. They need his folder to run and are here to be read |
| [judges](judges) | | C, Rust and shell that measured and compared. They judged and are no part of anything. `below.patch` is the rule for largest elements, tried in the Rust checker of 0.1. `big.py` and `hbig.c` judge the heart of the checker with exact numbers. This folder is not merged into `main` |

To repeat the first: `humboldt run rows/rows.txt rows/lib.txt =1 --allow log` gives the machine code for x86-64, `=2` for ARM64, `=3` the contracts for the checker of 0.1.

## Read with care

- The checker of 0.1 judged rows. If it has a hole, so do these results.
- The tasks of the trial were small, two or three loops at most. It says nothing about programs of a thousand rows.
- Speeds were measured while other work ran on the same machine. Factors below 1.2 mean nothing.
- 1,128 cases with factors above 2^30 were left out when the heart was compared with Rust.
- The rows for vectors in the table were made from the reader they were compared with.
