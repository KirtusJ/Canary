# Tools, in Humboldt

The checker of [the rules](../rules/README.md) and what will feed it. Being built; nothing here has been attacked yet.

| | |
|---|---|
| `number` `state` `steps` `walk` | pages 1 to 5 of the rules, one library each |
| `x86` `arm` | page 6 |
| `table` | makes the two lists of instructions into bytes |
| `check` | the checker: a table and a module in, *accepted* or a rule and a place out |
| `answers` | finds reasons. It holds no rules: the checker asks through `want(s, what)`, and what it answers is checked like anything else |
| `try` | fills the answers into a module without them |

They need the Humboldt of the branch `canary`: `add64`, `mul64`, `high64`, `below64`, `stop`.
