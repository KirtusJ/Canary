# What the scout does not see, and what helps

Collected while the library was written, and tried again with the `canary` command of the branch `compiled` (33f10b3), with Humboldt 35907d0. Every text here is honest: it stays inside of its memory, keeps its contract and ends. Each is the smallest I found. The checker accepted nothing wrong; it refuses, or says "may never end".

The order is by how often a case hurt while 61 functions were written.

## 1. A choice as a guard

Both processors. Four functions: the place in a map (`put`, `find`, `drop`) and once around its end.

```
fn f(x, c) -> u64 needs c >= 1 gives result < c
    x = x if x < c else 0
    return x
```

Helps: `d = c - 1` and `x = x if x <= d else d`. The scout tries the two values of a choice as its bounds, but not the comparison it was made by.

## 2. How much is left, carried to the next link

Both processors. `utf8`, with every new form of it. **The function of the commit 93e7f38 was accepted by the scout of df2c9f3 in one second and is refused by that of 33f10b3 after 70 seconds.** The smallest text:

```
fn f(a: read u8[n], n)
    i = 0
  link plain
    left = n - i
    if left < 64 -> next
    x = a[i]
    i += 64
  link next
    if i >= n -> all
    c = a[i]
    left = n - i
    if left < 2 -> all
    if c >= 0xe0 -> three
  link three
    if left < 4 -> all
    i += 4
    -> plain
  link all
    return
```

Without the line `if left < 2 -> all` it is accepted, but takes 9 seconds instead of 1. Helps: `left = n - i` once more behind `link three`. `utf8` in [`text.txt`](../text.txt) now says it so and is accepted by both, in half a second and in one.

## 3. The last place where something fits

x86-64; with the first two comparisons exchanged both processors. `find_text`, twice.

```
fn f(a: read u8[n], n, m)
    if m == 0 -> none
    if m > n -> none
    e = n - m
    i = 0
  link more
    if i > e -> none
    x = a[i]
    i += 1
    -> more
  link none
    return
```

i ≤ n − m and m ≥ 1 give i < n. Helps: `e += 1` and `if i >= e -> none`, or `if i <= e -> more` at the end of the loop.

## 4. Times a number

ARM64. `within`, `place`.

```
fn f(a: read u8[6*n], n)
    i = 0
  link more
    if i >= n -> done
    j = i * 6
    x = a[j]
    i += 1
    -> more
  link done
    return
```

On x86-64 the 6 stands in the instruction, and j is 6·i. On ARM64 it is first put into a register, and `mul` (rules 4.4) is only exact "if one is a number"; a register that holds the number 6 does not count as one. So this is a matter of the rules or of the translator, not of the scout. Helps: `j = i << 1`, `k = i << 2`, `j += k`.

## 5. One of two values

Both processors. `find_u8`, which compares i with n for this reason alone.

```
fn f(k, n) -> u64 needs n >= 8 gives result <= n
    i = 0
    if k == 0 -> on
    i = n - 8
  link on
    i += 7
    return i
```

i ≤ n − 8 holds on both ways, but no comparison says it. Helps: a comparison behind the addition that is never so.

## 6. Numbers of 32 bits with a sign

`compare`, twice. ARM64; if x is returned behind a link, x86-64 as well:

```
fn f(a: read u8[1], b: read u8[1]) -> i32 gives result <= 255
    x: i32 = a[0]
    y: i32 = b[0]
    x -= y
    if x == 0 -> on
    return x
  link on
    return 0
```

Both:

```
fn f(a, b) -> i32 gives result <= 1
    x: i32 = 1 if a > b else -1
    return x
```

−1 stands in the register as 2^32 − 1, so the name of the choice lies between 1 and 2^32 − 1. Helps: compare first, then subtract, then return; and a link with two `return`.

## 7. n − 16 behind another comparison of n

ARM64. `find_u8`.

```
fn f(a: read u8[n], n)
    if n < 16 -> none
    i = 0
    if n < 64 -> rest
    i = 64
  link rest
    e = n - 16
  link one
    if i >= e -> none
    v: u8x16 = a[i]
    i += 16
    -> one
  link none
    return
```

At `rest` n ≥ 16 is known on both ways. Helps: `e = n - 16` directly behind `if n < 16`.

## 8. May never end: the next place in another name

Both processors. `json`, where one comparison (`if e <= i -> never`) in front of the only way back is enough.

```
fn f(a: read u8[n], n)
    i = 0
  link next
    if i >= n -> done
    x = a[i]
    e = i + 1
    if x == 7 -> one
    left = n - i
    if left < 5 -> done
    e = i + 4
  link one
    y = 3
    i = e
    -> next
  link done
    return
```

i < e ≤ n holds on both ways to `one`.

## 9. May never end: two counts that grow in turns

Both processors. `join_u32`.

```
fn f(a: read u8[n], n, b: read u8[m], m)
    i = 0
    j = 0
  link next
    if i >= n -> done
    if j >= m -> done
    x = a[i]
    y = b[j]
    if x < y -> first
    j += 1
    -> next
  link first
    i += 1
    -> next
  link done
    return
```

(n − i) + (m − j) falls each time. Helps: two loops, one inside of the other, or a third name that counts down from n + m.

## 10. May never end: the number may go beyond the end

Both processors. An early form of `utf8`.

```
fn f(a: read u8[n], n)
    i = 0
  link more
    if i >= n -> done
    x = a[i]
    i += x
    i += 1
    -> more
  link done
    return
```

i can become n + 255, and n − i is then below 0. n + 255 − i would do. Helps: one more comparison before the last addition.

## 11. A bound that is kept around a loop

Both processors. Not needed in the library.

```
fn f(a: read u32[n], n) -> u64 gives result <= 7
    k = 0
    i = 0
  link more
    if i >= n -> done
    x = a[i]
    k = x if x < 8 else k
    i += 1
    -> more
  link done
    return k
```

k is 0 or was below 8 each time.

## Not a matter of the scout

- **Rounds inside of rounds.** `count_u8` first counted 63 rounds in an inner loop and went back to the outer one when the count was 0. That each turn of the outer loop makes at least one inner round is not a fact about sums, so no number falls on the way back, and the rules cannot show it:

```
fn f(a: read u8[n], n)
    i = 0
  link outer
    if i >= n -> done
    k = 63
  link inner
    if k == 0 -> outer
    k -= 1
    x = a[i]
    i += 1
    if i < n -> inner
  link done
    return
```

  Helps: one loop that sets k again on its way.
- **`first v` behind `if any v`.** Then it is below 16, but the two rows ask the vector anew, and the checker knows only "at most 16". `find_text` compares once for that.
- **Values from memory** and a product of two names have no bound: `sort`, `links`, `layers`, `reach`, `json`, the map. `count_u8` cannot know that nobody counts more than n.

## Solved by 33f10b3

A jump back to a way out (it was the most frequent case), and two loops that share a number. Both ended only in special forms before. Also, `left` carried through a link in one form that was refused before (`if n == 7 -> three` in place of the comparison of c, and without `if left < 2`).

## Time

Seconds of one core for one function with its parts, x86-64 / ARM64, in brackets with df2c9f3. All others take less than 1.6.

| | |
|---|---|
| `json` | 14.4 / 13.7 (5.0 / 4.7) |
| `find_text` | 10.5 / 8.6 (8.7 / 7.9) |
| `within` | 6.9 / 6.1 (4.5 / 4.3) |
| `base64_read` | 3.4 / 4.7 (2.3 / 3.1) |

All 61 together: 52 / 49 (33 / 33).
