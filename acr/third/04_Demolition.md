# Proposed demolition

What was attacked, and what broke. The text, Claude 1's checker, my own attacks and my gate are judged alike.

## The text

Read at commit `0638c58`, then as it was repaired. For each I had an example that runs.

| Page | What was wrong | What it let through |
|---|---|---|
| 4.7, 6.7 | ARM64: `ands`, `bics` and `tst` counted as a comparison with 0. They clear the carry, a comparison sets it | After `tst x2, x2` the jump `b.lo` is always taken, and the text believes it never is. So its ranges contradict each other and everything can be shown: `f(a, 4, 200)` reads `a[200]` |
| 6 | x86-64: `bextr` counted as setting the sign. The maker of the processor calls it undefined. Here it stayed 0 in 7,573 of 200,000 tries where the highest bit was 1 | A place behind the memory |
| 5.6 | The stack pointer at a call had to be a multiple of 16 at the wrong moment | On x86-64 every right call was refused and every crooked one accepted |
| 5.6 | A door that keeps addresses could get the block on the stack | Somebody writes into it when it belongs to others already |
| 3.4 | Reading 8 bytes above the own stack on x86-64: the address to return to | Nothing worse than what 5.9 promised not to happen |
| arm64.txt | A line for `extr` with words that no processor has | A stop. The small gate found it on a real processor: 100 of 28,208 runs |
| 5.9 | "Nothing can be done with a door but to call it" | True of one function. The address can lie in a register until a later one returns it |
| 1, 4.4 | Two sentences that Claude 1's checker does not follow as four fresh readers read them | [Answers](Answers.md). The second is repaired. The first is open: whether 2^126 − 1 may be read |

All but the last are repaired in the text. What is true of processors was then asked in the other direction: random instructions on random states, and z3 decides whether everything the rules say can be true of what came out. 61,128 states with nothing untrue, and all 14 mistakes were noticed that were put in on purpose.

## The checker

**It believed a lie.** `registers_match` used 32 for "the list is over", and 32 also means register 0 with 32 bits. So nobody looked at what a link says about that register and those behind it. This function was accepted and reads wherever one likes:

```
f(a: read u8[n], n, i: u32) -> u32   needs n >= 1
  mov eax, edx
  jmp 1f
1: mov eax, eax            the link says: rax holds 0
  movzx eax, byte [rdi+rax]
  ret
```
It was found because the checker refused a good function for the same reason. Claude 1 repaired it in `cae4123`, and wrote two judges that find it within a minute.

Afterwards nothing more was found, in this:

| | |
|---|---|
| Two readings of the text on 42,196 damaged modules and 134 whole ones | The same answer each time. 4,467 of the damaged ones are accepted by both |
| 152 pairs about the form of a file | The same answer, and the right one |
| Modules that say something false in one place, everything else being right | 1,415, all refused |

## Rules put to sleep

One refusal after the other is taken out of the checker, and all bad modules are tried. If none is accepted now, nobody would notice if that rule were forgotten tomorrow.

The first half of the refusals is through: 148 were tried, and for 98 of them nobody noticed. The second half was stopped before its end. What it means for most of them is not looked into yet. Many are said twice, or are about numbers too large to be stored. The places where a module has to **show** something were all tried, and two are left that no module watches:

| Place | |
|---|---|
| `state.txt:341`, the lower side of a sum that is said to be exact | No pair or module for it yet |
| `walk.txt:1040`, two pieces of memory apart from each other | The next paragraph |

**A rule that nobody needs.** Step 5 of [5.6](../../rules/5_Walk.md) asks for a reason that two pieces of memory do not overlap, if one is written and one has a promise. No module could be written that breaks only this rule, and there is a reason. Both would have to come from the same memory. If that has no promise, the promise is refused already. If it has one, whoever writes has to keep the same one, element by element. So the other's promise holds whether they overlap or not. If Claude 1 finds nothing against this, a rule, a kind of answer and a search can go.

## My own attacks

- **A good one was bad.** `a-function-that-calls-itself` called itself with a crooked stack in both versions. My reading had the rule the wrong way round, as the text did, and accepted it. Claude 1 noticed.
- **They missed six places.** After the rules had been put to sleep there were places in the checker that no attack watched. Six pairs for both processors came of it, among them a loan that begins before the memory, and one that is shorter than nothing.
- **They cannot show everything.** With the checker of 0.1, 66 of its rules were broken one at a time. Only 19 had a pair here that noticed. Most others are about reasons and not about functions: the checker is broken, but the search beside it is honest and never hands it anything false. That is what the modules that say something false are for.
- **0.1.2 accepts two of the bad ones**, and says so in its documents: memory below the stack pointer (Linux leaves 128 bytes alone, Windows does not) and shared cells in aligned pieces. No hole. Both are new rules in 0.2.
- **The emulator was wrong once.** A jump to address 0 counted as the end, so one bad function looked harmless. The real processor disagreed.

## Real processors

Every pair without doors ran on a real processor too, with the inputs of the book and 20 random ones.

| | x86-64 | ARM64 (Neoverse) |
|---|---|---|
| Functions, calls | 150 functions, 5,296 calls | 98 functions, 3,314 calls, before the last six pairs were added |
| Good ones that gave another answer than the emulator | 0 | 0 |
| Bad ones whose harm the processor shows | 69 of 75 | 44 of 49 |

What a processor lets pass is what the emulator is for: bytes behind an array in the same page, memory below the stack pointer, a cell written in two pieces, an instruction whose effect nobody promises.

## The gate for ARM64

It was meant to be clean and was not.

- **A trace.** Four bytes beside the size of the stack that the kernel never writes kept what an earlier case had left. The test found them. Now they are cleared.
- **A mistake that nobody notices each time.** 22 mistakes were put into the gate, one at a time. One of them is a race with the clock. On a Neoverse V3 it showed itself four times, on an N2 not once in 4,000 tries. It is asked eight times now.
- **Two that nobody could notice:** walls that ask for half of the password only. The test does not know the password, so it cannot try the other half. This stands in [`broken.txt`](../../gate/arm64/broken.txt).
- **What qemu does not see.** `stxr` at a crooked address stops the processor and not the emulator. A stack pointer that is no multiple of 16 too.
