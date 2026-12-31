# Fram

A game with five functions in machine code, made by somebody else with Humboldt, Emperor, Splendida and the Canary of 0.1. The user sent it as an example to check against. It was read as data; nothing of its own claims was taken over.

- Its two Humboldt programs compile with Humboldt 0.5 to the bytes that came with them (919 and 662). The eight routes that `fram_helm` finds were compared with a search of their own: valid and shortest.
- `kernels.txt` holds the five functions as bare bytes with a head. No facts were given. The checker accepts all five, and says that they always end. 1.2 seconds.
- `ridge_buggy` is among them on purpose, and is accepted rightly: it reads only what it may, and it ends. But it counts wrong. For `~~#` it says 0 where 1 is right, and it differed in 21,293 of 200,000 random texts; `ridge_scan` in none. That is no question for Canary. Splendida answers it, with this very state and byte.

So a function can be safe and wrong, and each of the two answers is worth having. One command should give both: see "Joining the four" in [the plan](../../07_Work.md).

## The same game in WebAssembly (`FramWasm`)

A second example, from the same author: the game's logic in Humboldt programs, and a small WebAssembly machine that is itself written in Humboldt. What was checked:

- Every text compiles with Humboldt 0.5 to the same bytes that came with it, the `.hb` files and the `.wasm` file.
- 8,100 calls, some of them with a damaged state of the game: the machine in Humboldt gives what V8 in Node gives, each time.
- `humboldt serve` plays the game as described.

A first comparison showed differences. That was a mistake in the harness here, which changed an array after it had noted it, and not one of the example.

## The game with its logic in checked machine code (`FramCanary`)

A third example. Eleven functions, written in Rust, hold the whole logic. The author had them accepted by Canary 0.1. They came as bare machine code with a contract each: 4096 bytes that may be read and written.

**Canary 0.2 gets only the bytes and the contracts.** At first it explained 7 of 11. The other four showed four gaps in the list of instructions and the rules, and several mistakes in how the scout looks for reasons. Today it explains all eleven and shows that each ends. They are a test now: [`tests/compiled`](../../../tests/compiled/README.md). The whole engine is one module of 16 KB, and the checker needs 43 ms for it.

**Without a server of 21 MB.** `canary humboldt engine.canary humboldt -o fram` builds ten of the eleven into a humboldt command, and a Humboldt program calls them: `host(5, "fram_step_move", memory, 2)`. The eleventh takes four values, and Humboldt hands over three at most.

**One function says more than it can.** `fram_forge_sp01(limit, imm8)` answers whether `48 83 f8 imm8` with "below" says the same as `x <= limit` for every u32 x, and gives the least x where it does not. Against exact arithmetic, 25 of 397 chosen questions get a wrong answer. All of them have a limit close to 2^32:

| limit | imm8 | answer | right |
|---|---|---|---|
| 4294967295 | 0 | the same for all x | wrong at x = 0 |
| 4294967295 | 40 | wrong at 0 | wrong at 40 |
| 4294967167 | 128 | the same for all x | wrong at 4294967168 |

`limit + 1` becomes 0 at 2^32 - 1, and the instruction compares 64 bits, so a byte from 128 on means a number just below 2^64 and not just below 2^32. The game only asks about the limit 40, and there every answer is right.

This is a good example of what *accepted* means and what it does not. Canary accepts this function, and rightly: it touches no memory and always ends. Whether it proves what it says is another question. In the family that is the question for Splendida.
