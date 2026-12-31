# Initial external grounding

The [claims](Claims.md) were committed first. Then the outside was looked at, on 24 December 2026 (UTC).

## Can two checkers from one text vouch for each other?

| Source | What it says | What follows here |
|---|---|---|
| [Knight and Leveson, 1986](https://doi.org/10.1109/TSE.1986.6312924) | 27 programs were written separately from one specification. Their mistakes fell together more often than independence allows | Two witnesses are worth less than twice one |
| [Ron, Baudry and Monperrus, 2026](https://arxiv.org/abs/2606.20158) | The same task given to coding agents: 429 cases failed together where 115 were expected. A vote of three still failed less often than one alone, on average 131 times against 387 | The second one helps, and its agreement is no proof |
| [Kim, Garg, Peng and Garg, 2025](https://arxiv.org/abs/2506.07962) | Two language models that are both wrong give the same wrong answer in about 60 of 100 cases, where chance gives 33. More often if they come from one maker | Fresh sessions of one model are the worst case. Claim T4 asks how bad it is |

## What do others do about places that cannot be reached?

The Linux kernel has a checker for machine code as well, for eBPF. Its ranges could become empty, a smallest value above the largest, and it went on with them. [Vishwanathan, Narayana and Nagarakatte](https://arxiv.org/abs/2611.23584) describe the repair: notice it and leave the path. The rules of CN02 had the same place in [1.4](../../rules/1_Numbers.md). An empty range proves everything, so it must arise only where nobody gets. One wrong sentence about a flag was enough to make one arise where somebody does ([04](04_Demolition.md#the-text)).

## What do the processors say?

| Question | Source | Answer |
|---|---|---|
| Does `bextr` set the sign flag? | [Intel's description](https://www.felixcloutier.com/x86/bextr) | It leaves it undefined. The rules said it holds the sign of the result |
| Does an ARM64 `ands` compare with 0? | Arm's manual, and qemu | It clears the carry, a comparison with 0 sets it |
| Which registers does a signal bring along? | Linux, [`sigcontext.h` for arm64](https://github.com/torvalds/linux/blob/master/arch/arm64/include/uapi/asm/sigcontext.h) | All general ones, the vectors and the two for fractions. Not `tpidr_el0`. The small gate is built on this |

Documents were asked first, then real processors: a Xeon here, a Neoverse V3 and a Neoverse N2 at GitHub, and whatever x86-64 GitHub gave.
