# Tools, in Humboldt

The checker of [the rules](../rules/README.md) and what will feed it. Being built. What has attacked it so far is in [attacks](../attacks/README.md).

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
| `command` `parts` `line` `sha` `help` | the `canary` command: it runs the others, each in memory of its own and without any power, and turns a refusal into a line of your text and a sentence |
| `show` `object` `module` | what a module promises, read from the module itself, as text or for C. An object file for a linker |
| `call` | reads values from the command line, tests what the contract asks for, and afterwards everything that was promised |
| `humboldt` `into` | a humboldt command with the functions of a module in its archive |
| `build` | puts all of it into one file |

```
humboldt run tools/build.txt --read . --allow programs --allow log --output archive
humboldt run HUMBOLDT/src/build.hb archive --read HUMBOLDT/src --allow programs --output canary --executable
./canary make file.txt -o file.canary
./canary show file.canary
./canary call file.canary NAME VALUES...
humboldt run tests/command.txt =./canary =humboldt --read . --allow commands --steps 100000000000
```

The first two lines take a fifth of a second and need nothing but the `humboldt` command and its `build.hb`. The result is one file of 1.4 MB: 5 KB of it is Humboldt's gate, which is assembly, and the rest is made from the texts in this folder, the page and the two lists of instructions. Before a tool runs, Humboldt's receiver looks at its machine code, so nobody has to trust the translator either. No Rust, C, Python or shell takes part.

They need Humboldt 0.6, for now its branch `functions`: `canary call` and `canary humboldt` use what the gate can do there.
