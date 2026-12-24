# Initial external grounding

The [claims](Claims.md) were committed first. Then the outside was looked at, on 24 December 2026 (UTC).

## The bird, the ship and the mines

| What is said | What the sources say |
|---|---|
| Fridtjof is named after Nansen and Amundsen | There was a canary Fridtjof on board the *Fram*. Amundsen mentions him in [*The South Pole*](https://www.gutenberg.org/ebooks/4229). The [museum of his home](https://amundsen.mia.no/en/expeditions/fram-expedition/) records the gift in 1910, the arrival in Antarctica and the death on the way back, on 28 December 1912. The repository did not mention him |
| A ship with three masts, frozen into the ice | The *Fram* was a [three-masted schooner](https://frammuseum.no/?p=65) with a windmill for electric light. The drawing gave all three masts the crossed yards of a square-rigged ship |
| Miners took canaries along because they noticed first | True of carbon monoxide, in Britain until [December 1986](https://www.smithsonianmag.com/smart-news/story-real-canary-coal-mine-180961570/). There were cages that [revived the bird with oxygen](https://collection.sciencemuseumgroup.org.uk/objects/co8412250/cage-for-reviving-canary-resuscitation-equipment) |
| A canary is yellow | The domestic one, by breeding. The wild one is [yellow-green, with a pale bill and a forked tail](https://ebird.org/species/comcan/FR-OCC) |

## The name

| Who else | How close |
|---|---|
| [`c-bj/canary`](https://awesome.ecosyste.ms/projects/github.com%2Fc-bj%2Fcanary), begun in 2022 | Calls itself a programming language. I saw only a listing of it, not the project |
| [`SaguiTech/Canary`](https://github.com/SaguiTech/Canary) | Another syntax for PHP, four stars |
| `canary` on [crates.io](https://crates.io/crates/canary), npm and PyPI | All taken, by a network library, a music streamer and a web tool. A package needs another name |
| [Thinkst Canary](https://canary.tools) and Canarytokens | Commercial security products that call themselves tripwires, with [trademark filings](https://trademarks.justia.com/owners/thinkst-applied-research-pty-ltd-4468209/) for software in IT security |
| Canary releases, stack canaries, Chrome Canary | Common words in the same trade |

Canary, a bird and a tripwire together are close to what Thinkst sells. Whether that matters in law is a question for a lawyer. For the brand it means: do not lead with "tripwire", and say "the machine-code language" where there is room for doubt.

## The family

Emperor, Humboldt and Splendida share four files (`mascot.png`, `icon.png`, `light.png`, `dark.png`), two grounds, one typeface at one size on one line, a way of drawing in raised enamel, and a README that begins with the wordmark and has its claim as the title. Humboldt's `render.py` gives its emblem and icon again byte for byte here, so the way of drawing could be taken over and not imitated.

Splendida matters for more than its looks. Its [rules for inequalities](https://github.com/KirtusJ/Splendida/blob/main/docs/order.md) check that a sum of premises proves a goal. That is what a reason in Canary is. Its acknowledgements say that Codex wrote them. So there is a second checker for the arithmetic under Canary, by another author, that nobody had asked.

## Numbers in JSON

[ProtoJSON](https://protobuf.dev/programming-guides/json/) writes 64-bit integers as texts, and the values JSON has no numbers for as `"NaN"`, `"Infinity"` and `"-Infinity"`. Canary did the first and now does the second.

## What "mission-critical" means to those who certify

Canary should be prepared for work where a mistake is expensive. Two standards say what that takes for a tool that checks:

- In avionics, a tool that [could fail to detect an error](https://www.rapitasystems.com/do-330) has to be qualified, at level 5 or 4 depending on what is left out because of it. That asks for stated requirements of the tool, tests against each of them, and a controlled configuration.
- For cars, [ISO 26262](https://blogs.sw.siemens.com/verificationhorizons/2022/04/13/clearing-the-fog-of-iso-26262-tool-qualification/) asks whether a tool could introduce or miss an error, and how likely that would be noticed. A tool with little confidence needs more evidence.

Canary has more of this than most projects of its age: rules with a comment each, a test that breaks every rule, a proof for a part. It lacks what no author can supply alone: requirements that somebody else wrote, and somebody else who tested against them.
