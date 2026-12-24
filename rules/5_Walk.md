# 5 Walk

## 5.1 Through a function

The functions are checked in their order. For each one:

1. The state is that of the start (3.1). The place is the beginning of the function. The way is *open*. It began *at the start*.
2. At each place, until the end of the function:
   - If a link is here: if the way is open, it arrives there (5.2), as if by a jump. Then the state becomes that of the link (5.3), the way is open, and began at this link.
   - If the way is open: the instruction here is taken apart (page 6) and its steps are done, one after the other. It must not reach past the next link or the end of the function. The place moves behind it.
   - If the way is closed: the byte here has to be `cc` on x86-64, the four bytes `00 00 00 00` on ARM64. The place moves behind it.
3. At the end of the function the way has to be closed, and all answers have been read.

So every byte of the code is looked at exactly once, and nothing that could run escapes.

## 5.2 To arrive at a link

One byte is read:

- **0, nobody gets here.** A reason follows. `−1` is shown with it (1.6, step 3; it has no lower end that helps). Done. Where the jump would lead does not matter then, and no link has to be there.
- **1, the names come from what is there.**
- **2, names are written.** For each name of the link a sum follows, in names of the present state, or one byte 255: this one comes from what is there, as with 1.

After 1 and 2 there has to be a link at this place in this function, and:

1. The stack pointer has to be as deep as the link says.
2. **Registers.** For each register in the list of the link, rising, and for each kept register that is not in the list, at its place in the same rising order: *anything* asks for nothing. Otherwise the link wants V with a width w, clear or not; a kept register that is not listed wants its own name (64). What the register holds, **H**, is found so:
   - V (64): the register is read at 64 bits and has to give a sum with W = 64: H.
   - V (w), not clear: it is read at w bits and has to give a sum with W = w: H.
   - V (w, clear): if it holds `s (w, clear)`, H is s. Otherwise it is read at 64 bits and has to give a sum H with W = 64, and H and then 2^w − 1 − H are shown.

   If V is just a name of the link, once and with nothing added, and that name does not stand for anything yet, it now stands for H. Otherwise V, with what its names stand for in their place (a name that stands for nothing yet is refused), and H have to be **equal at w bits**: their difference reduced to w bits is 0; or else H − V and then V − H are shown.
3. **Values on the stack**, in the order of the list: there has to be a value with this place and size. H and V are found and compared as for a register. A value *up to m* on the stack is first given a name, 0 to m, as in 3.3.
4. Every name of the link now has to stand for something. For each one, in order: `sum − low` and `high − sum` are shown.
5. **Facts** of the link, in order: each is shown, with what the names stand for in their place, and then noted.
6. **The order** (5.4).

After arriving, the way is closed, or goes on elsewhere as the step says.

A sum with other sums in place of its names may be long.

## 5.3 The state at a link

Names, ranges and facts are those of the frame. Then the names of the link follow with their ranges, and its facts are noted in order. The cuts are those of the parts, there are no products, and the flags hold nothing. The stack pointer is as deep as the link says. The registers hold what the list says. A kept register that is not listed holds its own name (64). All others, and t and u, hold *up to 2^64 − 1*, and so do those that hold *anything*. The stack has the values of the list.

## 5.4 The end

The claims say how many numbers each link has, all of a function equally many: its **order**. They are sums, and never negative.

On arriving at a link, for each number of its order, in turn: the sum, with what the names stand for, is shown.

Then, if the way began at a link: `old` are the numbers of that link, in its own names, `new` those just shown. For each pair, in turn:

1. d = old − new. If d is a number: 0, on to the next pair. Above 0: it **falls**, done. Below 0: refused.
2. If `d − 1` has a lower end of at least 0: it falls, done.
3. One byte is read. 1: d − 1 is shown. It falls, done. 0: d is shown, on to the next pair.

If no pair falls, the place of the link has to be behind the place where the way began. Else, if the order has at least one number, refused.

**A function ends** if its order has at least one number, or no way that began at a link arrives at a link that is not behind that one; and if every function and every door that it calls ends too.

Why this is right: from link to link the numbers never grow, compared like words in a dictionary, and where they stay the same the place grows. Neither can go on for ever.

## 5.5 Steps that go elsewhere

**`jump c, place`**

1. c is asked for.
2. What is learned if c holds is noted. The way arrives at `place`. Then everything is as it was before.
3. What is learned from the opposite of c is noted. The way goes on behind the instruction.

If nothing could be learned in step 1, nothing is noted in 2 and 3.

**`go place`** If `place` is the beginning of an earlier function: the stack pointer has to be S, then a call (5.6) that puts nothing on the stack, then a return (5.7). Otherwise the way arrives at `place`. The way is closed.

**`call place`** `place` has to be the beginning of an earlier function. On x86-64 the call puts 8 bytes on the stack, on ARM64 none.

**`call x`** x is a register that has to hold a door. The contract is that of the door.

