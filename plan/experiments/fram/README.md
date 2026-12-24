# Fram

A game with five functions in machine code, made by somebody else with Humboldt, Emperor, Splendida and the Canary of 0.1. The user sent it as an example to check against. It was read as data; nothing of its own claims was taken over.

- Its two Humboldt programs compile with Humboldt 0.5 to the bytes that came with them (919 and 662). The eight routes that `fram_helm` finds were compared with a search of their own: valid and shortest.
- `kernels.txt` holds the five functions as bare bytes with a head. No facts were given. The checker accepts all five, and says that they always end. 1.2 seconds.
- `ridge_buggy` is among them on purpose, and is accepted rightly: it reads only what it may, and it ends. But it counts wrong. For `~~#` it says 0 where 1 is right, and it differed in 21,293 of 200,000 random texts; `ridge_scan` in none. That is no question for Canary. Splendida answers it, with this very state and byte.

So a function can be safe and wrong, and each of the two answers is worth having. One command should give both: see "Joining the four" in [the plan](../../07_Work.md).
