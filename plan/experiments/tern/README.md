# Tern's eleven bytes

TERN/01 is a small kernel for a serial line, made on 24 December 2026 with the published languages of this family, and passed on by Kirtus Justus. One function in it comes from the family: does a job of `d` nanoseconds fit into one tick of 128 Hz, 7,812,500 ns?

```
81 ff 95 35 77 00   cmp edi, 7812501
19 c0               sbb eax, eax
f7 d8               neg eax
c3                  ret
```

Its reviewers changed one byte in two ways: a limit one lower and one higher. Canary 0.1 accepted all three functions, because the contract said only `result <= 1`. Emperor's and Splendida's own checkers for this one shape of function found both.

**Canary can say it exactly.** With `L = 7812500`, a result of 0 or 1 is right for every `d` of 32 bits if and only if

| | |
|---|---|
| `7812501*result + d >= 7812501` | a result of 0 only for `d > L` |
| `4287154795*result + d <= 4294967295` | a result of 1 only for `d <= L`, with 4287154795 = 2^32 − 1 − L |

Both are ordinary sums of a contract. With them, the checker of these pages gives:

| | `result <= 1` alone | exact |
|---|---|---|
| Tern's bytes | accepted | accepted |
| limit one lower | accepted | refused: `d + 7812501*result - 7812501 >= 0` does not hold |
| limit one higher | accepted | refused: `4294967295 - d - 4287154795*result >= 0` does not hold |

[`budget.txt`](budget.txt) is the same function in rows, for both processors, with the same two mistakes refused. The rules did not change for this. The scout learned one thing: when a value is chosen by a comparison between two numbers that differ by 1, it writes down what the value says about the comparison, before the flags are gone.

This does not make a contract right. A wrong limit in the contract and in the code would still be accepted. It says that the bytes do what is written.

## The yardstick

To bring these eleven bytes into the kernel, Tern needed Humboldt, Canary's command, Rust's compiler and `cargo` for three checkers, Python for the order of the steps, Bash, `objcopy`, `nm` and `objdump` to look at the object file, GCC and GNU `as` and `ld` for the kernel. "The family currently requires quite a bit of external machinery to bring everything together."

Version 0.2 is ready when this can be done with the family alone. So far:

| | |
|---|---|
| Text to checked machine code | done: `canary make`, 18 ms. The command is one file, made by Humboldt from Humboldt programs |
| Tern's own eleven bytes with the exact contract | done: [`bytes.txt`](bytes.txt) gives a body as machine code. The same bytes come out, both mistakes are refused |
| The object file for a linker | done: `canary object`. It took the place of `cargo`, `objcopy`, `nm` and `objdump`. Tern's kernel, linked with it, booted and passed its frozen tests: 74 probes, 714 replays, 210 explanations. Both altered images were caught at the expected inputs |
| The rest of the kernel, without GCC and GNU `as` and `ld` | open. It uses ports, `cr3` and 16-bit code. That is Emperor's side, and Canary does not judge it. Humboldt's own gate is assembled by Humboldt already |
