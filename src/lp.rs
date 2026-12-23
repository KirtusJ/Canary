//! Finds reasons: exact linear programming in whole numbers. Nothing here is trusted.
use canary::{check::{holds, Proof, Reason}, sum::Sum};
use std::collections::BTreeMap;

pub enum Least { /** The goal is never below this, and why */ Is(i128, Reason), /** The facts contradict each other */ Never(Reason), Open }

/// The smallest value of `goal` under the facts, rounded up to a whole number.
pub fn least(facts: &[Sum], goal: &Sum) -> Least {
    // Only multiples can occur, so the bound of the smallest unit counts.
    let one = Sum { c: 0, t: goal.t.clone() }.tight();
    if let (Some(a), Some(b)) = (one.t.first(), goal.t.first()) {
        let k = b.1 / a.1;
        if k > 1 { return match least(facts, &one) { Least::Is(v, r) => Least::Is(v.saturating_mul(k).saturating_add(goal.c), r), l => l } }
    }
    // If everything together is too much, what is close to the goal still gives a bound, if not always the best.
    match solve(facts, goal, TRIES[0], ALL) { Least::Open => {} l => return l }
    // With all facts, and no trouble with large numbers, no bound means that there is none.
    if let Some(l) = whole(facts, goal, TRIES[3], ALL) { return l }
    for (deep, t) in [(ALL, 1), (ALL, 2), (2, 0), (2, 1), (2, 2), (2, 3), (1, 0), (1, 1), (1, 2), (1, 3)] { match solve(facts, goal, TRIES[t], deep) { Least::Open => {} l => return l } }
    Least::Open
}
/// Bounds that different parts of the facts give, the cheapest first. The best is among them, but not always the first.
pub fn bounds(facts: &[Sum], goal: &Sum) -> impl Iterator<Item = Least> {
    let first = least(facts, goal);
    let more = !matches!(first, Least::Open);
    let (facts, goal) = (facts.to_vec(), goal.clone());
    std::iter::once(first).chain(TRIES.into_iter().skip(1).filter(move |_| more).map(move |t| solve(&facts, &goal, t, ALL)))
}
/// The best way to make the goal out of the facts, with all of them and time for it.
pub fn exactly(facts: &[Sum], goal: &Sum) -> Option<Reason> {
    WORK.set(WORK.get() + 100);
    match solve_small(facts, goal, i128::MAX, i128::MAX, ALL).or_else(|| solve_large(facts, goal, i128::MAX, i128::MAX, ALL))? { Least::Is(_, r) => Some(r), _ => None }
}
/// Does the goal follow without rounding? Such conclusions can be chained: what is left out can still be concluded.
pub fn plainly(facts: &[Sum], goal: &Sum) -> bool {
    let Least::Is(_, r) = least(facts, goal) else { return false };
    let mut s = goal.times(r.times);
    for (i, k) in &r.facts { s = s.and_then(|s| s.plus(&facts[*i as usize], -k)) }
    s.is_some_and(|s| s.is_number() && s.c >= 0)
}
/// Bounds of single names that rounding makes tighter. What is between 0 and 7/8 is 0, and from there one can go on.
pub fn rounded(facts: &[Sum], names: &[u32]) -> Vec<(Sum, Reason)> {
    let mut out = vec![];
    let mut all = facts.to_vec();
    for &x in names {
        for k in [1, -1] {
            let g = Sum { c: 0, t: vec![(x, k)] };
            let Least::Is(v, r) = least(&all, &g) else { continue };
            let f = Sum { c: -v, ..g };
            if v.abs() < 1 << 62 && r.times < 1 << 118 && r.facts.iter().all(|f| f.1 < 1 << 118) && !plainly(&all, &f) && holds(&all, &f, &r) { all.push(f.clone()); out.push((f, r)) }
        }
    }
    out
}
/// Like [`reason`], with conclusions on the way if it does not work without.
pub fn prove(facts: &[Sum], goal: &Sum) -> Option<Proof> {
    if let Some(last) = reason(facts, goal) { return Some(Proof { first: vec![], last }) }
    // Names that have to do with the goal
    let mut names: Vec<u32> = goal.t.iter().map(|t| t.0).collect();
    loop {
        let n = names.len();
        for f in facts { if f.c.abs() < 1 << 50 && f.t.iter().any(|t| names.contains(&t.0)) { for t in &f.t { if !names.contains(&t.0) { names.push(t.0) } } } }
        if names.len() == n || n > 24 { break }
    }
    names.sort();
    let first = rounded(facts, &names);
    if first.is_empty() { return None }
    let mut all = facts.to_vec();
    all.extend(first.iter().map(|f| f.0.clone()));
    let mut last = reason(&all, goal)?;
    // Only what is used
    let mut used = vec![false; first.len()];
    let mark = |r: &Reason, used: &mut Vec<bool>| for f in &r.facts { if let Some(i) = (f.0 as usize).checked_sub(facts.len()) { used[i] = true } };
    mark(&last, &mut used);
    for i in (0..first.len()).rev() { if used[i] { mark(&first[i].1, &mut used) } }
    let place = |i: u32| { let i = i as usize; if i < facts.len() { i as u32 } else { (facts.len() + used[..i - facts.len()].iter().filter(|u| **u).count()) as u32 } };
    let first = first.iter().zip(&used).filter(|f| *f.1).map(|((f, r), _)| (f.clone(), Reason { times: r.times, facts: r.facts.iter().map(|f| (place(f.0), f.1)).collect() })).collect();
    for f in &mut last.facts { f.0 = place(f.0) }
    Some(Proof { first, last })
}
pub fn reason(facts: &[Sum], goal: &Sum) -> Option<Reason> {
    let goal = &goal.clone().tight();
    if goal.is_number() && goal.c >= 0 { return Some(Reason { times: 1, facts: vec![] }) }
    // What does not fit into the file is no reason.
    let good = |r: Reason| if r.times < 1 << 118 && r.facts.iter().all(|f| f.1 < 1 << 118) && holds(facts, goal, &r) { Some(r) } else { None };
    // Often a single fact is enough.
    for (i, f) in facts.iter().enumerate() { if f.t == goal.t && f.c <= goal.c { return Some(Reason { times: 1, facts: vec![(i as u32, 1)] }) } }
    // Most reasons are near.
    for (t, deep) in [(TRIES[0], 1), (TRIES[1], 1)].into_iter().chain(TRIES.iter().map(|t| (*t, ALL))).chain([(TRIES[2], 1), (TRIES[3], 1), (TRIES[0], 2), (TRIES[1], 2), (TRIES[2], 2), (TRIES[3], 2)]) {
        match solve(facts, goal, t, deep) {
            Least::Is(_, r) | Least::Never(r) => if let Some(r) = good(r) { return Some(r) },
            Least::Open => {}
        }
    }
    // The facts can contradict each other somewhere else. Then everything follows, if the goal has any bound at all.
    let Least::Is(_, a) = least(facts, goal) else { return None };
    let Least::Never(b) = least(facts, &Sum::number(-1)) else { return None };
    let worth = |r: &Reason, g: &Sum| { let mut s = g.times(r.times)?; for (i, k) in &r.facts { s = s.plus(&facts[*i as usize], -k)? } Some(s.c) };
    let (short, gain) = (worth(&a, goal)?, worth(&b, &Sum::default())?);
    if gain <= 0 { return None }
    let k = (-short).max(0) / gain + 1;
    let mut all: BTreeMap<u32, i128> = a.facts.iter().cloned().collect();
    for (i, v) in &b.facts { *all.entry(*i).or_default() += v.checked_mul(k)? }
    good(Reason { times: a.times, facts: all.into_iter().collect() })
}
/// First without what makes numbers grow and is mostly not needed: large bounds, large factors. Then with one of them, then with all.
const ALL: usize = usize::MAX;
const TRIES: [(i128, i128); 4] = [(1 << 50, 1 << 20), (i128::MAX, 1 << 20), (1 << 50, i128::MAX), (i128::MAX, i128::MAX)];
thread_local! { /** Work done so far, a measure that is the same on every machine */ pub static WORK: std::cell::Cell<u64> = const { std::cell::Cell::new(0) }; }
/// In small numbers if they fit, in large ones if not.
fn solve(facts: &[Sum], goal: &Sum, t: (i128, i128), deep: usize) -> Least { whole(facts, goal, t, deep).unwrap_or(Least::Open) }
/// Nothing: the numbers became too large.
fn whole(facts: &[Sum], goal: &Sum, (most, factor): (i128, i128), deep: usize) -> Option<Least> { solve_small(facts, goal, most, factor, deep).or_else(|| solve_large(facts, goal, most, factor, deep)) }
macro_rules! simplex { ($name:ident, $t:ty) => {
pub fn $name(facts: &[Sum], goal: &Sum, most: i128, most_factor: i128, deep: usize) -> Option<Least> {
    // Rows are names, columns are facts. Only what is connected with the goal matters.
    let mut rows: BTreeMap<u32, usize> = BTreeMap::new();
    for t in &goal.t { let n = rows.len(); rows.entry(t.0).or_insert(n); }
    let mut used = vec![false; facts.len()];
    let mut cols = vec![];
    for _ in 0..deep {
        let before = cols.len();
        let near: Vec<u32> = rows.keys().cloned().collect();
        for (i, f) in facts.iter().enumerate() {
            if used[i] || f.c.abs() >= most || f.t.iter().any(|t| t.1.abs() > most_factor) || !(f.t.iter().any(|t| near.binary_search(&t.0).is_ok()) || goal.t.is_empty()) { continue }
            used[i] = true;
            cols.push(i);
            for t in &f.t { let n = rows.len(); rows.entry(t.0).or_insert(n); }
        }
        if cols.len() == before { break }
    }
    let (m, n) = (rows.len(), cols.len());
    WORK.set(WORK.get() + 1 + (m * (n + m) / 256) as u64);
    // Every row holds whole numbers and has its own denominator, which keeps them small. Columns: facts, one helper for each
    // row, right side.
    let width = n + m + 1;
    let mut t = vec![vec![0 as $t; width]; m + 2];
    for (j, &i) in cols.iter().enumerate() { for x in &facts[i].t { t[rows[&x.0]][j] = x.1.try_into().ok()? } t[m][j] = facts[i].c.try_into().ok()?; }
    for x in &goal.t { t[rows[&x.0]][width - 1] = x.1.try_into().ok()? }
    let gcd = |mut a: $t, mut b: $t| { while b != 0 { if let (Ok(mut x), Ok(mut y)) = (u64::try_from(a.unsigned_abs()), u64::try_from(b.unsigned_abs())) { while y != 0 { (x, y) = (y, x % y) } return x as $t } (a, b) = (b, a % b) } a.abs() };
    for i in 0..m {
        // A row may be divided by what divides all of it.
        let mut g: $t = 0;
        for v in &t[i] { if *v != 0 { g = gcd(g, *v) } if g == 1 { break } }
        if g > 1 { for v in &mut t[i] { *v /= g } }
        if t[i][width - 1] < 0 { for v in &mut t[i] { *v = -*v } }
        t[i][n + i] = 1;
    }
    // Two rows of costs: the constants of the facts, and how far the helpers are from zero.
    for j in (0..n).chain([width - 1]) { t[m + 1][j] = -(0..m).map(|i| t[i][j]).sum::<$t>() }
    let mut base: Vec<usize> = (n..n + m).collect();
    // What a row has to be divided by
    let mut den: Vec<$t> = vec![1; m + 2];
    let mut turns = 0;
    for phase in [m + 1, m] {
        loop {
            turns += 1;
            if turns > 400 + m * 8 { return None }
            let column = if turns < 60 { (0..n).filter(|&j| t[phase][j] < 0).min_by_key(|&j| t[phase][j]) } else { (0..n).find(|&j| t[phase][j] < 0) };
            let Some(s) = column else { break };
            let mut row: Option<usize> = None;
            for i in 0..m {
                if t[i][s] <= 0 {
                    // A helper that is still in the base must stay zero.
                    if phase == m && base[i] >= n && t[i][s] < 0 && t[i][width - 1] == 0 { row = Some(i); break }
                    continue
                }
                row = match row {
                    None => Some(i),
                    Some(k) => {
                        let (Some(a), Some(b)) = (t[i][width - 1].checked_mul(t[k][s]), t[k][width - 1].checked_mul(t[i][s])) else { return None };
                        if a < b || a == b && base[i] < base[k] { Some(i) } else { Some(k) }
                    }
                };
            }
            let Some(r) = row else {
                if phase != m { return Some(Least::Open) }
                // The cost falls without end: a sum of facts that is below zero. All over one denominator:
                let mut whole = den[m] as i128;
                for i in 0..m { if base[i] < n && (t[i][s] != 0 || t[i][width - 1] != 0) { whole = (whole / gcd_(whole, den[i] as i128)).checked_mul(den[i] as i128)? } }
                let over = |v: $t, i: usize| (v as i128).checked_mul(whole / den[i] as i128);
                let mut fall_: Vec<(u32, i128)> = vec![(cols[s] as u32, whole)];
                for i in 0..m { if base[i] < n && t[i][s] != 0 { fall_.push((cols[base[i]] as u32, -over(t[i][s], i)?)) } }
                let fall = over(t[m][s], m)?;
                // Together with the present solution, often enough for the goal.
                let now = -over(t[m][width - 1], m)?;
                let need = (now.checked_sub(goal.c.checked_mul(whole)?)?).max(0) / -fall + 1;
                let mut all: BTreeMap<u32, i128> = BTreeMap::new();
                for (i, k) in &fall_ { *all.entry(*i).or_default() += k.checked_mul(need)? }
                for i in 0..m { if base[i] < n && t[i][width - 1] != 0 { *all.entry(cols[base[i]] as u32).or_default() += over(t[i][width - 1], i)? } }
                return Some(Least::Never(small(whole, all.into_iter().collect())));
            };
            if t[r][s] < 0 { for v in &mut t[r] { *v = -*v } }
            let pivot = t[r].clone();
            let p = pivot[s];
            for (i, row) in t.iter_mut().enumerate() {
                let f = row[s];
                if i == r || f == 0 { continue }
                let g = gcd(p, f);
                let (a, b) = (p / g, f / g);
                let mut large = false;
                for (v, q) in row.iter_mut().zip(&pivot) {
                    if *v == 0 && *q == 0 { continue }
                    *v = v.checked_mul(a)?.checked_sub(b.checked_mul(*q)?)?;
                    large |= v.unsigned_abs() > 1 << (<$t>::BITS / 2 - 2);
                }
                den[i] = den[i].checked_mul(a)?;
                if large {
                    let mut g = den[i];
                    for v in row.iter() { if g == 1 { break } if *v != 0 { g = gcd(g, *v) } }
                    if g > 1 { for v in row.iter_mut() { *v /= g } den[i] /= g }
                }
            }
            den[r] = p;
            base[r] = s;
        }
        if phase == m + 1 && t[m + 1][width - 1] != 0 { return Some(Least::Open) }
    }
    // goal = Σ λ·(fact) + c - Σ λ·(constant of fact)
    let mut whole = den[m] as i128;
    for i in 0..m { if base[i] < n && t[i][width - 1] != 0 { whole = (whole / gcd_(whole, den[i] as i128)).checked_mul(den[i] as i128)? } }
    let over = |v: $t, i: usize| (v as i128).checked_mul(whole / den[i] as i128);
    let mut list: Vec<(u32, i128)> = vec![];
    for i in 0..m { if base[i] < n && t[i][width - 1] != 0 { list.push((cols[base[i]] as u32, over(t[i][width - 1], i)?)) } }
    let value = goal.c.checked_mul(whole)?.checked_add(over(t[m][width - 1], m)?)?;
    Some(Least::Is(value.div_euclid(whole) + (value.rem_euclid(whole) != 0) as i128, small(whole, list)))
}
} }
fn gcd_(a: i128, b: i128) -> i128 { if b == 0 { a.abs() } else { gcd_(b, a % b) } }
#[allow(irrefutable_let_patterns)]
mod small_numbers { use super::*; simplex!(solve_small, i64); }
use small_numbers::solve_small;
simplex!(solve_large, i128);
/// The same reason in smaller numbers.
fn small(times: i128, facts: Vec<(u32, i128)>) -> Reason {
    let g = facts.iter().fold(times, |g, f| gcd_(g, f.1)).max(1);
    Reason { times: times / g, facts: facts.into_iter().map(|(i, k)| (i, k / g)).collect() }
}
#[cfg(test)]
mod tests {
    use super::*;
    fn s(c: i128, t: &[(u32, i128)]) -> Sum { Sum { c, t: t.to_vec() } }
    #[test]
    fn small_ones() {
        // i ≥ 0, n - i - 1 ≥ 0  →  4n - 4i - 4 ≥ 0, i.e. an element of four bytes fits
        let f = [s(0, &[(0, 1)]), s(-1, &[(0, -1), (1, 1)])];
        assert!(reason(&f, &s(-4, &[(0, -4), (1, 4)])).is_some());
        assert!(reason(&f, &s(-5, &[(0, -4), (1, 4)])).is_none());
        assert!(reason(&f, &s(0, &[(1, 1)])).is_some());
        assert!(matches!(least(&f, &s(0, &[(1, 1)])), Least::Is(1, _)));
        assert!(matches!(least(&f, &s(0, &[(1, -1)])), Least::Open));
        // x = 32q + r, 0 ≤ r < 32, x ≥ 0  →  q ≥ 0, only true of whole numbers
        let f = [s(0, &[(0, 1)]), s(0, &[(0, 1), (1, -32)]), s(31, &[(0, -1), (1, 32)])];
        assert!(reason(&f, &s(0, &[(1, 1)])).is_some());
        // contradiction
        let f = [s(-1, &[(0, 1)]), s(0, &[(0, -1)])];
        assert!(reason(&f, &s(-7, &[(5, 1)])).is_none() && reason(&f, &s(-1, &[])).is_some() && reason(&f, &s(-9, &[(0, -3)])).is_some());
    }
    /// Against the truth on small numbers: what is said to hold must hold, and most of what holds must be found.
    #[test]
    fn against_counting() {
        let mut x = 88172645463325252u64;
        let mut r = |n: u64| { x ^= x << 13; x ^= x >> 7; x ^= x << 17; (x >> 20) % n };
        let (mut yes, mut missed, mut true_) = (0, 0, 0);
        for _ in 0..20000 {
            let mut f: Vec<Sum> = (0..3).flat_map(|v| [s(0, &[(v, 1)]), s(6, &[(v, -1)])]).collect();
            for _ in 0..r(4) { let t: Vec<(u32, i128)> = (0..3).map(|v| (v, r(7) as i128 - 3)).filter(|t| t.1 != 0).collect(); f.push(Sum { c: r(15) as i128 - 7, t }.tight()) }
            let g = Sum { c: r(15) as i128 - 5, t: (0..3).map(|v| (v, r(7) as i128 - 3)).filter(|t| t.1 != 0).collect() };
            let at = |s: &Sum, p: [i128; 3]| s.c + s.t.iter().map(|t| t.1 * p[t.0 as usize]).sum::<i128>();
            let holds_ = (0..343).map(|i| [i / 49, i / 7 % 7, i % 7]).filter(|p| f.iter().all(|f| at(f, *p) >= 0)).all(|p| at(&g, p) >= 0);
            let found = reason(&f, &g).is_some();
            assert!(!found || holds_, "{f:?} {g:?}");
            yes += found as i32; true_ += holds_ as i32; missed += (holds_ && !found) as i32;
        }
        println!("{true_} true, {yes} found, {missed} missed");
        assert!(missed * 10 < true_);
    }
}
#[cfg(test)]
#[test]
fn with_a_hash() {
    let p = |t: &str| { let mut s = Sum::default(); let mut k = String::new(); let b: Vec<&str> = t.split_inclusive(|c| c == '+' || c == '-').collect(); let _ = b; let mut i = 0; let c: Vec<char> = t.chars().collect(); while i < c.len() { k.clear(); k.push(c[i]); i += 1; while i < c.len() && c[i] != '+' && c[i] != '-' { k.push(c[i]); i += 1 } if let Some((a, x)) = k.split_once('x') { s = s.plus(&Sum::name(x.parse().unwrap()), a.parse().unwrap()).unwrap() } else { s = s.shift(k.parse().unwrap()).unwrap() } } s };
    let f: Vec<Sum> = ["+1x9+0", "-1x9+9223372036854775807", "+1x8+0", "-1x8-1x9+18446744073709551615", "+1x10+36342615265549765", "-1x11+1", "+1x11+0", "+1x9-1x11-1", "-1x10+1x11+72059322726834343", "+1x12+0", "-1x12+255", "+1x10-4294967296x13+2166136261", "-1x10+4294967296x13+2128831034", "+1x14+0", "-1x14+4294967295", "+1x10+1x12-4294967296x13-1x14+2166136261", "+16777619x14-4294967296x15+0", "-16777619x14+4294967296x15+4294967295"].iter().map(|s| p(s)).collect();
    for g in ["-1x9+1x11+1+18446744073709551615", "+1x9-1x11-1", "-1x9+1x11+1"] {
        let g = p(g);
        assert!(!matches!(least(&f, &g), Least::Open));
    }
}
#[cfg(test)]
#[test]
fn quotient() {
    let h = 1i128 << 32; let full = u64::MAX as i128;
    let s = |c: i128, t: &[(u32, i128)]| Sum { c, t: t.to_vec() };
    let f = [s(0, &[(8, 1)]), s(full, &[(8, -1)]), s(0, &[(9, 1)]), s(full, &[(9, -1)]), s(-1, &[(9, 1)]), s(full, &[(8, -1), (10, 1)]), s(0, &[(8, 1), (10, -1)]), s(full, &[(9, -1), (11, 1)]), s(-1, &[(9, 1), (11, -1)]), s(full - 2, &[(8, 1), (10, -2)]), s(full - 2, &[(8, 1), (10, -1), (11, -1)]),
        s(0, &[(12, 1)]), s(full, &[(12, -1)]), s(0, &[(8, -1), (10, 1), (12, 1)]), s(0, &[(9, -1), (11, 1), (12, 1)]), s(0, &[(8, 1), (9, 1), (10, -1), (11, -1), (12, -1)]), s(0, &[(12, 1), (13, -h)]), s(h - 1, &[(12, -1), (13, h)])];
    for (n, g) in [s(0, &[(13, -1)]), s(0, &[(13, 1)]), s(full, &[(13, 1)])].iter().enumerate() {
        for deep in [ALL, 2, 1] { for t in TRIES { println!("{n} {deep} {t:?} {:?} {:?}", match solve_small(&f, g, t.0, t.1, deep) { Some(Least::Is(v, _)) => format!("{v}"), Some(Least::Never(_)) => "never".into(), Some(Least::Open) => "open".into(), None => "too large".into() }, match solve_large(&f, g, t.0, t.1, deep) { Some(Least::Is(v, _)) => format!("{v}"), Some(Least::Never(_)) => "never".into(), Some(Least::Open) => "open".into(), None => "too large".into() }) } }
    }
}
#[cfg(test)]
#[test]
fn wrong() {
    let text = r#"+1x12+9223372036854775808|-1x12+9223372036854775807|+1x15+0|+1x10-1x14-1|+1x14-1x15+0|+1x16+0|-1x16+18446744073709551615|+1x16-18446744073709551616x17+9223372036854775808|-1x16+18446744073709551616x17+9223372036854775807|+1x12-1x16+18446744073709551616x17+0|+1x18+0|-1x18+18446744073709551615|+1x18-18446744073709551616x19+9223372036854775808|-1x18+18446744073709551616x19+9223372036854775807"#;
    let p = |t: &str| { let mut s = Sum::default(); let c: Vec<char> = t.chars().collect(); let mut i = 0; while i < c.len() { let mut k = String::from(c[i]); i += 1; while i < c.len() && c[i] != '+' && c[i] != '-' { k.push(c[i]); i += 1 } if let Some((a, x)) = k.split_once('x') { s = s.plus(&Sum::name(x.parse().unwrap()), a.parse().unwrap()).unwrap() } else { s = s.shift(k.parse().unwrap()).unwrap() } } s };
    let f: Vec<Sum> = text.split('|').map(p).collect();
    let g = Sum::name(12);
    assert!(matches!(solve_large(&f, &g, i128::MAX, i128::MAX, ALL), Some(Least::Is(v, _)) if v == -(1 << 63)));
}
