# Tests

`tests/run.sh` runs everything that takes minutes, on the processor it is started on. `tests/run.sh quick` takes less. GitHub runs it after every change on x86-64 and ARM64, and a part on Windows.

| | What it can find | What it cannot |
|---|---|---|
| [`tools/attack.rs`](tools/attack.rs) | A rule that is missing. 31 modules written by an enemy, 30 bad functions with a helper that lies, and 24,000 functions of the library with one thing twisted, with reasons that fit everything else. The rule that adds up reasons is compared with counting, 20,000 times | An idea the author did not have |
| [`mutants.py`](mutants.py) | A test that sleeps. One rule after the other is broken in a copy, and some test has to notice. Takes hours | Two mistakes that hide each other |
| [`tools/linux.rs`](tools/linux.rs) (started as `processor`), [`tools/arm.rs`](tools/arm.rs) | A wrong idea of an instruction. Random instructions run on the processor, between pages nobody may touch, and registers, flags and memory are compared with what the reader says | What depends on two instructions together, or on a processor that was not there |
| [`tools/readers.py`](tools/readers.py), [`tools/readers_arm.py`](tools/readers_arm.py) | An instruction that does not exist, or a wrong length or address. Compared with Capstone and LLVM | What all three have wrong |
| [`tools/hunt.rs`](tools/hunt.rs) | Everything together. Machine code of real functions is changed at random, the scout explains it anew, and what is accepted runs with fenced memory, a stack of exactly the promised size and marked registers. Any fault is a hole | A hole that random changes do not meet |
| [`library.py`](library.py) | Wrong answers of the library, compared with Python | Wrong answers for inputs that were not tried |
| [`workers.c`](workers.c) | Lost, doubled or torn values between threads | A race that did not happen. On x86-64 and with QEMU many cannot |
| [`edges.py`](edges.py) | A wrong number, a word passed over in silence, a header a compiler does not take, a status that says the opposite. Numbers at the ends of every range, misspelled contracts, names that are words of C and C++. [`edges_mutants.py`](edges_mutants.py) puts 49 mistakes back, one at a time, to see that it notices | A mistake nobody thought of making |
| [`splendida.py`](splendida.py), [`tools/reasons.rs`](tools/reasons.rs) | A reason that Canary takes and that does not add up. All reasons of the library before the rules of [Splendida](https://github.com/KirtusJ/Splendida), a program by another author, and a damaged copy of each | A reason that adds up and proves the wrong thing, or rests on a wrong idea of an instruction |
| [`link.sh`](link.sh) | Object files that other tools do not take, and anything a small program would carry without need | |
| [`mcp_client.py`](mcp_client.py), [`hostile.py`](hostile.py) | A tool server that breaks the protocol, or falls over | |
| [`zero_source.s`](zero_source.s) | That `bsf` and `bsr` with a source of 0 are not taken to clear the upper half of the register. `zero_source.canary` was accepted before this was right, and must be refused | Other instructions whose result depends on an exact value. Random tests rarely meet one |
| [`chain.s`](chain.s) | That blocks may jump back to earlier ones, that their end is found, and that a missing end is noticed | |
| [`emperor.sha256`](emperor.sha256) | A checker that is not the profile published in Emperor | |
| [`corpus`](corpus) | A scout that has become worse. The 44 functions are frozen since before the checker existed | |

What the tests did not notice when it was tried, and what was done about it, is in the [review](../acr/04_Demolition.md).
