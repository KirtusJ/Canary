# The module, CN02 (draft)

A module is what gets checked, stored and run. This page says what is in it and what the checker does with it. In the end two people have to be able to build a checker from this text without talking to each other, and to agree on every module. **It is not there yet:** the exact bytes and the full list of rules are the first step of the [work](07_Work.md).

## Eight rules for the format

Each closes a class of mistakes that 0.1 or the first version of this plan really had. See [gaps](01_Gaps.md) and [critics](08_Critics.md).

1. **No checked byte is ever changed.** Not by the loader, not by a linker, not by a tool. The loader first copies the file into memory of its own, then checks that copy, and runs that copy.
2. **What the checker can work out is not in the file.** Depth of the stack, processor features, whether a function ends: the checker says so, the file does not.
3. **Every byte is read, and every byte matters.** There is one way to write each thing. A section nobody knows is refused.
4. **The checker counts its own work** and stops at a limit that grows in a straight line with the length of the file.
5. **One exact way to calculate,** for the checker, the witness, the gate and every tool. Whatever does not fit is refused, at the same place by all.
6. **Every contract carries one example** of inputs that fulfil it. A contract that nothing can fulfil would prove anything.
7. **Nothing reaches outside unless it was handed a door.**
8. **When a table of the checker is full, the function is refused.** It never forgets in silence, because two checkers would forget differently.

## The file

Little-endian. A small number takes one byte, larger ones more, always the shortest form.

| Part | Holds |
|---|---|
| `CN02` | |
| machine | 1 for x86-64, 2 for ARM64 |
| layout | `apart`: the data begins 64 KB-aligned behind the code, on pages of its own, and cannot run. `together`: it begins at the next multiple of 64, for linkers and firmware |
| outside | tables of doors: for each door a name, a contract, and what is believed about it |
| tables | constant arrays in the data: place, size of an element, how many. In rising order, none overlapping |
| functions | place in the code, contract. In rising order, no two at one place |
| code, data | the bytes |
| claims | for each function: the part of the stack it uses as memory, its links, the reasons |
| names | of the functions, sorted. Only linkers and people need them |
| SHA-256 | of everything before |

**Calls.** A call names a place. If an earlier function starts there, it is a call of that function. So nothing calls itself, and no list of calls is needed. A jump to the start of an earlier function, with the stack as it was found, calls that function in place of returning. Every other jump goes to a link of its own function.

**Taking part of a module.** A tool that needs three functions of fifty makes a new module of them and has it checked. A C program links that module as one block. The linker itself can no longer leave out single functions, so picking them is one more command. In return nobody patches anything.

## Doors

A function that needs something from outside, such as reading a file, has a table of doors among its inputs:

```
fn load(os: doors files, name: read u8[n], n, out: write u8[m], m) -> i64
    r = os.read_file(name, n, out, m)
    return r
```

- **Permission is something one is handed.** A function without doors among its inputs cannot reach outside, and neither can anything it calls. One look at the head shows it.
- To the machine, a table of doors is an array of addresses that can only be read. The one thing allowed with an address in it is to call it. C knows this as a structure of function pointers.
- **The host owns the contracts of the doors, not the module.** The module says what it believes, and the host hands over a table only if its own contracts for these names are the same, byte for byte. Otherwise a module could claim that `strlen` never gives more than 3, and be right about everything that follows from it.
- A door also says: how deep a stack it uses, whether it ends, whether several workers may use it at once, and that it keeps no address after it has returned. Without the last two marks it may not be used in lanes, or with memory that ends.
- Doors use the System V convention on x86-64, also on Windows. The gate translates.

## A contract

| | |
|---|---|
| input | a number of 8, 16, 32 or 64 bits, with or without a sign; a fraction of 4 or 8 bytes, at most 8 of them; memory; a table of doors |
| memory | to read, to write, or shared; what an element is (whole number, with or without a sign, fraction, plain bytes) and its size; length as a sum; and if wanted **the largest number an element may be**, as a sum |
| result | a number, a fraction, the address of an input, or nothing |
| needs, gives | comparisons of sums |
| example | a number for each input that fulfils all of it, and gives every array with a promise at least one possible element |

### Elements that keep a promise

`next: write u32[n] below n` promises that every element is below `n`. What is read from it can be used as a place in an array of `n` without a comparison. Every write has to show that the new element is below `n`. That makes lists, trees, graphs and tables that refer to each other possible, and the checker keeps the references true.

