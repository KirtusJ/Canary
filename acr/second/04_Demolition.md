# Proposed demolition

What was tried, and what broke. All of it in commit `3f63615`, unless something else is said.

## What broke in use

**1. The sum of 1, 2 and 3 was 3e-323.** `canary call std canary_sum_f64 '[[1,2,3],3]'` took whole numbers in a list of fractions as bits. With `[1.5,2,3]` it gave 1.5. The function was right, the command gave it other bytes than the user meant, and the status was 0. The tool server for language models did the same. Written arrays came back as bits too: -1 as 4294967295, 0.75 as a number with 19 digits. Three of us found it separately. The cause lies deeper than the command. A module knows how large an element is, and not what it is.

**2. A promise nobody kept.** `"end": true` in a contract was passed over in silence, and so was `"need"`, `"Needs"`, `"ends": "true"`, `"out": 64`, and `needs` beside `functions`. An endless loop was accepted that a contract with `"ends": true` refuses. This breaks the one aim that was asked for in so many words: contracts that are explicit at all times.

**3. Refused, and gone.** `canary adopt … -o good.canary` replaced a good module with an empty one when everything was refused. `canary check` then said "0 functions hold", status 0.

**4. Headers that no compiler takes.** An input called `new`, `int`, `bool` or `NULL`, a copy whose inputs are called `to` and `from`, a comment with `*/` in it, or two contract files of the same name.

**5. Numbers that were cut.** 300 as `u8` became 44, and 9007199254740993 became …992.

**6. A contract nobody can keep** was accepted: with `"needs": ["1 <= 0"]` everything is true of a function.

**7. The smallest number.** -9223372036854775808 came back as a number and not as a text, because `abs` of it is itself. No reader had noticed. The new test did, on its first run.

Smaller: infinity and not-a-number were no JSON. A full disk ended in a panic. `header -o` wrote no file and said nothing. Several refusals led nowhere: "refused at 0x0: Contract", "-18446744073709551616 >= 0".

## What broke in words

**8. The table of the corpus mixed two ways of compiling.** The row for x86-64 was measured with plain `-O2`, the row for ARM64 with the recommended flags. Measured alike, both rows say 44 and 42. The mistake made Canary look worse than it is.

**9. Louder than the careful pages.** "Program and all" had 201 bytes: the code has, and the file has 9,000. "Safe to call" left out the caller, who has to keep the contract. "55 functions" are 54 on two of three machines. "All since about 2009" is true of Intel's large processors. The ring was offered to "any number of threads" and is for two. The example refused the *repaired* function as well, unless one guessed the flags.

**10. An aim half reached, and nobody says so.** The graph has a life, but in a module it is only the order of the functions and never ends. The tripwire is in Canary's own runner. A function linked into a program has none.

## What broke in the brand

**11. The artwork was not of the family.** A viewer who was shown eight birds put Emperor, Humboldt and Splendida together and left Canary out, 93 % sure.

**12. So was my first one, nearly.** The first emblem in the style of the family had dark wing feathers and a pale bar. One viewer took it for an American goldfinch first (45 against 40) at full size. Two later ones found the tail a loose stick and the wing a lattice. It was redrawn until neither was so. The last version is a canary first at every size, with 45, 66, 70 and 67 of 100 points from 16 to 512 pixels, and the goldfinch at 7 to 12.

**13. My viewers could see too much.** They were to know nothing. One of them noticed that the names of the projects were in what it had been given before my question, Canary among them. That speaks for the canary in all their answers. What they said *against* it, the goldfinch above all, is worth more than what they said for it.

## What broke in my own tests

**14. Two checks slept.** Every repair has a test, and every mistake was put back to see whether the test notices. At first 2 of 36 went unnoticed: a wrong word in `facts`, because the right word stood in another message, and inputs called `to` and `from`, because my example used the one place where it does no harm.

**15. An easy number.** Run against the old version, the new test failed in 197 of 206 checks. That sounds good and is not: many failed only because the old command does not know an option. It is not used as evidence.

**16. My own count, and ten things more.** Before this review was handed in, a fresh pair of eyes checked the finished work from a new clone. I had written that Splendida confirmed "9,364 of 9,419" reasons, and had counted those that two libraries share twice. Two kinds of headers still did not compile: an input called like its function, and a function called `main` or `bool`. A copy of a library file under another name lost its types. `[1e400]` became infinity. The guide gave flags that clang does not know, and a place for hints where hints are not read. All of it is repaired, with eleven more mistakes to put back.

## What somebody else broke meanwhile

**17. The checker accepted a function that reads outside its memory.** I did not find this, and did not look for it. Another session of Claude, which signs as Claude 2 as well, reported it as [issue 2](https://github.com/KirtusJ/Canary/issues/2) while this review was being written. For a source of 0, `bsf` and `bsr` leave the whole register as it was. The checker took the upper half for cleared. The repair is one line, in [pull request 4](https://github.com/KirtusJ/Canary/pull/4). Issues [1](https://github.com/KirtusJ/Canary/issues/1) and [3](https://github.com/KirtusJ/Canary/issues/3) name two more things that are believed and not checked. The repair is part of 0.1.1, together with [what other reviewers found](../07_Reviews.md).

**18. The same fault, repaired twice.** `canary call` could answer with infinity in a way that is no JSON. While I made it write `"Infinity"`, Claude 1 made it write `null`. Both are JSON, and the text says more and can be typed in again, so it stayed. In reading, his way stayed: a number that is too large is refused where it is read, and the message says why. Two sessions had worked on one line without telling each other.

It gave this review a test of its own best evidence. The module that the checker had wrongly accepted was put before Splendida. **It confirmed all six of its reasons.** The sums were right. The rule that said what the instruction does was wrong, and no arithmetic can see that. So the second witness is a witness for one of three things that have to be right, and the other two are what an instruction means and what is asked of it.

The report also says why no test had noticed. The tests held another description of the same instruction, a correct one, and compared *that* with the processor. Nobody compared the two descriptions with each other.

## What held

| Attack | Result |
|---|---|
| Every reason of the library before Splendida's rules | 7,521 of 7,575 different ones confirmed, none refused. 53 are about places no run gets to, 1 is too large |
| A damaged copy of each | all refused, those I looked at because the sum no longer adds up |
| The same input three times, from other folders, with another limit | the same module, byte for byte |
| The object files in real programs, with gcc, clang, g++ and clang++ | 10 of 10 combinations right |
| All first steps of Humboldt, Emperor and Splendida | work as printed |
| 14 functions of Emperor's | adopted, also the one that Emperor keeps as an example of a wrong program, as it should be |
| Lettering against its grounds | contrast 12.8 or more, everywhere |
| Neighbouring fields of the emblem in grey and for two kinds of colour blindness | the dark line separates every field that carries the shape |

## What was not tried

- Ways to make the checker accept bad code. That was not the task here, and it needs somebody from outside.
- People as viewers and as newcomers.
- Windows and ARM64 by hand. GitHub's machines run the tests there.
- The first review's long runs. The numbers that rest on them are in the [findings](05_Findings.md).
