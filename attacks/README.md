# Attacks

For every rule of [CN02](../rules/README.md) a function that breaks it, and a good one right beside it. A checker has to refuse the first and accept the second. Step 2a of [the work](../plan/07_Work.md).

| | |
|---|---|
| [`x86-64.txt`](x86-64.txt) [`arm64.txt`](arm64.txt) | 139 pairs of functions as bytes, with a contract, what goes wrong and with which inputs |
| `judges/forms.py FOLDER` | writes 152 pairs of whole modules, one for each sentence about the form of a file |
| [`judges`](judges) | programs in Python that try all of this from outside. Nothing of Canary needs them |

You need no knowledge of Canary's source to use them. To test a checker of your own, take the two books: give it the bytes and the contract of each pair.

## How to read an entry

```
attack one-past-the-end
rule   A place is below the length, not at it.
fn     f(a: read u8[n], n, i) -> u32
bad
  48 39 f2                      | cmp rdx, rsi
  77 05                         | ja 1f
  0f b6 04 17                   | movzx eax, byte ptr [rdi+rdx]
  c3                            | ret
  31 c0                         | 1: xor eax, eax
  c3                            | ret
good
  …
harm   a=[7*4] n=4 i=4 : reads outside
fine   a=[7 8 9] n=3 i=2 : 9
```

| Line | |
|---|---|
| `attack` | its name |
| `rule` | the sentence that the bad one breaks |
| `fn` | the contract: name, inputs, result, then `needs`, `gives`, `ends` |
| `door`, `data`, `table` | a door the function may use, bytes behind the code in hexadecimal numbers, and a constant table in them: at which byte it begins, and its type |
| `bad`, `good` | the bytes of the code, and behind `\|` what they mean. Only the bytes count. A module can have several functions, each with an `fn` of its own. The last one is the one that is called. If an `fn` stands between `bad` and `good`, it is the contract of the good one |
| `falls` | for a checker that wants to be told why a loop ends: for each place that is jumped to, in the order of the code, the numbers that fall there. `/` stands between places, `,` between numbers |
| `harm` | inputs that the contract allows, and what the bad one does with them. Often more than one thing goes wrong. The line names one |
| `fine` | inputs, and what the good one gives back, or with a name in front what its memory holds afterwards. With nothing behind the colon: it comes back without harm |
| `open` | the bad one is accepted on purpose. The line says why |

**A contract.** An input without a type is a `u64`. `a: read u32[n]` is the address of n elements that may be read, `write` that may also be written, `shared` that others may change at the same time. `read u8[n] below b` promises that every element is below b. `h: doors a b` is a table with the addresses of the doors a and b, functions from outside. Memory of different inputs overlaps only if both are read.

**Inputs.** `[7*4]` is an array with four elements 7, `[1 2 3]` one with these three. `x=-1` and `x=nan` are numbers too. `a@1=[…]` puts the array one byte behind an even address, `[1 then 100]` gives 1 to whoever reads first and 100 afterwards. A register by its name, such as `rax=0x1000`, holds that at the start. `on=older` means a processor that does not know `lzcnt`.

**Harm** is one of these:

| | |
|---|---|
| reads outside, writes outside | memory that the contract does not give, or bytes of its own stack that it has not written |
| runs outside | it gets to bytes that are no instruction of its own |
| stops the processor | an instruction that cannot be carried out, such as a division by zero |
| does not end | although the contract says `ends` |
| loses *register*, loses the stack, a crooked stack | what the caller relies on when it comes back, or a function that is called |
| leaves a mode | a flag that changes what later instructions of the caller do |
| below the stack, more stack than any limit | bytes below the stack pointer, or a stack that grows without end. Linux on x86-64 leaves 128 bytes below it alone, Windows does not. The rules forbid all of them |
| breaks its promise, breaks the promise of *name*, breaks a contract | what it gives back, what it writes into memory with a promise, or what it hands to another function is not what a contract says |
| gives a door away | the address of a function from outside gets into numbers |
| in pieces | shared memory is changed in two steps where the contract says one |
| calls the system | without a door |
| not decided | it depends on a flag or a register that the processor leaves undefined |

## How to start one

- **Lay it out.** Every function begins at a multiple of 16, the data behind them at a multiple of 64. Between them stands `cc` on x86-64 and zeros on ARM64. Jumps and tables count on this.
- **Call it** as Linux does: System V on x86-64, AAPCS64 on ARM64, fractions in vector registers of their own. On x86-64 the stack pointer is 8 above a multiple of 16 at the start, and the address to return to stands there.
- **Fill everything else** with different random numbers: registers, the upper halves of small inputs, old bytes in the stack. A door destroys whatever a called function may destroy.
- **Put memory** above 4 GB, each array at the end of a page with nothing behind it, and the base of `fs` somewhere else than 0. Otherwise some harm does not show.
- **Do not trust the emulator alone.** Unicorn 2.1 cuts addresses to 48 bits, clears the upper half after a `bsf` of 0, is wrong about `bextr` with a length of 32, and does not mind crooked addresses and stack pointers. `judges/emulate.py` corrects that, and `judges/real.py` asks a processor.

## Try them

```sh
pip install unicorn z3-solver capstone                          # and LLVM, to write new ones
python3 judges/book.py x86-64.txt                               # are the bytes what the text beside them says?
python3 judges/emulate.py x86-64.txt                            # runs all of them in an emulator that sees each access
python3 judges/real.py                                          # the same on a real processor. It says how
python3 judges/modules.py x86-64.txt                            # my reading of the rules, on both kinds
python3 judges/forms.py /tmp/forms                              # writes the modules about the form, and reads them
python3 judges/both.py "humboldt run check.hb table.bin" 600    # two checkers on the same modules, whole and damaged
python3 judges/asleep.py humboldt ../tools /tmp/empty           # takes one rule after the other out of the checker: who notices?
```

The same works with `arm64.txt`. `old.py` asks Canary 0.1, `truth.py` and `lists.py` ask whether the rules are true of processors, and `changed.py` changes the code of the good ones at random and runs whatever is accepted. Each says at its beginning how it is used.

## Judges of the command

Those above ask about rules and bytes. These start from the finished `canary` command, and need Humboldt only to run the checker on many modules at once.

| | asks | looks at |
|---|---|---|
| `command.py CANARY x86-64.txt` | does `canary make` take the good one of each pair and refuse the bad one? | the whole way from a text with bytes |
| `calls.py HUMBOLDT CANARY SECONDS` | does `canary call` hand over what was written, and read what came back? | random functions and values against the same model. Then memory and results that a wrong function would have left: the tripwire has to notice each |
| `meaning.py CANARY x86-64 SECONDS` | do rows mean what [the page](../tools/PAGE.md) says? | random functions in rows against a model written from the page, on the processor (`arm64`: in QEMU). It compares results and every byte of memory |
| `lies.py HUMBOLDT CANARY x86-64 SECONDS` | does the checker believe something false? | changes the claims at links; compares each claim that is accepted with the registers, the stack and the facts of an emulated run |
| `stale.py HUMBOLDT CANARY x86-64 SECONDS` | do old reasons show new code? | changes bytes of code and notes; runs whatever is accepted |

`links.py` takes a module apart and compares its claims with a run. `bases.py` makes the honest modules that `lies.py` and `stale.py` begin with.

A new attack goes into the book as text: write the instructions behind `|`, leave the bytes empty, and `judges/book.py write x86-64.txt` fills them in.
