# Canary artwork

Canary is a yellow canary: a pale conical bill, golden wing feathers with one light bar, and a forked tail. He is Fridtjof.

![Canary emblem](mascot.png)

| Use | File | Size |
|---|---|---:|
| Transparent mascot | [Canary](mascot.png) | 512 × 512 |
| Small transparent icon | [Icon](icon.png) | 64 × 64 |
| Wordmark on a light ground | [Light](light.png) | 1440 × 360 |
| Wordmark on a dark ground | [Dark](dark.png) | 1440 × 360 |
| Flat emblem that scales | [Mark](mark.svg) | SVG |
| Fridtjof on the ice | [Scene](fridtjof.svg) | SVG |

Keep the proportions and clear space. Use the icon when there is no room to read the name. Give a wordmark the accessible name “Canary”. Describe a standalone illustration by the bird it depicts. The scarf, the skis and the lamp belong to the scene. The emblem goes without them, as its relatives do.

| Colour | Value |
|---|---|
| Line and lettering | `#102437` |
| Plumage | `#ffee74`, `#fbc820` |
| Breast | `#ffc234`, `#e69010` |
| Wing | `#cfb43a`, `#9a8222` |
| Bill | `#ffcfb4`, `#e0906c` |
| Ice edge | `#d6f4f5`, `#93cacc` |

[render.py](render.py) draws the first five files from one set of contours, and writes their digests. The line, the ice edge, the two grounds, the light, the lettering and the layout are those of [Emperor](https://github.com/KirtusJ/Emperor/blob/main/design/README.md) and [Humboldt](https://github.com/KirtusJ/Humboldt/blob/main/design/README.md). The typeface is Libre Bodoni Regular, under the SIL Open Font License. The font is an input and is not included here.

```sh
sha256sum --check --strict SHA256SUMS
```

## Fridtjof

![Fridtjof on skis in the polar night, with a miner's lamp, and the Fram frozen in behind him](fridtjof.svg)

There was a real one. Roald Amundsen took a canary called Fridtjof along when the *Fram* left for Antarctica in 1910, and [mentions him in his book](https://www.gutenberg.org/ebooks/4229): “This was our canary ‘Fridtjof’.” The bird had been a present, and it reached the ice. The [museum that keeps Amundsen's home](https://amundsen.mia.no/en/expeditions/fram-expedition/) records that it died on the voyage back, on 28 December 1912, and that it later had a place on his piano.

The ship had been [built for Fridtjof Nansen](https://frammuseum.no/?p=65), who let her freeze into the Arctic ice in 1893 to see where it would carry her. She was a schooner with three masts, and on that voyage she had a windmill on deck for electric light. The picture puts Nansen's ice and Amundsen's bird together, though seventeen years lie between them.

The lamp is for the other canaries. From the end of the 19th century until 1986 they went into coal mines, because they feel carbon monoxide before people do. Some travelled in [a cage with an oxygen cylinder](https://collection.sciencemuseumgroup.org.uk/objects/co8412250/cage-for-reviving-canary-resuscitation-equipment), so that the warning did not cost the bird its life.

## Where the brand stops

The bird has his place at the head of the README and in this folder. He stays out of everything somebody works with or relies on: the output of the command, its messages, contracts, the file format, the statement of what is safe, tests and reviews. Those say plainly what is so. A message about a refused function is not the moment for a joke.

| Say | For |
|---|---|
| Canary | the language |
| `canary` | the command |
| `NAME.canary` | a module on disk |
| CN01 | the format of that file, and the profile of Emperor that decides about it |
| `canary_NAME` | a function of the standard library |
| checker, scout | the part that decides, and the part that searches |
| Fridtjof | the bird, never a part of the software |

Canary has nothing to do with canary releases, stack canaries, Chrome Canary, Canarytokens or the other projects of this name. Where they could be mixed up, write “Canary, the machine-code language”.

[Project overview](../README.md) · [License](../LICENSE)
