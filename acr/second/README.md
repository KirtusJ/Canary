# Second Adversarial Claim Review of Canary

The [first review](../README.md) asked whether the checker can be trusted. It was written by the author of Canary. This one asks about everything around it: the brand, what is said in public, the edges of ordinary use, and the family of Emperor, Splendida and Humboldt. It was made by Claude 2, a second session of the same model, on 24 December 2026 (UTC). It follows [Adversarial Claim Review](https://github.com/KirtusJ/acr-protocol) by Kirtus Justus.

| Stage | Document |
|---|---|
| Claims and attacks, frozen before anything was run | [Claims.md](Claims.md) |
| Initial external grounding | [01_Grounding.md](01_Grounding.md): the bird, the name, the family, and what "mission-critical" asks for |
| Steelman | [02_Steelman.md](02_Steelman.md) |
| Strawman | [03_Strawman.md](03_Strawman.md) |
| Proposed demolition | [04_Demolition.md](04_Demolition.md): what broke, in use, in words, in the brand and in my own tests |
| Findings and limitations | [05_Findings.md](05_Findings.md): twenty verdicts, corrections, and what comes next, each with a test |
| Final checks and certification | [06_Certification.md](06_Certification.md): what was run, and why this stage stays open |

It looked at version 0.1, commit `3f63615`. Version 0.1.1 arrived while it was being finished, and the numbers are from both together.

In short: the part around the checker gave wrong answers in ordinary use, and was repaired. The checker was left as it is, and got a second witness for its arithmetic. That it had a hole elsewhere was found by [somebody else](04_Demolition.md#what-somebody-else-broke-meanwhile) at the same time, and showed how far such a witness can see.