**`needs k`** k is added to what the function needs.

## 5.6 To call

1. The stack pointer minus what the call puts on the stack has to be S + f with f a multiple of 16. (This is where what is called starts, and it relies on the same as this function.) The depth of what is called, added to the depth here and to the 8 bytes, counts for the deepest place of this function, which stays at most 2^30. What is called needs, this function needs.
2. **Inputs**, in order. *Whole numbers* of w bits: the register is read at w bits. If that gives a sum with W = w, it is made exact, with or without a sign as the kind says. If there is none, or that fails, a new name stands for it, with the range of the kind. *Fractions*: nothing, and no name of the contract can mean them. *Memory, doors*: the register is read at 64 bits and has to give a sum with W = 64.
3. For each input that is **memory**, in order: a is its address, L its length and B its promise, with the inputs in place of their names.
   - The base is found, as in 3.4, steps 3 and 4. If the offset or the length is long, refused. A place on the stack is not enough; it has to be the block. An input to write needs memory to write or the block, a shared one shared memory, one to read any of these but shared.
   - `bytes` is L times the size of the element. If `offset`, `bytes` and `bytes of the base − offset − bytes` have lower ends of at least 0, nothing is read. Otherwise one byte, 0 or 1, as in 3.4, step 6. Then the three are shown.
   - The memory has to begin at a multiple of the size of the element of the input, and all numbers of the offset have to be multiples of it, as in 3.4, step 7.
   - *Promises.* The base has one, B₀, and the input is to be written: the input needs one as well, for an element of the same size, and B₀ − B and B − B₀ are shown. The input has one and is only read: the base needs one for an element of the same size, and B − B₀ is shown; or it is a constant table with elements of the same size and the largest element m, and B − 1 − m is shown. In all other cases an input with a promise is refused.
4. For each input that is **doors**: a has to be just the name of an input of this function that is the same door table.
5. For each pair of inputs that are memory, i before j, in the order (0,1), (0,2), (1,2), (0,3) …: if one has a promise and the other is written, and both have the same base: one byte is read. 0: `offset of j − offset of i − bytes of i` is shown. 1: `offset of i − offset of j − bytes of j` is shown.
6. Each **need**, with the inputs in place of the names, is shown.
7. **Afterwards.** All registers that are not kept hold *up to 2^64 − 1*, except the stack pointer. The flags hold nothing. Values on the stack stay; values in the block were never kept. On ARM64 the register x30 also holds *up to 2^64 − 1*, unless this is a `go`.
8. **The result.** A whole number of w bits: v is a new name with the range of its kind. Each give is noted, with v and the inputs in place of their names. The register for results (rax, x0) holds `v (w)`, not clear, or `v (64)`. *The address given as input i*: it holds a (64) of that input. Fraction, nothing: *up to 2^64 − 1*.

## 5.7 To return

1. The stack pointer has to be S. Each kept register is read at 64 bits and has to give its own name.
2. If the contract has gives: the register for results is read at w bits, has to give a sum with W = w, and is made exact as the kind says; if that fails, refused. Each give is shown, with it in place of the result.
3. If the result is the address of an input: the register is read at 64 bits and has to give the name of that input.
4. The register for results must not hold a door.
5. The way is closed.

A sum "has to give a name" means the difference reduced to 64 bits is 0.

## 5.8 What comes out

For each function: the deepest place of its stack (on x86-64 without the address to return to), what it needs of the processor, and three marks: whether it ends, whether it uses shared memory (itself, or by a call), whether it has doors.

Or a refusal: the function, the place, the number of the rule, and if something could not be shown, the sum.

## 5.9 What is promised, and to whom

If the checker accepts a module, then a function of it, called with registers and memory as its contract says, returns or runs on, and

- reads and writes only memory of its contract, its constant tables and its own stack, as the contract allows,
- runs only its own code, that of the functions it calls, and doors it was handed,
- gives back the stack pointer and the kept registers as they were, and a result that obeys the contract,
- returns after a finite number of instructions, if it is said to end,
- keeps every promise about memory it was handed.

**It does not promise** that nothing is told. A register or a piece of its own stack that nobody has set can still hold what earlier code left there: an address, a key, part of a door. A function may read such a value, calculate with it and return it. Whoever has secrets clears them before calling, as with any other code.

**Whoever calls it** has to see to it that

- the stack pointer is as the convention of the processor says: on x86-64 eight less than a multiple of 16 when the function starts, on ARM64 a multiple of 16,
- the needs hold, and memory has the length, the beginning and the rights that the contract says, for as long as the call lasts,
- memory that is written does not overlap memory with a promise, nor a table of doors, nor the constant tables, the code, or the stack below the stack pointer,
- promises are true when the call begins, and nobody else changes that memory,
- doors do what their contracts say, and keep no address they were given after they have returned,
- there is as much stack as the checker says, and the processor has what is needed,
- the bytes that run are the bytes that were checked.
