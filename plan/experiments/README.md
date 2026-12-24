# Experiments

Made to answer questions of the plan, on 24 December 2026, on an Intel Xeon with two cores and with QEMU for ARM64. None of this is part of Canary.

| Folder | Question | Result |
|---|---|---|
| [rows](rows) | Can one text give accepted machine code for two processors, translated row by row in Humboldt? | `rows.txt` is the translator, 500 lines. `lib.txt`: six functions, both processors accepted. `core.txt`: the heart of the checker, both accepted. `list.txt`: four functions on linked places, three accepted, and `wrong` refused as it should be. `kinds.txt`: every kind of row, 300,000 rounds against C on both processors, 0 wrong |
| [boxes](boxes) | Do three rules about boxes keep memory and workers apart? | 200,000 random plans, 53,160 safe, 0 judged differently by a simulation of every byte. Two bent rules were noticed (252 and 1,836 differences in 50,000) |
| [table](table) | Can one table say what instructions are? | See [layers](../02_Layers.md). `x86.txt` and `arm.txt` are the rows, `means.txt` the steps, `length.txt` a reader in Humboldt |
| [humboldt](humboldt) | Can Humboldt read, add up, assemble, judge, and call checked functions? | `decode`, `walk`: every instruction of the library, and 2.4 million random lines like the Rust reader. `holds`, `cases`: 816,303 sums like Rust. `asm`: 241 texts byte for byte like GNU `as`. `runner`: 900 cases in 200 ms. `gate.patch`: six checked functions as a power |
| [trial](trial) | What do models write best? | Seven tasks. `PAGE.md` is the whole language. Right at the first attempt: Haiku 5.5 7 of 7 in rows and 7 of 7 in assembly, Sonnet 5.6 6 of 7 and 7 of 7. Before one missing sentence was added to the page for assembly, both failed at first and needed up to five attempts |
| [judges](judges) | | C, Rust and shell that measured and compared. They judged and are no part of anything. `below.patch` is the rule for largest elements, tried in the Rust checker of 0.1 |

To repeat the first: `humboldt run rows/rows.txt rows/lib.txt =1 --allow log` gives the machine code for x86-64, `=2` for ARM64, `=3` the contracts for the checker of 0.1.

## Read with care

- The checker of 0.1 judged rows. If it has a hole, so do these results.
- The tasks of the trial were small, two or three loops at most. It says nothing about programs of a thousand rows.
- Speeds were measured while other work ran on the same machine. Factors below 1.2 mean nothing.
- The rows for vectors in the table were made from the reader they were compared with.
