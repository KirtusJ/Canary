//! What the reader's operations mean, carried out on numbers. Shared by the tests that ask real processors.
use canary::check::*;
pub struct Rng(pub u64);
impl Rng {
    pub fn next(&mut self) -> u64 { self.0 ^= self.0 << 13; self.0 ^= self.0 >> 7; self.0 ^= self.0 << 17; self.0.wrapping_mul(0x2545F4914F6CDD1D) }
    pub fn below(&mut self, n: u64) -> u64 { (self.next() >> 20) % n }
    pub fn value(&mut self) -> u64 { let v = self.next(); match self.below(8) { 0 => v & 0xff, 1 => v & 0xffff, 2 => v & 0xffff_ffff, 3 => self.below(4), 4 => (v as i64 >> 56) as u64, 5 => 1 << self.below(64), 6 => (1u64 << self.below(64)).wrapping_sub(1), _ => v } }
}
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Val { Known(u64), Most(u64) }
use Val::*;
pub fn mask(w: u32) -> u64 { if w >= 64 { u64::MAX } else { (1 << w) - 1 } }
pub struct Model<'a> {
    pub r: [Val; REGS], pub flags: Option<(Val, Val, u32, bool)>, pub mem: &'a dyn Fn(u64, u32) -> u64,
    /// Four bits that are there instead of a comparison
    pub bits: Option<u8>,
    /// Where the instruction stands
    pub here: u64,
    /// What was written: where, how much, and what, if the reader says it
    pub wrote: Vec<(u64, u32, Option<Val>)>,
}
impl<'a> Model<'a> {
    pub fn new(r: [Val; REGS], flags: Option<(Val, Val, u32, bool)>, mem: &'a dyn Fn(u64, u32) -> u64, here: u64) -> Self { Model { r, flags, mem, bits: None, here, wrote: vec![] } }
    pub fn lin(&self, e: &Lin) -> Val {
        let mut v = (e.c as u64).wrapping_add(if e.here { self.here } else { 0 });
        for (r, k) in e.t { if k != 0 { match self.r[r as usize] { Known(x) => v = v.wrapping_add(x.wrapping_mul(k as u64)), Most(m) => return if k == 1 && e.t.iter().all(|t| t.1 == 0 || t.0 == r) && e.c == 0 { Most(m) } else { Most(u64::MAX) } } } }
        Known(v)
    }
    pub fn cut(v: Val, w: u32) -> Val { match v { Known(v) => Known(v & mask(w)), Most(m) => Most(m.min(mask(w))) } }
    pub fn run(&mut self, ops: &[Op]) {
        for op in ops {
            match *op {
                Op::Set(r, e, w) => self.r[r as usize] = Self::cut(self.lin(&e), w),
                Op::Any(r, m) => self.r[r as usize] = Most(m),
                Op::Split(r, e, w, k, p) => self.r[r as usize] = match Self::cut(self.lin(&e), w) {
                    Known(v) => Known(match p { Part::Shift => v >> k, Part::Low => v & mask(k), Part::Align => v & !mask(k), Part::Signed => ((v << (64 - w)) as i64 >> (64 - w) >> k) as u64 & mask(w) }),
                    Most(m) => Most(match p { Part::Shift => m >> k, Part::Low => m.min(mask(k)), Part::Align => m, Part::Signed => mask(w) }),
                },
                Op::Sign(r, e, w, to) => self.r[r as usize] = match self.lin(&e) { Known(v) => Known(((v << (64 - w)) as i64 >> (64 - w)) as u64 & mask(to)), _ => Most(mask(to)) },
                Op::Bits(r, a, b, w, j) => self.r[r as usize] = match (Self::cut(self.lin(&a), w), Self::cut(self.lin(&b), w)) {
                    (Known(x), Known(y)) if j != Join::Under => Known(match j { Join::And => x & y, Join::Or => x | y, _ => x ^ y }),
                    (Known(a) | Most(a), Known(b) | Most(b)) => Most(match j { Join::And | Join::Under => a.min(b), _ => a.saturating_add(b).min(mask(w)) }),
                },
                Op::Times(r, a, b, w) => self.r[r as usize] = match (self.lin(&a), self.lin(&b)) { (Known(a), Known(b)) => Known(a.wrapping_mul(b) & mask(w)), _ => Most(mask(w)) },
                Op::Find(r, e, w, d) => self.r[r as usize] = match Self::cut(self.lin(&e), w) { Known(0) => Most(if d { w as u64 } else { u64::MAX }), Known(v) => Most(63 - v.leading_zeros() as u64), _ => Most(if d { mask(w) } else { u64::MAX }) },
                Op::Top(r, e, w) => self.r[r as usize] = match Self::cut(self.lin(&e), w) { Known(v) if v != 0 => Most(w as u64 - 1), _ => Most(u64::MAX) },
                Op::Load(r, a, n, s) => self.r[r as usize] = match self.lin(&a) { Known(a) => { let v = (self.mem)(a, n); let k = 64 - 8 * n; Known(if s == 0 { v } else { ((v << k) as i64 >> k) as u64 & mask(s) }) } _ => Most(u64::MAX) },
                Op::Flags(a, b, w, f) => { self.flags = Some((Self::cut(self.lin(&a), w), Self::cut(self.lin(&b), w), w, f)); self.bits = None }
                Op::NoFlags => { self.flags = None; self.bits = None }
                Op::Also(c, a, b, w, f, bits) => match self.holds(c) {
                    Some(true) => { self.flags = Some((Self::cut(self.lin(&a), w), Self::cut(self.lin(&b), w), w, f)); self.bits = None }
                    Some(false) => { self.flags = None; self.bits = Some(bits) }
                    None => { self.flags = None; self.bits = None }
                },
                Op::Store(a, s, v) => if let Known(a) = self.lin(&a) { self.wrote.push((a, s, v.map(|v| Self::cut(self.lin(&v), 8 * s)))) },
                Op::Touch { at, size, write: true, .. } => if let Known(a) = self.lin(&at) { self.wrote.push((a, size, None)) },
                Op::Atomic(a, s) => if let Known(a) = self.lin(&a) { self.wrote.push((a, s, None)) },
                Op::Span(a, n, u, true) => if let (Known(a), Known(n)) = (self.lin(&a), self.lin(&n)) { self.wrote.push((a, n as u32 * u, None)) },
                Op::Pick(r, c, a, b, w) => self.r[r as usize] = match self.holds(c) { Some(t) => Self::cut(self.lin(if t { &a } else { &b }), w), None => Most(mask(w)) },
                Op::Divide(q, r, a, b, w, _) => { let (x, y) = (Self::cut(self.lin(&a), w), Self::cut(self.lin(&b), w)); if let (Known(x), Known(y @ 1..)) = (x, y) { self.r[q as usize] = Known(x / y); self.r[r as usize] = Known(x % y) } else { self.r[q as usize] = if y == Known(0) { Known(0) } else { Most(u64::MAX) }; self.r[r as usize] = Most(u64::MAX) } }
                _ => {}
            }
        }
    }
    pub fn holds(&self, c: Cond) -> Option<bool> {
        if let Some(b) = self.bits { return c.among(b) }
        let (Known(x), Known(y), w, full) = self.flags? else { return None };
        let s = |v: u64| (v << (64 - w)) as i64;
        use Cond::*;
        if !full && !matches!(c, Eq | Ne) { return None }
        Some(match c { Eq => x == y, Ne => x != y, Below => x < y, BelowEq => x <= y, Above => x > y, AboveEq => x >= y, Less => s(x) < s(y), LessEq => s(x) <= s(y), Greater => s(x) > s(y), GreaterEq => s(x) >= s(y), Minus if y == 0 => s(x) < 0, Plus if y == 0 => s(x) >= 0, _ => return None })
    }
    /// What a step did to memory, against what the reader says: `was` and `is` are one part of memory from `from` on.
    pub fn memory(&self, from: u64, was: &[u8], is: &[u8]) -> String {
        let mut wrong = String::new();
        let mut free = vec![false; was.len()];
        for (k, (a, s, v)) in self.wrote.iter().enumerate() {
            let Some(o) = a.checked_sub(from).map(|o| o as usize).filter(|o| o + *s as usize <= was.len()) else { continue };
            free[o..o + *s as usize].fill(true);
            // What was written later may lie on top of it.
            if self.wrote[k + 1..].iter().any(|(b, t, _)| *b < a + *s as u64 && *a < b + *t as u64) { continue }
            let v = match v { Some(Known(v)) => *v, _ => continue };
            if is[o..o + *s as usize] != v.to_le_bytes()[..*s as usize] { wrong += &format!(" at {a:x} stands {:x?}, not {v:x}", &is[o..o + *s as usize]) }
        }
        for i in 0..was.len() { if !free[i] && was[i] != is[i] { wrong += &format!(" {:x} was changed", from + i as u64); break } }
        wrong
    }
}
