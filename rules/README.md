# The rules of Canary, CN02

These pages say what a module is and what a checker does with it. A checker built from them alone has to give the same answer as every other one, for every file. Where a page leaves a choice, that is a mistake in the page. Please say so.

| | |
|---|---|
| [1 Numbers](1_Numbers.md) | sums, ranges, facts, reasons: how anything is shown |
| [2 Module](2_Module.md) | the bytes of a file, contracts, notes |
| [3 State](3_State.md) | what is kept about registers, stack and memory |
| [4 Steps](4_Steps.md) | what each step of an instruction does to the machine, and to the state |
| [5 Walk](5_Walk.md) | the way through a function: links, jumps, calls, returns, whether it ends |
| [6 Processors](6_Processors.md) | how the bytes of an instruction become steps, with the lists [x86-64.txt](x86-64.txt) and [arm64.txt](arm64.txt) |

**Status:** a draft that is being tried. A checker in Humboldt follows it ([`tools`](../tools/README.md)), and so does an outside reading in Python ([`attacks/judges`](../attacks/judges)). Canary 0.1 follows older rules, which only its source states.

**Time.** There is no limit on work in these pages. The walk is linear in the bytes of the code, and every answer is a byte of the file that is read once, so the size of the file bounds it. A checker may still give up, for lack of time or memory. Then it has not answered, and nothing it has not accepted may run.

## The idea in five sentences

The checker goes through the machine code of a function once, from the first byte to the last. For each register it keeps a sum such as `4·i + 8` in names that stand for whole numbers nobody has to know. Where something has to hold, for example that an address lies inside an array, that is the question whether a sum is not negative. Often the ranges of the names answer it. If they do not, the file says which known facts add up to the answer, and the checker adds.

## Words

| | |
|---|---|
| refuse | the whole module is refused, at this place, for this reason. Nothing is ever half accepted |
| 2^k | two to the power of k |
| `a div b`, `a mod b` | for b > 0: the quotient rounded down, also for negative a, and the rest, from 0 to b − 1 |
| w bits | the lowest w bits of a register |

Numbers in the file are written little-endian. "Rising" means that each is larger than the one before.

## What differs from 0.1

- **Ranges.** A name has a smallest and a largest number it can be. What follows from ranges alone needs no reason in the file.
- **Not everything has a name.** A register can hold "some number up to m". A hash function is mostly made of those.
- **Narrow values stay as they are** until somebody needs all 64 bits.
- **A choice between two values** (`cmov`, `csel`, `setcc`) is treated in one way instead of four.
- **An order for the end.** On a way backwards the numbers of the links must fall, on a way forwards they may stay.
- Gone: rounding the stack pointer, comparisons that depend on a comparison, half registers of ARM64, `rep movs`, bytes below the stack pointer, `ah` to `dh`, functions "given" by name, free names in contracts.
