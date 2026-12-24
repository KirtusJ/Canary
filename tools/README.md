# Tools, in Humboldt

The checker of [the rules](../rules/README.md) and what will feed it. Being built; nothing here has been attacked yet.

| | |
|---|---|
| `number` `state` `steps` `walk` | pages 1 to 5 of the rules, one library each |
| `x86` `arm` | page 6 |
| `table` | makes the two lists of instructions into bytes |
| `check` | the checker: a table and a module in, *accepted* or a rule and a place out |
| `answers` | finds reasons. It holds no rules: the checker asks through `want(s, what)`, and what it answers is checked like anything else |
| `fill` `try` | writes the answers into a module without them |
| `scout` | finds the rest from machine code alone: links, what holds at each, a number that falls. It walks with the checker as a library and drops every guess that does not follow |
| `words` `head` `rows` | rows to machine code for both processors, one row after the other, and contracts to bytes. With numbers, memory, calls, vectors, fractions, constant tables, shared memory and doors. [One page](PAGE.md) |

```
humboldt run rows.hb file.txt =1 --output draft                       1 is x86-64, 2 ARM64
humboldt run scout.hb table.bin draft --output file.canary
humboldt run check.hb table.bin file.canary
```

They need the Humboldt of the branch `canary`: `add64`, `mul64`, `high64`, `below64`, `stop`.
