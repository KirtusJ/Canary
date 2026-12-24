# Machine code that a compiler made

Eleven functions of a game, *Fram · The Four Watches*, which came in as an example. Its author wrote them in Rust and gave each a contract: 4096 bytes that may be read and written. Here stand the bytes that the compiler made, each with that contract as a head. `canary make` gets nothing else: what holds at each link, and why every loop ends, the scout has to find by itself.

```
for f in tests/compiled/fram_*.txt; do ./canary make $f; done
```

Ten are accepted and always end. `fram_fill_map` is not: it uses `movzx ebx, ah`, and the list of instructions does not have it yet. `fram_emperor_sonar-1` is the same text compiled in another way, with a loop that takes six steps at once.

What *accepted* says: whatever is in the 4096 bytes and the registers, the function touches only them and its own stack, and returns. It does not say that the game's rules are right.
