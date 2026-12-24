# The file, CN01

A module is one file. Every byte has one meaning, there is one way to write a module, and a file that was changed without a new fingerprint is refused.

```
"CN01"  machine  count  { name  contract  body? }  sha-256 of everything before
```

`machine` is 1 for x86-64 and 2 for ARM64. Numbers have seven bits in each byte, the lowest first, as short as possible. Numbers with a sign are folded: 0, -1, 1, -2 are 0, 1, 2, 3. Lists and texts begin with their length.

## Sums

Everything is said in sums: a number, and a list of names with a number for each, in rising order and without zeros. A *name* stands for a whole number that exists but does not have to be known. In a contract, name *i* is input *i*, then come the free names, then the result. In a function there are first the stack pointer, the place of the constant data, the registers that belong to the caller, then the inputs (those narrower than 64 bits with a second name for what stands above them), the free names, and the quotients named at the start.

A *fact* is a sum that is not negative.

## A function

| | |
|---|---|
| contract | inputs, number of free names, output, what it needs, what it gives |
| 0 or 1 | given by the host, or here |
| code, data | the machine code. The data stands behind it, at the next multiple of 64 |
| calls | the place of each call, and which function. Only functions before this one, so nothing calls itself |
| locals | from and to: a part of the stack that is used as memory |
| round | where the stack pointer is rounded down to a multiple of 2^k, and k |
| parts | quotients of the inputs that deserve a name: a sum and k |
| stack | how deep it goes, functions that are called included |
| features | what the processor needs beyond the basics, a bit for each |
| ends | whether it is shown to end |
| landings | for each place a jump can arrive at: how many names, what the registers and places in the stack hold as sums, facts, and the numbers that fall |
| reasons | one answer after the other, in the order the checker asks |

A type is a byte: 0 number without sign and its bits, 1 with sign, 2 fraction and its bytes, 3 to 5 memory to read, to write, shared, with the size of an element and the length as a sum, 6 the address of an input.

## Reasons

A reason for a goal is a number μ of at least 1 and a list of facts, each with a number λ of times. It holds if μ·goal - Σ λ·fact has no names left and is above -μ. Then the goal is above -1, and since it is a whole number, it is not negative. Before the last one there can be conclusions on the way, each with a reason of its own.

This is all the checker ever believes. It never searches. Where the way of a jump cannot be taken, the reason shows that -1 is not negative.

## Checking

The checker goes through the code once, from the start and from each landing, as far as a jump, a return or the next landing. It keeps what is known about registers, places in the stack and flags as sums and facts. At a jump it has to show what the landing says. Between two ways nothing may stand but the byte that stops the program (`cc` on x86-64, `00` on ARM64). A module of 54 functions takes 10 to 30 milliseconds.

[`src/check.rs`](../src/check.rs) is the definition, with a comment for each rule. [`src/x86.rs`](../src/x86.rs) and [`src/arm.rs`](../src/arm.rs) say what the instructions mean. The same files are a [profile of Emperor](https://github.com/KirtusJ/Emperor/tree/canary/languages/contracts).
