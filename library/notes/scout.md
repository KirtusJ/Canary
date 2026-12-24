# What the scout did not see, and what helped

Collected while the library was written, on 24 December 2026, with the `canary` command built from `foundation` at `df2c9f3`. Every function here is honest: it stays inside its memory, keeps its contract and ends. Each case is the smallest text I found that shows it. The number in brackets says on which processor it is refused.

None of these is a mistake of the checker: it refuses or says "may never end" and accepts nothing wrong. All of them could be written in another way that costs nothing or one comparison.

## Refused: a sum could not be shown

### 1. A difference that was compared with 0 (ARM64)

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

Both numbers are from 0 to 255, so x is from −255 to 255. After `if x == 0` on ARM64 the scout asks for x + 255 with a new name and a multiple of 2^32. If the returned x comes through a link (`if x != 0 -> on` … `link on`, `return x`), x86-64 is refused as well.

Helps: compare the two numbers, then subtract, then return.

### 2. n − 16 calculated after another comparison of n (ARM64)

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

At `rest` n ≥ 16 is known on both ways, but the scout forgets it on ARM64. Helps: `e = n - 16` directly behind `if n < 16`.

### 3. The last place where something fits (x86-64; with the first two comparisons exchanged, both)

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

i ≤ n − m and m ≥ 1 give i < n. Which of the two processors is refused depends on the order of the first two comparisons. Helps: `e += 1` and `if i >= e`. `if i <= e` at the end of the loop instead of at its beginning helps, too.

### 4. A choice as a guard (both)

```
fn f(x, c) -> u64 needs c >= 1 gives result < c
    x = x if x < c else 0
    return x
```

Helps: `d = c - 1` and `x = x if x <= d else d`. The scout seems to try the two values of a choice as its bounds, but not the comparison it was made by. The first form is the natural one: "if it were not below c, take 0".

### 5. A choice between 1 and −1 (both)

```
fn f(a, b) -> i32 gives result <= 1
    x: i32 = 1 if a > b else -1
    return x
```

The −1 is written as 2^32 − 1 into a register of 32 bits, so the name of the choice lies between 1 and 2^32 − 1. Helps: a link and two `return`.

### 6. Times a number (ARM64)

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

On x86-64 the 6 stands in the instruction, and j is 6·i. On ARM64 it is first put into a register, and step `mul` of the rules only calculates exactly "if one is a number"; the checker does not count a register that holds the number 6 as one. So j is some number up to 6·n. This is a matter of the rules (4.4) or of the translator, not of the scout: for small numbers it could write additions with a shift. Helps: `j = i << 1`, `k = i << 2`, `j += k`.

### 7. A bound that is kept around a loop (both)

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

k is 0 or was below 8 each time. Not needed in the library, found on the way.

## Accepted, but "may never end"

What the scout looks for is one number for each loop that falls on each way back, the same number at every link of the loop, or one more at all links but the first. So these are not seen:

### 8. A jump back to a way out (both)

```
fn f(a: read u8[n], n) -> u64
    i = 0
  link more
    if i >= n -> end
    x = a[i]
    i += 1
    if x != 0 -> more
  link none
    return 0
  link end
    if i < 5 -> none
    return i
```

`end` jumps back to `none`, which looks like a loop. Helps: ways out at the end of the function, after everything that jumps there. This was the most frequent case (`number_read`, `compare`, `json`), and it is easy to miss, because nothing loops there. **It would be worth a sentence on the page, or a hint from `canary make`: "may never end: line 13 jumps back to none".**

### 9. Two loops that share a number (both)

```
fn f(a: read u8[n], n)
    i = 0
  link next
    if i >= n -> done
    x = a[i]
    if x == 7 -> here
    i += 1
    if x != 0 -> next
  link plain
    if i >= n -> done
    x = a[i]
    if x != 0 -> next
    i += 1
    -> plain
  link here
    i += 1
    -> next
  link done
    return
```

From `plain` back to `next` i stays, so `plain` needs n − i + 1. But `here` comes from `next` with the same i and needs n − i. One "more" for all links but the first does not fit both. Helps: the inner loop first, and every other way back to its beginning:

```
fn f(a: read u8[n], n)
    i = 0
  link plain
    if i >= n -> done
    x = a[i]
    if x != 0 -> next
    i += 1
    -> plain
  link next
    if i >= n -> done
    x = a[i]
    if x == 7 -> here
    i += 1
    if x != 0 -> next
    -> plain
  link here
    i += 1
    -> plain
  link done
    return
```

### 10. The number may go beyond the end (both)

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

### 11. Two counts that grow in turns (both)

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

(n − i) + (m − j) falls each time. Helps: two loops, one inside the other, or a third name that counts down from n + m.

### 12. The next place in another name (both)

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

i < e ≤ n holds on both ways to `one`, but the scout does not find it there. Helps: `if e <= i -> done` before `i = e`. In `json` this one comparison in front of the only way back was enough; without it the whole function was said to maybe never end.

## Comparisons that are there only for the checker

They never go the other way. In the texts a line says so.

| Function | What | Why it is needed |
|---|---|---|
| `find_u8`, 8 to 15 bytes | `if i > n` | that z is not 0 is known where it is compared, but not behind the link, and then `first z` is any number |
| `find_text` | `if i >= e` | that `first v` is below 16 follows from `if any v`, which the checker does not connect |
| `count_u8` | `c if c <= n else n` | nobody counts what the lanes hold |
| `where_u32`, `alive`, `within`, `zeros`, `reach` | `if k > i` | k ≤ i follows from the loop (k grows by at most 1). Not tried without it for each of them |
| `map_*` | x ≤ c − 1 | `top x * c` is below c, but a product of two names has no bound |
| `sort_*` | `if c >= n` | the places come from counts in memory |
| `links`, `layers`, `reach` | places read from memory | the same. A promise (`below`) would do it for numbers that are written by the caller |
| `json` | `if e <= i`, `if x >= room` | case 12; a place that is kept in memory |
| `number_write` | 4 ≤ i ≤ 23 | which digits are 0 |

## Time

`canary make` for the whole library takes about a minute for each processor on this machine, most of it in the scout: `search.txt` 5 to 8 seconds, `graph.txt` 7, `text.txt` 5 to 9, `json.txt` 4 to 5. The other files are below 4 seconds. `canary check` of the finished modules is fast.
