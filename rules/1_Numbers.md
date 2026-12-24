# 1 Numbers

## 1.1 Numbers

All numbers are whole and exact. **Every number the checker keeps, reads or passes on the way lies strictly between −2^126 and 2^126.** If a product or a sum would leave that, the checker refuses, unless the rule at hand says something else.

## 1.2 Names and sums

A **name** stands for a whole number that exists each time the function runs and that the checker does not know. Names are counted from 0. There are at most 256 at any place; a 257th is refused.

A **sum** is a number and up to **six** terms: `c + a₁·x₁ + … + aₙ·xₙ`, the names different and rising, no `a` zero. Two sums are *the same* if they are written the same.

Adding sums and multiplying them by a number is done term by term. Terms that become zero vanish. On the way a sum may have more than six names. What happens if a sum with more than six has to be *kept* is said at each rule; it is called **long**.

## 1.3 Ranges

Every name has a range, `low ≤ x ≤ high`.

The **lower end** of a sum: each term contributes `a·low` if `a > 0` and `a·high` if `a < 0`. The lower end is `c` plus all contributions. The **upper end** is the same with `low` and `high` exchanged. If the size of `c` and the sizes of all contributions together (as positive numbers) reach 2^126, the sum **has no** such end. Then every rule that asks for it goes on as if the question had been answered with no.

*A sum is within a..b* means: it has both ends, the lower one is at least a, the upper one at most b.

## 1.4 To shrink a sum

If a sum has names, let 2^k be the largest power of two that divides all its `a`. **Shrunk**, it is `c div 2^k` with the terms `a / 2^k`. For whole numbers it is not negative exactly if the sum was not. A sum without names stays as it is.

## 1.5 Facts

A **fact** is a sum that is known not to be negative. Facts are kept in a list in the order in which they came, at most 256; a 257th is refused.

**To note** a sum s that is known not to be negative:

1. Shrink s.
2. If s has a lower end and it is at least 0, nothing is noted.
3. If s has exactly one name, with `a = 1`: the name's `low` becomes `−c`. With `a = −1`: its `high` becomes `c`. If its `low` is above its `high` now, and was not before, the number `high − low` goes to the end of the list as well.
4. If s is long, nothing is noted.
5. Otherwise s goes to the end of the list. (It may have no names. Then it is a negative number, and the place cannot be reached. With such a fact, taken often enough, everything can be shown.)

## 1.6 To show something

**To show** a sum g means to find out that it is not negative. This is the only way anything is ever shown.

1. Shrink g.
2. If g has a lower end and it is at least 0, g is shown. Nothing is read.
3. Otherwise a **reason** is read from the answers of the function (2.7). If it does not hold, the module is refused.

A reason gives a number μ ≥ 1 and up to eight facts, each with a number λ ≥ 1. It **holds** if the sum

    rest = μ·g − λ₁·f₁ − λ₂·f₂ − …

has a lower end and that is at least `1 − μ`. Then μ·g > −μ, so g > −1, and g is whole. The facts are taken off in the order in which they are written, and every number on the way obeys 1.1. The rest may be long.

**The bytes of a reason:**

| First byte | |
|---|---|
| h = 0 to 239 | one fact, taken once, μ = 1. The fact is the one with h facts behind it in the list: 0 is the newest |
| 240 + n, n = 1 to 8 | n facts, each taken once, μ = 1. n bytes follow, each a fact, counted the same way |
| 249 | n (one byte, 1 to 8), μ (a number `n`, 2.2), then n times: a fact (one byte), its λ (a number `n`) |
| 250 | a **conclusion**: a sum follows (2.2), then a reason for it. The sum is shown with this reason (steps 1 to 3 above) and then noted. After that comes the reason for g, and it can use what was noted |
| others | refused |

A fact that does not exist is refused, and so are μ = 0 and λ = 0. A sum in a conclusion may only use names that exist. After a conclusion it goes on with step 2: if g is shown by its lower end now, nothing more is read. The reason inside a conclusion may not itself begin with a conclusion.

## 1.7 To reduce a sum

**s reduced to w bits**: every number in s, `c` and each `a`, is replaced by the one number from −2^(w−1) to 2^(w−1) − 1 that differs from it by a multiple of 2^w. (For w = 1 by 0 or 1.) Terms that become zero vanish. The result stands for the same w bits.

## 1.8 To cut a sum

**To cut** s at bit k (0 ≤ k ≤ 64) gives two sums q and r with `s = 2^k·q + r` and `0 ≤ r < 2^k`.

1. The *whole part* W: all terms whose `a` is a multiple of 2^k, divided by it, and `c div 2^k`. The *open part* o: the other terms, and `c mod 2^k`.
2. If o has no names: q = W, r = o.
3. If o has both ends and `lower div 2^k = upper div 2^k = e`: q = W + e, r = o − 2^k·e.
4. If this same o was cut at the same k before, and that is still kept: x is the name it got then.
5. Otherwise, if o has more than five names, or lacks an end, **the cut fails**. If not, x is a new name with the range `lower div 2^k` to `upper div 2^k`; o, k and x are kept (at most 32 such cuts, a 33rd is refused); `o − 2^k·x` is noted, then `2^k − 1 − o + 2^k·x`.
6. q = W + x, r = o − 2^k·x.

If q or r would be long, the cut fails too. What was noted stays.

## 1.9 To make exact

The lowest w bits of a sum are known, and the question is which number they are, without a sign (0 to 2^w − 1) or with one (−2^(w−1) to 2^(w−1) − 1). Call the ends of the interval `from` and `to`.

1. Reduce s to w bits.
2. If s has both ends and `(lower − from) div 2^w = (upper − from) div 2^w = e`: the answer is `s − 2^w·e`.
3. Otherwise one byte is read from the answers:

| | |
|---|---|
| 0 | `s − from` is cut at bit w. The answer is `r + from`. If the cut fails, this fails |
| 1 | the answer is s |
| 2 | a sum t follows, in names that exist. The answer is `s − 2^w·t`. If that is long, refused |

After 1 and 2, `answer − from` and then `to − answer` are shown.

A step that asks for an exact number says what happens if this fails.
