# Programs, memory and workers (draft)

0.1 had functions. A program needs more: memory that exists for a while, an order, workers, and a border to the outside. All of it stands in one place, the **manifest**, which is the master header of the first notes. It is a table, not code, and the checker reads it before anything runs.

## Everything is a box

A piece of memory has a place, a width and a life. A worker that uses it does so in one step of the program, in one lane. That is the graph in three dimensions and time, and it is not a picture: it is the rule that keeps a program safe.

1. Two pieces of memory may share a place only if their lives do not touch.
2. A use lies inside its piece and inside its life.
3. In one step, two workers may meet at a place only if both only read, or both use it as shared cells.

From these three it follows that nothing is used after its end, nothing overlaps, and no two workers race for the same bytes. They were compared with a simulation that marks every byte at every step: 200,000 random plans, 53,160 of them safe, and not one judged differently. Two versions with a rule bent were noticed.

The rules look at pairs of boxes. A program with 100 pieces and 300 uses has 50,000 pairs, which is nothing.

## The manifest

```
program count
  memory 1 megabyte
  workers 4
  outside read_file(name: read u8[n], n, out: write u8[m], m) -> i64 gives result <= m   stack 4096 ends

  pool text:  u8[900000]                  from load  until count
  pool tally: u64[4 * 256]                from count until end
  pool list:  u32[1000] below 1000

  step load:   read_file(...)
  step count:  each worker w: count_bytes(text[w of 4], tally[w of 4])
  step end:    add(tally)
```

- **Pools have a fixed number of elements.** What is not known before is bounded before.
- **Places are worked out** by a tool that packs boxes, so that pieces whose lives do not touch share memory. The checker only looks at the result.
- **`text[w of 4]`** cuts a piece into four that do not overlap. If a function's contract grows evenly with its length, the parts are in its contract too. 0.1 has that already.
- **Links between pools** are places in another pool, held by `below`. A pool of nodes and a pool of links is a graph, a table with a column of places in another table is a relation, and neither needs an engine.
- **The outside is listed**, with what is believed about it. A program that lists nothing stands alone.

## Workers

A step begins, its lanes run at the same time, and the next step begins when all have finished. That is all there is. What it cannot say:

- A **pipeline** whose stages run at the same time for hours. For that there are queues made of shared cells, as in 0.1: a queue copies numbers, and a number can be a place in a pool. That the place is then used by one side only is an agreement the checker does not see. *Open*, and the hardest question in this document.
- **Deadlock, and order.** Free of races does not mean right. SPARK, which has done this for thirty years, says the same of itself.

## Handles

A place in a pool can go stale: the element was given back and used again. Memory stays safe, because every place is a valid one, but the program is wrong. Pools can keep a number for each element that counts how often it was given out, and a handle carries it. Such numbers run out: with 32 bits after four billion uses of one element. The library says what it does then, which is to retire the element.

## What holds it together

The container is the manifest plus what the host is willing to give. The host reads the manifest first. If it asks for more memory, more workers or another outside function than the host has, nothing starts. Embedded in a kernel or in firmware, the same table says how much to reserve.