This is the strongest new rule, and the one with the most ways to go wrong. A first version was broken in five. So:

1. **It has to be true at the beginning.** Memory of a program is filled with zeros each time a life begins, if it carries a promise. Data from outside is looked at once, element by element, by whoever brings it in. So the price is one pass at the entrance, and nothing after that.
2. **Written memory does not overlap any other input,** if one of them carries a promise. Inside Canary the checker shows it at every call. For C it stands in the header.
3. **An array with a promise is passed on only with the same promise,** if it can be written.
4. **Work can be cut into pieces only along a length that does not occur in a promise.** Half of a list still points into the whole.
5. Only a whole element, at its place, can be read as such or written. Everything else (parts, vectors, indivisible operations) is refused for writing, and tells nothing when reading.

Changing the code of such functions at random gave 606 versions that were accepted, 473 of them were run, and none read outside. With the rule for writing taken out, the same test raised alarms.

The checker needs the size of an element and not its kind. The kind is there for whoever calls the function: in 0.1 a list of fractions went in as whole numbers, and `[1,2,3]` gave the sum 3e-323.

## What the checker keeps

Fixed sizes, all of them. In the 163 functions of the library of 0.1 the largest values were:

| | Largest seen | Room |
|---|---:|---:|
| names in one sum | 5 | 6 |
| facts in one reason | 8 | 8 |
| facts known at a place | 191 | 256 |
| names at a place | 84 | 256 |
| values known on the stack | 17 | 32 |
| size of a number | 97 bits | below 2^100 |
| size of a factor in a reason | 57 bits | below 2^60 |
| running total | | below 2^126 after every single step |
| doors | | 64 |

If a long stretch of code without a jump fills one of the tables, a link in the middle of it empties them, because a link keeps only what it lists. A link costs no byte of machine code.

So the checker needs one block of about 100 KB that the caller hands over, and room for one small record for each function. It never asks for more, and works in a kernel, in firmware, or before there is an operating system.

## What the checker does

It follows the code once from the start of a function and once from each link. For registers and stack it keeps what they hold, as sums such as `4*i + 3` in names that stand for numbers nobody has to know. A **fact** is such a sum that is known not to be negative. Where something must hold, it reads a **reason** from the file: which facts, each taken how often, add up to it. It adds, and believes the result and nothing else.

An example. At `y = a[i]`, with `a: read u8[n]`, the checker needs `n - 1 - i` not to be negative. After `if i >= n -> none` it knows exactly that. The reason is "the newest fact, once", and takes one byte in the file.

Most reasons are like this one: 86 % in the library add up facts, each once. Written that way they shrink from 57 KB to 19 KB, for 13.7 KB of code. The other answers in the file, about 20 KB, are not looked into yet.

These rules of 0.1 leave the core, because only gcc's habits needed them: a stack pointer rounded in the middle of a function (3 of 163 functions), comparisons that depend on a comparison (12 of 54 on ARM64), registers on ARM64 of which half belongs to the caller, moving bytes by one long instruction (2 of 163), and the bytes below the stack pointer, which are nobody's on Windows and in kernels.

**The answer** is 0 and a record for each function: depth of the stack, processor features, whether it ends, whether it uses shared memory. Or it is a place, a rule, and the sum that could not be shown.

## What other programs have to do

A C program that links checked functions is outside, and the best the module can do is to say so clearly. The header it gets states for each function: which arrays may not overlap, which processor features it needs together with one function that tests for them, and how deep the stack goes. On ARM64 some linkers rewrite code to avoid faults of certain processors. Our objects do not mark their code as such, and the tool compares the bytes once more after linking.

## Open

- **A promised cost.** Humboldt and firmware need to know how long a call can take. A single number that falls at every link and at every call by what the called function promises would do for simple loops. A loop in a loop needs a product of two inputs, which sums cannot say.
- **Secrets.** Marking inputs that must not decide a jump, an address or a slow instruction is worth having, and no compiler could undo it. But the mark has to follow values through registers, stack, memory and results, and until the rules for that exist it is left out. 0.1's sentence that a comparison is "for secrets" goes with it.
- **"c is a power of two"** cannot be said in sums. Where sizes are fixed in the [manifest](06_Programs.md), the size itself answers it.
