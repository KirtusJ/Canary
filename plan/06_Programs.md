# Programs, memory and workers (draft)

0.1 had functions. A program needs more: memory that exists for a while, an order, workers, and a border to the outside. All of it stands in one place, the **manifest**, which is the master header of the first notes. It is a table, not code, and the checker reads it before anything runs.

## Everything is a box

A piece of memory has a place, a width and a life. A worker that uses it does so in one step of the program, in one lane. So there is a graph in place, lane and time, and it is not a picture: it is what keeps a program safe.

1. A piece lies inside the memory of the program, at a multiple of the size of its elements.
2. Two pieces may share a place only if their lives do not touch. The stacks of the workers are pieces too.
3. A use lies inside its piece and inside its life, and with the same promise about elements.
4. In one step, two workers may meet at a place only if both only read, or both use it as shared cells.
5. Between two steps everything one worker wrote is there for all others, also on ARM64, where that has to be said to the processor.
6. A piece with a promise about its elements is filled with zeros whenever its life begins.

Then nothing is used after its end, nothing overlaps, and no two workers race for the same bytes. The rules 2 to 4 were compared with a simulation that marks every byte at every step: 200,000 random plans, 53,160 of them safe, and not one judged differently. A critic then found what my plans had never tried, a piece beyond the end of the memory and a shared cell across the border of two lines of the processor. Both are in rule 1 now.

## The manifest

```
program count
  memory 1048576
  workers 4
  doors files from host: read_file

  pool text:  u8[900000]                through count
  pool tally: u64[4 * 256]              from count through add
  pool list:  u32[1000] below 1000

  step load:   n = load(files, text)        else stop
  step count:  lanes 4: count_bytes(text[lane of 4], tally[lane])
  step add:    add(tally)
```

- **Pools have a fixed number of elements.** What is not known before is bounded before.
- **Places are worked out** by a tool that packs boxes, so that pieces whose lives do not touch share memory. The checker only looks at the result.
- **`from` and `through` are the first and the last step** of a life, both included. That is the header and the footer: a pool begins where it is declared and ends where its line says.
- **`text[lane of 4]`** cuts a piece into four that do not overlap. The checker shows for each lane that the function's contract is kept, because the last part can be shorter.
- **Links between pools** are places in another pool, held by `below`. A pool of nodes and a pool of links is a graph. A table with a column of places in another table is a relation. Neither needs an engine, and the graph of the program and the graphs in its data have nothing to do with each other.
- **A lane that fails ends the program,** never only the step.

**Going round.** A group of steps can repeat while a function says so. That is a server, a game, or a file read in parts. A life either covers the whole group or lies inside one round, and then begins anew in each. A repeated group needs no promise to end; the steps in it do.

## Files, chunks, and the index

A larger program has several files. The manifest is the index. Another file begins with what it takes from others, name by name, and gives only what it declares. Nothing is pasted, and nothing comes along that was not asked for.

A chunk is one function, or one pool. The tool starts at the manifest and fetches what is reached, and nothing else. The arrows between chunks are calls and uses. The order in the finished module follows from them: every function stands after those it calls.

A chunk that was checked once is known by its SHA-256, with its reasons beside it. As long as its bytes and the contracts it uses are the same, nobody has to search for reasons again. The checker still looks at everything, because that takes milliseconds.

## Workers

A step begins, its lanes run at the same time, and the next step begins when all have finished. That is all there is. What it cannot say:

- **A pipeline** whose stages run at the same time for hours. For that there are queues made of shared cells, as in 0.1: a queue copies numbers, and a number can be a place in a pool. That the place is then used by one side only is an agreement the checker does not see. This is the hardest open question on this page.
- **Deadlock, and order.** Free of races does not mean right. [SPARK](https://docs.adacore.com/spark2014-docs/html/ug/en/source/concurrency.html), which has allowed tasks to share only protected objects for many years, says the same of itself.

## Places that went stale

A place in a pool can go stale: the element was given back and used again. Memory stays safe, because every place is a valid one, but the program is wrong. Pools can keep a number for each element that counts how often it was given out, and a handle carries it. Such numbers run out, with 32 bits after four billion uses of one element. The library then retires the element.

## What holds it together

The container is the manifest plus what the host is willing to give. The host reads the manifest first. If it asks for more memory, more workers or a door the host does not open, nothing starts. In a kernel or in firmware, the same table says how much to reserve.

**The tripwire** stays. The fingerprint of the code is compared when it is loaded and at the end of every step. If something happens that the checker had excluded, the program stops, says so, and does not go on. People come first, then data that cannot be replaced, hardware, permissions, what the user wants, software, and last the language.
