# The family at work

Emperor, Humboldt and Canary answer different questions about the same small piece of machine code.

| | Question | Answer |
|---|---|---|
| [Humboldt](https://github.com/KirtusJ/Humboldt) | What should happen? | A program, written by a person or a model, that writes code or decides when it runs |
| [Emperor](https://github.com/KirtusJ/Emperor) | Is it **right**? | For the few shapes its profiles know, the exact result for every input |
| Canary | Can it do **harm**? | For functions of any shape, that they stay inside their contract. Not that they are right |

## One function, three questions

[`three.sh`](three.sh) needs no C. Humboldt writes the eight bytes, Emperor compares them with the bound, Canary adopts and runs them.

```sh
examples/family/three.sh ./target/release/canary ../Emperor ../Humboldt 25
```
```
Humboldt writes it: 1 for a number up to 25, else 0
 83 ff 1a 19 c0 f7 d8 c3
Emperor says whether it is right
  for 25: yes
  for 26: no
Canary says whether it can do harm
  borrow                   accepted: 8 bytes, stack 0, always ends
and runs it
  0 -> {"result":1}
  25 -> {"result":1}
  26 -> {"result":0}
  4294967295 -> {"result":0}
```

Canary would accept the function for 26 as well: it stays inside its contract just the same. That is why Emperor is asked too. The same bytes go through a tool server: `adopt` of `canary mcp` takes them as hexadecimal, which is what Humboldt's program `limit` gives.

## A program in C that uses all three

[`run.sh`](run.sh) builds [`host.c`](host.c). A rule written in Humboldt, [`rule.hn`](rule.hn), decides what happens. It can be replaced without building anything again. Canary's functions add and sort for it. Emperor's first example is linked in as one more function.

```sh
examples/family/run.sh ./target/release/canary ../Emperor ../Humboldt
```

Both need x86-64 Linux, a compiler and clones of the other two repositories.
