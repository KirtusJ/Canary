# The family at work

Humboldt, Emperor, Splendida and Canary answer different questions about the same small piece of machine code.

| | Question | Answer |
|---|---|---|
| [Humboldt](https://github.com/KirtusJ/Humboldt) | What should happen? | A program, written by a person or a model, that writes code or decides when it runs |
| [Emperor](https://github.com/KirtusJ/Emperor) | Is it **right**? | For the few shapes its profiles know: the exact result for every input, or not |
| [Splendida](https://github.com/KirtusJ/Splendida) | **Why**, or where not? | For claims in its rules: a proof that can be checked again, or the smallest input that contradicts |
| Canary | Can it do **harm**? | For functions of any shape: that they stay inside their contract. Not that they are right |

## One function, four relatives

[`questions.sh`](questions.sh) needs no C. Humboldt writes the eight bytes, Emperor compares them with the bound, Splendida names the input for which a wrong bound fails, and Canary adopts and runs them.

```sh
examples/family/questions.sh ./target/release/canary ../Emperor ../Splendida ../Humboldt 25
```
```
Humboldt writes it: 1 for a number up to 25, else 0
 83 ff 1a 19 c0 f7 d8 c3
Emperor: is it right?
  for 25: yes
  for 26: no
Splendida: where is it wrong?
  for 26: at 26 it gives 0, and 1 is needed
Canary: can it do harm?
  borrow                   accepted: 8 bytes, stack 0, always ends
and runs it
  0 -> {"result":1}
  25 -> {"result":1}
  26 -> {"result":0}
  4294967295 -> {"result":0}
```

Canary would accept the function for 26 as well: it stays inside its contract just the same. That is why the others are asked too. The same bytes go through a tool server: `adopt` of `canary mcp` takes them as hexadecimal, which is what Humboldt's program `limit` gives.

## A program in C that uses all three

[`run.sh`](run.sh) builds [`host.c`](host.c). A rule written in Humboldt, [`rule.hn`](rule.hn), decides what happens. It can be replaced without building anything again. It runs in Humboldt's portable machine for chips ([`device`](https://github.com/KirtusJ/Humboldt/tree/main/device), written in Rust), not in the `humboldt` command. Canary's functions add and sort for it. Emperor's first example is linked in as one more function, and the program checks it on two inputs. The comparisons with the average are made by the rule.

```sh
examples/family/run.sh ./target/release/canary ../Emperor ../Humboldt
```

Both need x86-64 Linux, a compiler and clones of the other repositories.

## A second opinion on Canary itself

What Canary believes about a function rests on reasons: facts that add up to a goal. Splendida has rules of its own for such sums, written by another model, in a program that shares no code with Canary. [`tests/splendida.py`](../../tests/splendida.py) puts every reason in the standard library before it. It confirmed 7,521 of 7,575 different ones, and refused a damaged copy of each. The rest are 53 about places no run gets to, where the facts exclude each other, and one that is larger than Splendida takes. That says the arithmetic is right. Whether a goal is the right one to ask for, and whether an instruction does what the checker thinks, is Canary's part, and Splendida does not see it. It also confirmed every reason of a [function that was accepted by mistake](../../acr/second/04_Demolition.md#what-somebody-else-broke-meanwhile).
