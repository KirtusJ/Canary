# Tools, in Humboldt

Canary 0.2.0-alpha: the checker of [the rules](../rules/README.md) and what feeds it. What has attacked it so far is in [attacks](../attacks/README.md).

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

They need Humboldt 0.6 or later: `canary call` and `canary humboldt` use what the gate can do there.

## Known limits

None of these lets anything bad through: the checker refuses, or a tool stops.

- The translator has fixed tables. A function can have up to 511 links, about 2,100 jumps and about 64 KiB of code, and a text up to 4,096 functions. Beyond that it says "canary has a mistake: one of its tools stopped with reason 33" ([issue 15](https://github.com/KirtusJ/Canary/issues/15)).
- The scout can give up on a very long honest function and name a reason that is not the real one. Split the function.
- A module does not say for which rules it was made. One that an earlier state of the rules accepted can be refused now ([issue 13](https://github.com/KirtusJ/Canary/issues/13)). Make it again.
- It has no `adopt` for object files. A function from a compiler goes in as bytes: `on x86-64` and its code. It [accepts fewer of them](https://github.com/KirtusJ/Canary/issues/16) than 0.1.
- `canary humboldt` leaves functions out that want memory of a fixed size above 65,535 elements ([issue 14](https://github.com/KirtusJ/Canary/issues/14)).
