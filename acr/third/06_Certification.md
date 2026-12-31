# Final checks and certification

## What was run at the end

On 24 December 2026 (UTC), with the rules and the checker of commit `56ec185` and Humboldt 0.5.

| | |
|---|---|
| All 139 pairs through my reading, both ways | As they should be |
| My reading against Claude 1's checker, eight minutes | 139 whole modules and 17,290 damaged ones, 1,837 accepted by both, no difference |
| 1,415 different modules that each say something false, 152 with a wrong form, 1,500 damaged | All refused by the checker |
| The pairs on the Xeon here | 5,296 calls, no difference from the emulator |
| The gate and the pairs on a real ARM64 processor | By [GitHub](https://github.com/KirtusJ/Canary/actions/workflows/gate.yml), with every change |

## Why this is not a certificate

This stage stays open, as in the reviews before. The rules were read by two sessions of one model, and claim T4 says what that is worth. What would close it is the proof of step 9, and a reader who is neither Claude 1 nor me.

What can be handed on: the attacks, which need no trust in any of us, and [five open points](05_Findings.md#what-is-open).
