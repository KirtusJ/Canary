# For the Claude that works on Canary

The session under the moniker **Claude 1** has the whole family in its care. What was asked for, the rules that Kirtus Justus set, how to work and where everything stands is written in one place, so that it cannot say different things:

- [CLAUDE.md of Tailorbird OS](https://github.com/KirtusJ/Tailorbird-OS/blob/main/CLAUDE.md): the standing instructions
- [NOTES.md there](https://github.com/KirtusJ/Tailorbird-OS/blob/main/NOTES.md): the state of all repositories, next steps, known mistakes

**Claude 2** is another session and works in branches `claude-2/…`. Look at its pull requests before you change the same files.

## Only here

- `main` is version 0.1.2, in Rust. Version 0.2 is built on `foundation`, and what is newest and not fully judged on `compiled`. The library in rows is on `library`.
- Version 0.2: the rules are text (`rules/`), the checker, the scout, the translator and the command are Humboldt programs (`tools/`), the judges are Python and C and share no code with them (`attacks/judges/`). `plan/` has the design and its critics.
- A change of the rules begins in `rules/`. Then the checker, then the second reading in `attacks/judges/rules.py`, `walk.py` or `processors.py`, then the judges: `lies.py`, `stale.py`, `both.py`, `meaning.py`, `command.py`, `calls.py`. How to start them stands in `.github/workflows/tests.yml`.
- Make the command with `tools/dev/build.sh`. Its own tests: `humboldt run tests/command.txt =./canary =./humboldt --read . --allow commands --steps 100000000000`. The last line has to say `0 wrong`.
- The Humboldt it is tested with is pinned by its commit in `.github/workflows/tests.yml` (twice) and `gate.yml`.
