//! An ARM64 processor as judge of the reader for ARM64.
//! usage: arm NUMBER SEED RUNNER...        for example: arm 100000 1 qemu-aarch64 runner
//! What `processor` is for x86-64. The instructions run in a program of their own (tests/tools/runner.c).
use canary::{arm::decode, check::*};
use std::{collections::BTreeMap, io::{Read, Write}, process::{Command, Stdio}};
mod model;
use model::{Val::*, *};
const AREA: u64 = 0x20_0000_0000;
const PAGE: u64 = 65536;
const PARTS: [u64; 3] = [AREA + PAGE, AREA + 2 * PAGE - 4096, AREA + 9 * PAGE];
fn mix(mut x: u64) -> u64 { x ^= x >> 31; x = x.wrapping_mul(0x9E3779B97F4A7C15); x ^= x >> 29; x = x.wrapping_mul(0xBF58476D1CE4E5B9); x ^ x >> 32 }
struct Case { word: u32, ops: Vec<Op>, regs: [u64; 32], x: u64, y: u64, seed: u64, to: i64, write: bool }
fn entry(x: u64, y: u64) -> u64 { let d = x.wrapping_sub(y); (d >> 63) << 31 | ((d == 0) as u64) << 30 | ((x >= y) as u64) << 29 | (((x ^ y) & (x ^ d)) >> 63) << 28 }
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let n: usize = a[1].parse().unwrap();
    let mut r = Rng(a[2].parse::<u64>().unwrap() * 0x9E3779B97F4A7C15 | 1);
    let mut p = Command::new(&a[3]).args(&a[4..]).stdin(Stdio::piped()).stdout(Stdio::piped()).spawn().unwrap();
    let (mut to, mut from) = (p.stdin.take().unwrap(), std::io::BufReader::new(p.stdout.take().unwrap()));
    let mut b = [0u8; 8];
    from.read_exact(&mut b).unwrap();
    let start = u64::from_le_bytes(b);
    let mut count = BTreeMap::<&str, usize>::new();
    let mut kinds = std::collections::BTreeSet::new();
    let (mut done, mut shown) = (0, 0);
    while done < n {
        let mut list: Vec<Case> = vec![];
        while list.len() < 64 {
            let mut w = r.next() as u32;
            for low in [0, 5, 16] { match r.below(12) { 0 => w |= 31 << low, 1 => w = w & !(31 << low) | (r.below(4) as u32) << low, _ => {} } }
            let mut ops = vec![];
            if decode(&w.to_le_bytes(), 0, &mut ops).is_none() { *count.entry("not read").or_default() += 1; continue }
            // Jumps go somewhere near, where a different way out waits, and constant data stands behind the code.
            let near = |r: &mut Rng| { let d = r.below(400) as i64 + 8; if r.below(2) == 0 { d } else { -d } };
            if w >> 26 & 31 == 5 && w >> 31 == 0 { w = w & !0x3ffffff | near(&mut r) as u32 & 0x3ffffff }
            else if ops.iter().any(|o| matches!(o, Op::Jump(..))) { let d = near(&mut r) as u32; w = if w >> 25 & 63 == 27 { w & !(0x3fff << 5) | (d & 0x3fff) << 5 } else { w & !(0x7ffff << 5) | (d & 0x7ffff) << 5 } }
            else if ops.iter().any(|o| matches!(o, Op::Load(_, a, ..) | Op::Touch { at: a, .. } if a.here)) { w = w & !(0x7ffff << 5) | (2048 + r.below(1000) as u32) << 5 }
            ops.clear();
            decode(&w.to_le_bytes(), 0, &mut ops).unwrap();
            if ops.iter().any(|o| matches!(o, Op::Call(_) | Op::Return)) { continue }
            let mut regs: [u64; 32] = std::array::from_fn(|_| r.value());
            regs[31] = PARTS[2] + 2048 + 16 * r.below(8);
            let (x, y) = (r.value(), if r.below(3) == 0 { regs[0] } else { r.value() });
            let y = if r.below(4) == 0 { x } else { y };
            let seed = r.next();
            let mem = content(seed, start);
            let write = ops.iter().any(|o| matches!(o, Op::Store(..) | Op::Atomic(..) | Op::Touch { write: true, .. }));
            // Where does it go with these registers? Then the base is changed until it goes to the edge of a page.
            let places = |regs: &[u64; 32]| { let mut m = model(regs, x, y, &mem, start); let mut v = vec![]; for o in &ops { match *o { Op::Load(_, a, s, _) | Op::Store(a, s, _) => v.push((m.lin(&a), s, 1, a)), Op::Atomic(a, s) => v.push((m.lin(&a), s, s, a)), Op::Touch { at, size, align, .. } => v.push((m.lin(&at), size, align, at)), _ => {} } m.run(&[*o]) } v };
            let list0 = places(&regs);
            let mut fits = true;
            if let Some(&(Known(at), _, _, e)) = list0.first() {
                let base = w >> 5 & 31;
                if !e.here && base != 31 {
                    let all = list0.iter().map(|p| p.1 as u64).sum::<u64>();
                    let want = if r.below(2) == 0 { PARTS[0] } else { PARTS[1] + 4096 - all };
                    regs[base as usize] = regs[base as usize].wrapping_add(want.wrapping_sub(at));
                }
                let inside = |a: u64, s: u64| (0..3).any(|k| a >= PARTS[k] && a + s <= PARTS[k] + 4096) || a >= start + 8192 && a + s <= start + 12288;
                fits = places(&regs).iter().all(|(a, s, z, _)| matches!(a, Known(a) if a % *z as u64 == 0 && inside(*a, *s as u64)));
            }
            if !fits { *count.entry("no such address, not run").or_default() += 1; continue }
            let m = { let mut m = model(&regs, x, y, &mem, start); let mut level = true; for o in &ops { m.run(&[*o]); level &= !matches!(m.r[31], Known(v) if v % 16 != 0) } level };
            if !m { *count.entry("stack pointer not a multiple of 16, not run").or_default() += 1; continue }
            let to = ops.iter().find_map(|o| match *o { Op::Jump(_, to) | Op::Go(to) => Some(to), _ => None }).unwrap_or(0);
            list.push(Case { word: w, ops, regs, x, y, seed, to, write });
        }
        let mut send = vec![];
        for c in &list {
            send.extend(c.word.to_le_bytes()); send.extend((c.write as u32).to_le_bytes()); send.extend(c.to.to_le_bytes());
            for v in c.regs.iter().chain([&entry(c.x, c.y), &c.seed]) { send.extend(v.to_le_bytes()) }
        }
        to.write_all(&send).unwrap();
        to.flush().unwrap();
        for c in &list {
            let mut out = vec![0u8; 344 + 3 * 4096];
            from.read_exact(&mut out).unwrap();
            let at = |i: usize| u64::from_le_bytes(out[8 * i..8 * i + 8].try_into().unwrap());
            done += 1;
            *count.entry("run").or_default() += 1;
            let mem = content(c.seed, start);
            let mut m = model(&c.regs, c.x, c.y, &mem, start);
            let j = c.ops.iter().position(|o| matches!(o, Op::Jump(..) | Op::Go(_)));
            m.run(&c.ops[..j.unwrap_or(c.ops.len())]);
            let mut wrong = String::new();
            if let Some(j) = j {
                *count.entry("jumps").or_default() += 1;
                let t = match c.ops[j] { Op::Jump(k, _) => m.holds(k), _ => Some(true) };
                if t.is_some_and(|t| t != (at(34) == 1)) { wrong += &format!(" jumped: {}", at(34)) }
                m.run(&c.ops[j..]);
            }
            if at(33) != 0 { wrong += &format!(" signal {}", at(33)) } else {
                for i in 0..40 { let v = if i < 32 { at(i) } else { at(i + 3) }; match m.r[i] { Known(k) if k != v => wrong += &format!(" r{i} is {v:x}, not {k:x}"), Most(k) if v > k => wrong += &format!(" r{i} is {v:x}, more than {k:x}"), _ => {} } }
                let f = at(32);
                for k in [Cond::Eq, Cond::Ne, Cond::Below, Cond::AboveEq, Cond::BelowEq, Cond::Above, Cond::Minus, Cond::Plus, Cond::Less, Cond::GreaterEq, Cond::LessEq, Cond::Greater] {
                    if m.holds(k).is_some_and(|t| Some(t) != k.among((f >> 28) as u8)) { wrong += &format!(" {k:?} is not {:?}", m.holds(k)) }
                }
                if !c.ops.iter().any(|o| matches!(o, Op::Flags(..) | Op::NoFlags | Op::Also(..))) && f != entry(c.x, c.y) { wrong += " flags changed" }
                for (k, from) in PARTS.iter().enumerate() {
                    let was: Vec<u8> = (0..512).flat_map(|i| mix(from + 8 * i ^ c.seed).to_le_bytes()).collect();
                    wrong += &m.memory(*from, &was, &out[344 + 4096 * k..][..4096]);
                }
            }
            if wrong.is_empty() { kinds.insert(c.word >> 10); } else {
                *count.entry("WRONG").or_default() += 1;
                shown += 1;
                if shown <= 30 { println!("{:08x} {wrong}\n    {:?}", c.word, c.ops) }
            }
        }
    }
    println!("{count:?}, {} different beginnings", kinds.len());
    if count.contains_key("WRONG") { std::process::exit(1) }
}
fn content(seed: u64, start: u64) -> impl Fn(u64, u32) -> u64 {
    let byte = move |a: u64| { let w = if a >= start + 8192 && a < start + 12288 { mix((a - start - 8192) / 8 + 1) } else { mix(a & !7 ^ seed) }; w >> (8 * (a & 7)) & 255 };
    move |a, n| (0..n as u64).fold(0, |v, i| v | byte(a.wrapping_add(i)) << (8 * i))
}
fn model<'a>(regs: &[u64; 32], x: u64, y: u64, mem: &'a dyn Fn(u64, u32) -> u64, start: u64) -> Model<'a> {
    Model::new(std::array::from_fn(|i| match i { 0..=31 => Known(regs[i]), 32..=37 => Known(regs[16 + 2 * (i - 32)]), 38 => Known(regs[0]), 39 => Known(regs[2]), _ => Most(u64::MAX) }), Some((Known(x), Known(y), 64, true)), mem, start)
}
