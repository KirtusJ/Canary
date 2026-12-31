# 2 Module

## 2.1 The file

| Place | Size | |
|---:|---:|---|
| 0 | 4 | `CN02` |
| 4 | 1 | machine: 1 x86-64, 2 ARM64 |
| 5 | 1 | layout: 0 together, 1 apart |
| 6 | 2 | 0 |
| 8 | 4 | D, number of door tables |
| 12 | 4 | F, number of functions, at least 1 |
| 16 | 4 | T, number of constant tables |
| 20 | 4 | L, number of links in all functions |
| 24 | 4 | bytes of code, at least 1, at most 2^30 |
| 28 | 4 | bytes of data, at most 2^30 |
| 32 | 4 | bytes of notes, at most 2^30 |
| 36 | 4 | bytes of names, at most 2^30 |
| 40 | 24 | 0 |
| 64 | 4·D | for each door table its place in the notes |
| | 16·F | for each function: place in the code, place of its contract in the notes, place of its claims in the notes, number of its first link |
| | 24·T | for each constant table: place in the data (4), number of elements (4), largest element (8), size of an element (4), 0 (4) |
| | 8·L | for each link: place in the code, place in the notes |
| | | code, data, notes, names, in this order, each from the next multiple of 64 on. The gaps hold 0 |
| | 32 | SHA-256 of all bytes before, directly behind the names |

The file ends there. The tables above are not longer than 2^30 bytes together.

The SHA-256 is a matter of whoever loads the file: it comes first, and a file with a wrong one is not looked at further. The checker needs it for nothing and does not look at it.

**In memory** the data begins at a fixed distance behind the first byte of the code: the bytes of code rounded up to a multiple of 64 (together) or of 65,536 (apart). The first byte of the code stands at a multiple of the same number.

## 2.2 Small things

| | |
|---|---|
| **n**, a number from 0 on | seven bits in each byte, the lowest first, the highest bit set in all bytes but the last. The last byte is not 0 unless it is the only one. |
| **z**, any number | for v ≥ 0 the `n` of 2v, for v < 0 the `n` of −2v − 1 |
| **sum** | how many terms (one byte, 0 to 6), `c` as `z`, then for each term its name (one byte) and its `a` as `z`. As 1.2 says: names rising, no `a` zero |

A number outside of 1.1 is refused, also in the middle of reading it.

## 2.3 Contracts

A contract stands in the notes as:

1. how many inputs (one byte, at most 14), and for each its kind,
2. the kind of the result,
3. how many needs (one byte, at most 64), each a sum,
4. how many gives (one byte, at most 64), each a sum,
5. an example: for each input that is a whole number, in order, a number as `z`.

| First byte of a kind | | More |
|---:|---|---|
| 0 | nothing (only as a result) | |
| 1 2 3 4 | a whole number of 8, 16, 32, 64 bits without a sign | |
| 5 6 7 8 | the same with a sign | |
| 9 10 | a fraction of 4 or 8 bytes | |
| 16 17 18 | memory: to read, to write, shared (only as an input) | element, length, promise |
| 32 | a table of doors (only as an input) | which, `n`, below D |
| 48 + i | the address given as input i, which is memory (only as a result) | |

- *Element* (one byte): 1 to 10 as above, 11 a byte of anything, 12 a block of 16 bytes, 13 a block of 64 bytes. Memory begins at a multiple of the size of its element.
- *Length*: a sum, how many elements. *Bytes* is the length times the size of an element.
- *Promise*: one byte, 0 none, 1 a sum B follows. It says that every element is below B. The element is then of kind 1 to 4, and the memory is not shared. An element of shared memory is a whole number (kind 1 to 8).

At most six inputs are whole numbers, memory or doors. At most eight are fractions.

**Names in a contract.** Input i is name i. The result is the name behind the last input. Lengths, promises, needs and gives may only use inputs that are whole numbers. Gives may also use the result, if it is a whole number. If it is not one, there are no gives.

A need is a sum that is not negative when the function starts. A give is one that is not negative when it returns.

**The example** shows that the contract can be fulfilled. Each number lies in the range of its kind. With these numbers in place of the names, every length is from 0 on, its bytes are at most 2^63 − 1, every promise is at least 1, and every need is not negative.

## 2.4 Doors

A door table stands in the notes as: how many doors (one byte, 1 to 64), and for each its name (one byte for the length, 1 to 63, then bytes from `a-z A-Z 0-9 _`), its contract, the bytes of stack it may use (`n`, at most 2^20, a multiple of 16), and marks (one byte, 0 to 3): 1 it always returns, 2 several may use it at once.

The contract of a door has no input of kind 32.

## 2.5 The order of the notes

Without a gap: all door tables; the contracts of all functions; then for each function its claims (2.6), its links, its answers. The places in the tables of the file have to say exactly this. So the first of all begins at 0, each begins where the one before it ends, and the last answers end where the notes end.

**Functions** begin at rising places in the code, the first at 0. A function reaches to the beginning of the next, the last to the end of the code. On ARM64 all places are multiples of 4, and so are the bytes of code.

**Links** of a function are those from its first link to the first link of the next function, or to L. The first function's first link is 0, and the numbers do not fall. The places of the links of a function are rising, lie in the function, and are multiples of 4 on ARM64.

**Constant tables** begin at multiples of 64 in the data, in rising order, without overlapping, and end inside the data. An element has 1, 2, 4 or 8 bytes. There is at least one. The largest element is really the largest, read without a sign. Bytes of the data that belong to no table are 0.

**Names** hold for each function, in order, its name; then one byte, 0 or how many inputs it has; and in the second case a name for each input, no two the same. A name is one byte for the length, 1 to 63, and as many bytes from `a-z A-Z 0-9 _`. Nothing in these rules depends on what a name says. They are there for people, and for headers in other languages.

## 2.6 Claims

| | |
|---|---|
| block | two numbers `n`, e and b, multiples of 16. If b > 0, the bytes from −e − b to −e, counted from the stack pointer at the start and, on x86-64, eight less, are memory (3.4). If b = 0, e is 0 |
| tables | how many constant tables are used (one byte, at most 16), then their numbers as `n`, rising, below T |
| parts | how many (one byte, at most 16), and for each a sum in the names of the frame so far (3.1) and k (one byte, 1 to 63) |
| order | how many numbers each link has to show that the function ends (one byte, 0 to 4) |

## 2.7 Answers

Everything a rule reads "from the answers" comes from here, one after the other, in the order in which the rules ask. Where a rule says what the values of a byte mean, every other value is refused. When the walk through the function is over, all of them have been read.

## 2.8 Links

A link is a place where a jump can arrive.

| | |
|---|---|
| names | how many (one byte), and for each its range: one byte 1 to 8, the range of the whole number of that kind (2.3), or 0, and then low and high as `z`, low ≤ high |
| depth | `n`: how far the stack pointer is below where it was at the start |
| registers | how many (one byte), and for each one byte: the register (lowest 5 bits), the width (next 2 bits: 0 64, 1 32, 2 16, 3 8 bits), clear (highest bit); then a sum. Registers rising, the stack pointer not among them. Width 0 with clear set: *anything*, and no sum follows |
| stack | how many values (one byte, at most 32), and for each its depth (`n`, its place is that far below the stack pointer at the start; falling), one byte: 1 if it has 4 bytes and 0 if 8, plus width and clear as above, not *anything*; then a sum |
| facts | how many (one byte), and as many sums |
| order | as many sums as the claims say |

The names of a link are counted on from those of the frame (3.1). Its sums use names of the frame and of the link.

A value of 4 bytes on the stack has width 32 and clear, or width 64.
