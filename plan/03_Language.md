# The language (draft)

Canary 0.1 had no language. It checked machine code, and in practice gcc and clang had written that code. If C is to leave the implementation, Canary needs a form in which it can be written. This is that form. What has been tried and what has not stands at the end.

## What it is, and what it is not

You write a function as a head and **rows**. Each row becomes a few fixed machine instructions, from a table anybody can read, on x86-64 and on ARM64. Rows are never moved, joined, left out or added. So this is a translation, not a compiler: what you write is what runs, and `canary show` puts each row beside its bytes.

```
fn unlink(next: write u32[n] below n, n, head: u32, x: u32) -> u64 needs head < n, x < n
    p = head
    k = 0
  link walk
    if k >= n -> missing
    q = next[p]
    if q == x -> cut
    p = q
    k += 1
    -> walk
  link cut
    r = next[x]
    next[p] = r
    next[x] = x
    return 1
  link missing
    return 0
```

The smallest model in a trial wrote this from one page, and it was right at the first attempt (three lines are shortened here). No row compares `p` or `x` with the length, because the head says that every element is below `n`, and the checker keeps that true.

| | Emperor | Canary | Humboldt |
|---|---|---|---|
| You write | instructions | rows with names, contracts, links | a script |
| One line is | one instruction | one to six instructions, always the same | whatever the translator makes of it |
| Safe because | a receiver of a profile says so | it was shown before it runs | it is checked while it runs |
| Costs at run time | nothing | nothing | counting and bounds |
| Written for | one processor | both, or one if you want | any |

## A chain of links

A function is a relay: it runs from link to link, and each link hands over to the next. This is the if-chain from the first notes. An `if` in it is a hand-over with a condition. To show that it ends, there has to be a number that gets smaller every time it goes back, and never below zero. With it, a chain can go back to its beginning and still end. In the usual case the scout finds that number and what is known at each link. If it does not, you say it at the link:

```
  link walk: k <= n, falls n - k
```

A link can also list the names it takes over, `link walk(p, k)`. All others end there and their registers are free again. This is the header and footer of the first notes, in the smallest place it can have: a name begins with its first row and ends where no link carries it on.

## Names are registers

x86-64 has room for about 12 numbers at once. The thirteenth is refused, not hidden on the stack: the writer decides what lies in memory and says so with `room: local u64[8]`. Names that must outlive a call are marked `keep`. A name has one type, and it is known from its first row.

## Emperor inside Canary

For what rows cannot say, a function can be given in Emperor's machine code, for one processor or for each. The contract is the same, and so is the check. SHA instructions are an example. A function is either rows or instructions, never a mixture, so it is always clear what one is looking at.

## Fractions

Rows for fractions do one thing each: add, multiply, square root, or multiply and add in one step where the row says so. No compiler joins two of them. So a sum of products gives the same bits on both processors, which 0.1 promised and could not keep.

## What it costs and what it gives, measured

Six functions, written once, translated by a program of 500 lines in Humboldt, accepted by the checker of 0.1 without hints for both processors. Against the better of gcc and clang at `-O2` and `-O3` on the same task written as a plain loop:

| How many times as fast as C | 16 elements | 256 | 4,096 | 16,384 |
|---|---:|---:|---:|---:|
| find a byte (16 bytes at a time) | 3.3 | 7.1 | 9.4 | 8.9 |
| count a byte (16 bytes at a time) | 2.0 | 2.9 | 3.2 | 3.5 |
| sum of `u32` (16 bytes at a time) | 1.1 | 1.0 | 0.7 | 0.7 |
| binary search (plain) | 0.35 | 0.8 | 0.5 | 0.6 |
| fill with zeros (plain) | 0.30 | **0.09** | **0.08** | 0.2 |
| write a number in digits (plain) | 0.8 | | | |

The line for filling is the honest price. Nobody rescues a plain loop. Whoever wants 16 at a time writes 16 at a time.

## What the trial showed

Seven tasks, two models, rows against x86-64 assembly, with hidden tests. In rows, 13 of 14 functions were right at the first attempt and the other at the second. In assembly, 14 of 14, after I had corrected my page. With one sentence missing from the assembly page, that lengths have 64 bits, both assembly writers failed first and needed up to five attempts, because the message said `n - v10 - 1 >= 0` and not what was wrong. Two lessons:

- Rows are **not** easier for a model than assembly. Their reason is one text for two processors, and no foreign assembler.
- The words of a refusal matter more than the form of the language. A refusal names the row, speaks in the writer's own names, and ends with what would be accepted. This is what it should look like:

```
unlink: refused at row 12, next[p] = r
  needed   r <= n - 1
  known    r >= 0
  Accepted if r is read from a `below n` array, or compared with n first.
```

## Not decided

- Rows for 32 bytes at once, which only newer x86-64 processors have.
- Whether the same text is good enough on both processors where it matters most. The literature says it often is not: libraries that care write two bodies behind one contract. That stays possible.
- Where the notes live. The module is the program. The rows are its notes, with the fingerprint of the module in the first line, as Humboldt does it.

## Tried, and not tried

| Tried, with results in [experiments](experiments/README.md) | Only thought about |
|---|---|
| whole numbers of 32 and 64 bits, comparisons, choices, products of 128 bits | calls, `keep`, `local` |
| reading and writing arrays of 1 to 8 bytes | what is said at a link: names, claims, the number that falls |
| 16 bytes at a time: add, compare, find the first, sum up | fractions |
| arrays whose elements stay `below` a number | constant tables |
| both processors, the ARM64 one in an emulator | atomic rows for shared cells |
| | functions from another file, `emperor` bodies |

The first column is enough to write the heart of the checker. The second is needed for the library, and is the first part of the work on rows.
