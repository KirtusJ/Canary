# A small gate for ARM64

2,096 bytes that run machine code nobody trusts and say what became of it. It answers one question: what does a real ARM64 processor do with these bytes and these registers? Step 2c of [the work](../../plan/07_Work.md). Only for testing. The gate that will load Canary's programs is a different one.

```
humboldt run build.txt gate.s --output gate                     the gate, from its text
humboldt run test.txt gate =real --output cases                 on any computer with x86-64
./gate < cases > answers                                        on ARM64 with Linux, or: qemu-aarch64 gate
humboldt run test.txt gate =real answers                        what was wrong. With an emulator write =emulated both times
```

| | |
|---|---|
| `gate.s` | the gate, in the spelling of GNU `as` |
| `as.txt` | an assembler in Humboldt for the 45 instructions it uses |
| `gate.txt` `build.txt` | put a head in front, so that Linux starts it |
| `case.txt` | what goes in and what comes out, for programs that use it |
| `test.txt` | what it can do and what it must not do |
| `broken.txt` | gates with one mistake each, 22 so far. The test has to notice every one |
| `edges.txt` | every instruction in the [list of the rules](../../rules/arm64.txt), at its edges |
| `judge.py` | from outside: LLVM and GNU make the same bytes from `gate.s` |

GitHub runs all of it on [a real processor](../../.github/workflows/gate.yml) whenever something here changes. Nothing is installed there: the gate is one file and needs only Linux.

## What goes in

Numbers have their lowest byte first. The input is a row of parts, each for one piece of code:

| Bytes | |
|---|---|
| 4 | how long the code is, a multiple of 4, at most 65,532 |
| 4 | how many cases follow, at least 1 |
| 4 | milliseconds for each case, at most 10,000 |
| 4 | how many pieces of memory a case has, at most 4 |
| 4 | how many bytes of each are used, a multiple of 16, at most 4,096 |
| 4 | bit k: piece k may be written. Bit k + 4: its bytes stand at its beginning and not at its end |
| 8 | 0 |
| | the code. It will stand at `0x1000000000`, and behind it only stops (`brk`) |

Then the cases:

| Bytes | |
|---|---|
| 272 | x0 to x30, the stack pointer, where to begin, counted in bytes from the first of the code, and the flags N Z C V in bits 31 to 28 |
| 512 | v0 to v31 |
| 16 | fpsr and fpcr, 4 bytes each, and 8 that count for nothing |
| | the used bytes of each piece |

Piece k has 64 KB and begins at `0x2000080000 + k · 0x100000`. Around it is nothing. If its bytes stand at its end, reading one byte too far is a fault. All its other bytes are `55`.

A case ends with a signal. The simplest end is `ret` with `0x100000fffc` in x30: a stop always stands there.

## What comes out

First 16 bytes: `CG01`, then 1 if the wall stands (see below), then zeros. For each case:

| Bytes | |
|---|---|
| 272 | the registers, in the same order. Where it ended is counted from the beginning of the code too |
| 512, 8, 8 | v0 to v31, fpsr and fpcr, zeros |
| 4 | the signal: 4 no such instruction, 5 a stop, 7 not aligned, 11 memory, 27 time is up, 31 it called the system |
| 4, 8 | why, and an address, as Linux tells them |
| 16 | 4 bytes for each piece: 1 if one of its other bytes is not `55` any more |
| | the used bytes of each piece |

It ends with 0 when the input ends, and with 2 when something in the input is not as it is said here.

## How it works

After the start everything happens in one signal handler. The way back from a signal sets all registers at once, so that is the way into a case. Whatever ends the case is a signal again, and brings all registers with it. So there is no instruction before or behind the code that would need a register of its own.

**The code and the gate share their memory.** A case can jump into the gate and write wherever writing is allowed. So:

- The gate's own memory is closed while a case runs, and opened by the handler first of all.
- **A password.** The kernel lets nobody call the system who does not have 64 random bits in x5. Only the kernel has them (they stand where the address to return to from a signal would stand, and in its filter), and the handler gets them from it with each signal. A case that jumps to the gate's own `svc` gets a signal and nothing else.
- Everything that Linux puts into a new process, its first stack and the page with the clock, is taken away before the first case.
- The code can be written or run, never both.
- The kernel always begins at the same end of the handler's stack, wherever the code left its stack pointer.

**Nothing is left for the next case.** Memory and registers are set anew, also `tpidr_el0`, which no signal brings along. The handler's stack has to stay open, because the kernel writes there. So it is cleared each time, down to four bytes beside the size of the stack that the kernel never writes. The test found those.

## What is known, and what is not

Tested on a Neoverse V3 and a Neoverse N2 with Linux 7.0: 11,189 cases of the test, 1,440 of them jumps into the gate itself, none wrong. [22 gates with one mistake each](broken.txt) are noticed. One of these mistakes is a race and shows itself only now and then, so it is tried eight times. Also in qemu 8.2, where the password, the taking away and the stack are left out because an emulator does not know them. The word behind `CG01` says so.

The 316 lines of the list, 3,920 words, 28,208 runs: the processor and qemu agree in every register, flag, vector and byte wherever the instruction got through. One thing is different: `stxr` at an address that is not aligned is a fault, and qemu 8.2 does not notice. And the list allows some words for `extr` that do not exist.

- **Vectors longer than 16 bytes** (SVE) are cleared by the kernel when a case begins. Its documentation does not promise it. The test looks. The answers show only the 16 bytes that they share with v0 to v31.
- **Newer registers** that no signal brings along may keep something: `tpidr2_el0` where there is SME, and whatever comes next. None of them can be used by an instruction in the rules.
- **A write into the handler's stack** is not told. It does no harm to anybody, and the next case does not see it.
- **The clock of the system counts in steps of 4 milliseconds**, so an endless loop ends after up to 8.
- A case can measure time and the speed of memory. This gate keeps no secret except its password.
