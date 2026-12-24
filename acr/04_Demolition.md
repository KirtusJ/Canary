# Proposed demolition

What was tried to break Canary, and what broke. "Broken" means: it was wrong, in a version that somebody could have used or in one I believed in. All of it is repaired.

## What broke

**1. A list could change checked code.** A module names the places of its calls, because the loader fills in their distances. The checker looked up each call in that list. It did not ask whether each place in the list *was* a call. An enemy could name a place inside `mov eax, 1`, and the loader would have written a distance over four bytes that had been checked. This refuted claim C2, in the version that was public for an hour and a half on 23 December 2026. No test had found it, and no random change could. It was found by reading my own rules with one question in mind: what else can the file say? Now every place in the list has to be one where the checker met a call. Two smaller holes of the same kind were closed with it: a part of the stack lent as memory could lie deeper than the function said it goes, and instructions other than additions could have moved the stack pointer unseen.

**2. The tests slept.** To find out whether the tests would notice a mistake, one rule after the other is broken in a copy. When this was first done, 8 of 17 broken rules were not noticed. Among them was the rule that an address must not be *below* its memory. The checker was right. The tests could not have told. New attacks were built from that: functions of the library with one thing twisted and reasons for everything else, helpers that lie, reasons compared with counting. In the next round 6 of 55 were still missed, and after three more attacks none.

**3. A test of the processor that could not see.** Earlier I had made a real mistake while changing the reader: every `setcc` was taken for "greater". Random instructions ran on the processor, and all was well. The test did not know the flags at the start, so it never compared a condition, and it left out jumps. The same test also never looked at *what* had been stored in memory, only where. Both are repaired, and it found the planted mistake 204 times.

**4. Wrong and safe.** A faster `canary_same` for AVX2 compared the first and the last eight bytes for lengths from 9 to 31. For 17 to 31 it forgot the middle. The checker accepted it, as it should. The comparison with Python found it. The wrong version stood in the public repository for 18 minutes.

**5. Windows.** Five functions of the library used the 128 bytes below the stack pointer. On Linux that is allowed. Windows says nothing about them, so it may overwrite them. The functions had run under Wine without any trouble. Now object files for Windows are checked a second time without those bytes, and the library does not use them anywhere.

**6. Bits nobody should set.** `cmppd` with a comparison number above 7, and `ins` and `dup` on ARM64 with leftover bits. Processors ignore them, the manuals reserve them. Unicorn and LLVM objected. Now they are refused.

**7. The tool server broke the protocol.** It put line breaks into messages that have to be one line. My own test client did not mind. The official client did, on the first try.

**8. A check of processor features in the wrong order.** The loader and the reader for ARM64 numbered the features differently. A function could have started on a processor without its instructions. Found by reading, before it ran anywhere.

## What broke and did no harm

These are mistakes in the parts that nobody has to trust. The checker refused what came out of them, and that is what it is for.

- The search for bounds overflowed at the smallest number of 128 bits and gave a wrong bound.
- The scout mixed up two landings when code runs from one into the next, and offered a fact that did not hold there.
- My own aligned copy wrote behind the end for lengths of 129 to 159 bytes.

## What held

| Attack | Result |
|---|---|
| Machine code changed at random: 43,800 versions of real functions, of which 6,692 were accepted again. Those shown to end ran, 714,148 runs in all on x86-64 and ARM64 | no access outside, no lost register, no stack deeper than promised |
| 24,137 functions with one thing twisted: a shorter array, less stack, a fact far too strong, a value one off, no feature, a number that does not fall | all refused |
| Every byte of 30 modules replaced by every other value, with a new fingerprint | no crash, and no file that reads as a module and would be written differently |
| Every bit of a module turned over | refused |
| Every byte of the code of a function replaced by every other value, in Unicorn: 2,565 still accepted, 17,955 runs | all inside |
| The proof in Lean with one of 16 rules taken out | refused every time |
| Deeply nested, huge, empty and wrong messages, and 3,000 damaged object files | no crash |
| Threads: pool, ring, queue and lock with exact counts, on x86-64, ARM64 and Windows | nothing lost, doubled or torn |

## What was not tried

- An attack by somebody else.
- A module made to keep the checker busy for hours. There is no limit in `canary check`.
- Processors other than those of one virtual machine and of GitHub's runners. No 32-bit ARM, no big-endian.
- A comparison of the Lean rules with the Rust program by machine.
