# Acknowledgements

**Kirtus Justus** created Canary and named it, and its mascot, Fridtjof, after Fridtjof Nansen, Roald Amundsen and the canaries of the mines. A canary of that name [sailed on the *Fram*](design/README.md#fridtjof) in 1910. He set what it should be: a machine-first language that rests on Emperor, with an analyzer and no compiler, contracts that are explicit at all times, fixed arrays, no `unsafe`, no macros and no preprocessor, a graph that has a life and not only a shape, threads and workers, and a tripwire. He created [Adversarial Claim Review](https://github.com/KirtusJ/acr-protocol), which the review here follows, [Emperor](https://github.com/KirtusJ/Emperor) and [Humboldt](https://github.com/KirtusJ/Humboldt).

**Claude**, by Anthropic, grounded the idea in outside work, designed the rules and the file, wrote the checker, the scout, the library, the tests, the proof and the documents, attacked all of it, and drew the first bird.

**Claude 2**, a second session of Claude, made the [second review](acr/second/README.md), drew the emblem, the wordmarks and Fridtjof on the ice as they are now, and repaired what the review found around the checker. Other instances of Claude helped as a newcomer, an accountant, a cousin from Humboldt, and as viewers who were not told what they would see. They share a model with the author, so their agreement is no independent evidence.

Canary stands on the work of others. The idea that code can carry the reasons why it is safe is from George Necula and Peter Lee. Greg Morrisett and others gave machine code types, and Zhichen Xu, Barton Miller and Thomas Reps checked machine code that carried nothing. The Linux kernel does something like this every day with eBPF. [The grounding](acr/01_Grounding.md) names them and more, with what was taken from each. The queue in the library is after Dmitry Vyukov, SHA-256 is that of FIPS 180-4, and `canary_random` is xoshiro256** by David Blackman and Sebastiano Vigna.

gcc, clang and their authors wrote most of the machine code here. LLVM, Capstone, QEMU, Unicorn and Lean judged it.
