//! The scout: finds landings, facts, reasons and an end for code nobody has explained. It only proposes.
//!
//! It walks the code as the checker does and remembers how each landing was reached. What the arrivals have in common becomes
//! the shape of the landing: which registers move together, and by how much. Then every simple comparison between the
//! values there is tried, and those that hold on every arrival are kept, until nothing changes any more.
use crate::lp::{bounds, least, plainly, prove, reason, rounded, Least, WORK};
use canary::{check::*, module::Recorded, module::Writer, sum::Sum};
use std::collections::{BTreeMap, BTreeSet, HashMap, VecDeque};

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Debug)]
enum Place { Reg(Reg), Slot(i64, u32), /** What stands above a narrow input in this register, and means nothing */ Above(Reg) }
#[derive(Clone)]
struct Arrival { values: BTreeMap<Place, Sum>, facts: Vec<Sum>, known: HashMap<Sum, Option<i128>>, /** How many of the facts were only assumed at the landing it comes from */ own: usize, /** How many there were before rounding */ plain: usize, /** Comes from a time when the landing looked different */ stale: bool }
#[derive(Clone, Default)]
struct Shape { seen: bool, values: Vec<(Place, Sum)>, /** Where each name comes from: a place, what to take off, what to divide by */ names: Vec<(Place, Sum, i128)>, facts: BTreeMap<Vec<(u32, i128)>, (i128, u32)>, dropped: BTreeSet<Vec<(u32, i128)>> }
type Key = (Option<usize>, usize, bool);

/// A fact a person or a model believes: at a place in the code, a sum of registers, contract names and a number is not negative.
#[derive(Clone, Debug)]
pub struct Hint { pub at: usize, pub regs: Vec<(Reg, i128)>, pub names: Vec<(u32, i128)>, pub c: i128 }

/// Answers questions about the present state. Used while exploring and for the final record.
#[derive(Default)]
struct Finder { /** The landing where the way being walked began */ here: Option<usize>, /** Where in the code, and the landings, for keeping track of what is needed */ now: usize, lands: Vec<usize>, waiting: VecDeque<(Sum, usize, usize)>, uses: Vec<(Option<(usize, usize)>, Option<usize>, Vec<u32>)>, facts_of: Vec<Vec<Sum>>, regions: Vec<Region>, shapes: Vec<Shape>, shared: u32, tables: bool, memo: HashMap<Sum, Proof>, memo_for: Vec<Sum>, values: Vec<Sum>, contracts: Vec<Contract>, /** Names for what stands above narrow inputs */ above: Vec<u32>, /** Places in the stack that addresses are counted from */ lent: BTreeSet<i64>, round: Option<(u32, i64)> }
impl Finder {
    fn low(&mut self, f: &[Sum], g: &Sum) -> Option<i128> { if g.is_number() { return Some(g.c) } match least(f, g) { Least::Is(v, _) => Some(v), Least::Never(_) => Some(1 << 80), Least::Open => None } }
    fn sure(&mut self, f: &[Sum], g: &Sum) -> bool { if g.is_number() { g.c >= 0 } else { prove(f, g).is_some() } }
    /// t for x - m·t in low..low+m or, for differences, -m..m
    fn turn(&mut self, f: &[Sum], x: &Sum, m: i128, low: i128, high: i128) -> Option<Sum> {
        let t = Sum { c: 0, t: x.t.iter().filter(|t| t.1 % m == 0).map(|t| (t.0, t.1 / m)).collect() };
        let rest = x.plus(&t, -m)?;
        if rest.is_number() { let k = (rest.c - low).div_euclid(m); return if rest.c - k * m <= high { t.shift(k) } else { None } }
        let mut tried = None;
        for v in bounds(f, &rest) {
            let v = match v { Least::Is(v, _) => v, Least::Never(_) => return Some(t), Least::Open => continue };
            let k = (v - low).div_euclid(m);
            if tried == Some(k) { continue }
            tried = Some(k);
            let up = Sum::number(high).sub(&rest.shift(-k * m)?)?;
            if self.sure(f, &up) { return t.shift(k) }
        }
        None
    }
    /// What a condition tells, computed as the checker will.
    fn told(&mut self, s: &State, c: Cond) -> Vec<Sum> {
        use Cond::*;
        let Some((x, y, w, full)) = s.flags.clone() else { return vec![] };
        let c = match c { Minus if full && y == Sum::number(0) => Less, Plus if full && y == Sum::number(0) => GreaterEq, Minus | Plus => Unknown, c => c };
        let all = || Some(match c {
            Unknown => vec![],
            Eq | Ne => {
                let d = y.sub(&x)?;
                let (t, positive) = self.differ(s, &d, w, c == Eq)?;
                let d = d.plus(&t, -(1 << w))?;
                let n = d.times(-1)?;
                if c == Eq { vec![d, n] } else { vec![if positive { d } else { n }.shift(-1)?] }
            }
            _ if !full => vec![],
            _ => {
                let (a, b, k) = match c { Below | Less => (x, y, 1), BelowEq | LessEq => (x, y, 0), Above | Greater => (y, x, 1), _ => (y, x, 0) };
                let mut told = vec![b.sub(&a)?.shift(-k)?];
                if s.plain == Some(false) && k == 1 && !a.is_number() && !b.is_number() { told.push(b.shift(-1)?) }
                told
            }
        });
        all().unwrap_or_default().into_iter().map(Sum::tight).collect()
    }
}
impl Helper for Finder {
    fn reason(&mut self, s: &State, goal: &Sum) -> Option<Proof> {
        // Straight code asks the same again and again.
        let same = s.facts.len() >= self.memo_for.len() && s.facts[..self.memo_for.len()] == self.memo_for[..];
        if !same { self.memo.clear() }
        if !same || s.facts.len() != self.memo_for.len() { self.memo_for = s.facts.clone() }
        let r = match self.memo.get(goal) { Some(r) if r.first.is_empty() => Some(r.clone()), _ => prove(&s.facts, goal) };
        if let Some(r) = &r { let what = if self.waiting.front().is_some_and(|w| w.0 == *goal) { self.waiting.pop_front().map(|w| (w.1, w.2)) } else { None }; self.used(what, r) }
        if let Some(r) = &r { self.memo.insert(goal.clone(), r.clone()); }
        r
    }
    fn wrap(&mut self, s: &State, x: &Sum, w: u32, signed: bool) -> Option<Sum> {
        let m = 1i128 << w;
        let low = if signed { -(m / 2) } else { 0 };
        self.turn(&s.facts, x, m, low, low + m - 1)
    }
    fn differ(&mut self, s: &State, d: &Sum, w: u32, equal: bool) -> Option<(Sum, bool)> {
        let m = 1i128 << w;
        let t = self.turn(&s.facts, d, m, -m + 1, m - 1).or_else(|| {
            // Seen from the other side the same difference can be easier to bound.
            let n = d.times(-1)?;
            self.turn(&s.facts, &n, m, -m + 1, m - 1)?.times(-1)
        })?;
        if equal { return Some((t, true)) }
        // Not zero helps only if the side is known. A number has two such readings; the one closer to zero says more.
        let far = |k: i128, me: &mut Self| { let v = t.shift(k).and_then(|t| d.plus(&t, -m)); let n = v.as_ref().and_then(|v| v.times(-1)); [v, n].iter().flatten().filter_map(|g| me.low(&s.facts, g)).map(|v| v.abs()).min().unwrap_or(i128::MAX) };
        let mut order: Vec<(i128, i128)> = [0, 1, -1].iter().map(|k| (far(*k, self), *k)).collect();
        order.sort();
        for (_, k) in order {
            let t = t.shift(k)?;
            let v = d.plus(&t, -m)?;
            let n = v.times(-1)?;
            if self.sure(&s.facts, &v) && self.sure(&s.facts, &Sum::number(m - 1).sub(&v)?) { return Some((t, true)) }
            if self.sure(&s.facts, &n) && self.sure(&s.facts, &Sum::number(m - 1).sub(&n)?) { return Some((t, false)) }
        }
        None
    }
    fn memory(&mut self, s: &State, at: &Sum, size: u32, _: bool) -> Option<(usize, Sum)> {
        let bases: Vec<u32> = self.regions.iter().filter_map(|r| r.base.t.first().map(|t| t.0)).collect();
        for (x, zero) in [Some((STACK_NAME, 0)), self.round].into_iter().flatten() {
            if at.of(x) != 1 { continue }
            self.lent.insert(at.c as i64 + zero);
            // Counted down from somewhere: then the lowest place that can be reached
            if let Some(v) = at.sub(&Sum::name(x)).and_then(|o| self.low(&s.facts, &o)) { if v.abs() < 1 << 24 { self.lent.insert(v as i64 + zero); } }
        }
        let mut best = None;
        for (k, r) in self.regions.clone().iter().enumerate() {
            let Some(b) = r.base.t.first() else { continue };
            // An aligned pointer has lost its base. It is where the facts say.
            if at.of(b.0) == 0 && r.bytes != Sum::number(0) && !at.t.iter().any(|t| bases.contains(&t.0)) {
                if let Some(o) = at.sub(&r.base) { if self.low(&s.facts, &o).is_some_and(|v| v >= 0) { return Some((k, Sum::number(0))) } }
            }
            if at.of(b.0) != 1 || at.t.iter().any(|t| t.0 != b.0 && bases.contains(&t.0)) || r.bytes == Sum::number(0) && size > 0 { continue }
            let offset = at.sub(&r.base)?;
            let m = 1i128 << 64;
            let t = Sum { c: 0, t: offset.t.iter().filter(|t| t.1 % m == 0).map(|t| (t.0, t.1 / m)).collect() };
            let rest = offset.plus(&t, -m)?;
            let t = match self.low(&s.facts, &rest) { Some(v) if v < 1 << 79 => t.shift(v.div_euclid(m))?, _ => t };
            best = Some((k, t.clone()));
            // An index that was compared after it could have wrapped: how often it did has a name already.
            for (x, w, q) in &s.parts {
                let Some(y) = x.t.first() else { continue };
                let z = rest.of(y.0) / y.1;
                if *w != 64 || z == 0 || rest.t.len() != x.t.len() || !x.t.iter().all(|t| rest.of(t.0) == z * t.1) { continue }
                let u = t.sub(&Sum::number(t.c))?.plus(&Sum::name(*q), z)?;
                let Some(inside) = offset.plus(&u, -m) else { continue };
                let Some(v) = self.low(&s.facts, &inside) else { continue };
                let (Some(u), Some(inside)) = (u.shift(v.div_euclid(m)), inside.shift(-v.div_euclid(m) * m)) else { continue };
                let Some(room) = r.bytes.sub(&inside).and_then(|r| r.shift(-(size as i128))) else { continue };
                if self.sure(&s.facts, &inside) && self.sure(&s.facts, &room) { best = Some((k, u)); break }
            }
            if self.regions.len() == 1 { break }
        }
        best
    }
    fn bits(&mut self, s: &State, x: &Sum) -> Option<u32> {
        if !self.sure(&s.facts, &x.shift(-1)?) { return None }
        let v = -self.low(&s.facts, &x.times(-1)?)?;
        if v < 1 { return Some(1) }
        Some(128 - (v as u128).leading_zeros())
    }
    fn table(&mut self, s: &State, offset: &Sum, size: u32) -> Option<(usize, usize)> {
        if !self.tables { return None }
        let from = self.low(&s.facts, offset)?;
        let to = -self.low(&s.facts, &offset.times(-1)?)? + size as i128;
        let z = size as i128;
        if from < 0 || to > 1 << 20 || from > to || (to - from) % z != 0 || offset.t.iter().any(|t| t.1 % z != 0) { return None }
        Some((from as usize, to as usize))
    }
    fn at(&mut self, p: usize) { self.now = p }
    fn arrive(&mut self, s: &State, i: Option<usize>) -> Option<Way> {
        if self.dead(s) { let p = prove(&s.facts, &Sum::number(-1))?; self.used(None, &p); return Some(Way::Never(p)) }
        let i = i?;
        let names = self.sigma(i, &s.facts, |p| match p { Place::Reg(r) => Some(self.split(s.regs[*r as usize].as_ref()?).0), Place::Above(r) => Some(self.split(s.regs[*r as usize].as_ref()?).1), Place::Slot(at, n) => s.slots.iter().find(|x| x.at == *at && x.size == *n).map(|x| x.value.clone()) })?;
        self.waiting.clear();
        if let Some(facts) = self.facts_of.get(i) {
            for (k, f) in facts.iter().enumerate() { if let Some(g) = f.replace(|n| if n < self.shared { Some(Sum::name(n)) } else { names.get((n - self.shared) as usize).cloned() }) { let g = g.tight(); if !(g.is_number() && g.c >= 0) { self.waiting.push_back((g, i, k)) } } }
        }
        Some(Way::Names(names))
    }
    fn choice(&mut self, s: &State, c: Cond, x: &Sum, y: &Sum) -> Option<Vec<Sum>> {
        let v = Sum::name(s.names - 1);
        let mut f = [s.facts.clone(), s.facts.clone()];
        f[0].extend(self.told(s, c));
        f[1].extend(self.told(s, c.not()));
        let mut values = vec![Sum::number(0), x.clone(), y.clone()];
        values.extend(self.values.iter().cloned());
        for r in s.regs.iter().flatten() { if !values.contains(r) && !r.is_number() && !r.t.iter().any(|t| self.regions.iter().any(|g| g.base.of(t.0) != 0)) { values.push(r.clone()) } }
        let mut out: Vec<Sum> = vec![];
        for z in &values {
            for k in [1, -1] {
                // k·(v - z) is at least the smaller of what both choices give
                let a = x.sub(z).and_then(|d| d.times(k)).and_then(|g| self.low(&f[0], &g));
                let b = y.sub(z).and_then(|d| d.times(k)).and_then(|g| self.low(&f[1], &g));
                if let (Some(a), Some(b)) = (a, b) {
                    let low = a.min(b);
                    if low < 1 << 79 { if let Some(g) = v.sub(z).and_then(|d| d.times(k)).and_then(|g| g.shift(-low)) { if !out.contains(&g) { out.push(g) } } }
                }
            }
        }
        if out.is_empty() { None } else { Some(out) }
    }
    fn call(&mut self, s: &State, f: usize, inputs: &[Sum]) -> Option<Vec<Sum>> {
        let c = self.contracts[f].clone();
        let count = c.inputs.len() as u32;
        (0..c.free).map(|j| {
            let mut tries = vec![];
            for (k, base) in c.inputs.iter().zip(inputs) {
                let Kind::Memory { bytes, mode, .. } = k else { continue };
                let n = bytes.of(count + j);
                if n <= 0 || bytes.t.iter().any(|t| t.0 >= count && t.0 != count + j) { continue }
                // As much as there is behind the address
                let rest = Sum { c: bytes.c, t: bytes.t.iter().filter(|t| t.0 < count).cloned().collect() }.replace(|x| inputs.get(x as usize).cloned())?;
                let (i, t) = self.memory(s, base, 0, *mode == Mode::Write)?;
                let r = &self.regions[i];
                let have = r.bytes.sub(&base.sub(&r.base)?.plus(&t, -(1 << 64))?)?.sub(&rest)?;
                if have.t.iter().all(|t| t.1 % n == 0) { tries.push(Sum { c: have.c.div_euclid(n), t: have.t.iter().map(|t| (t.0, t.1 / n)).collect() }) }
            }
            if tries.is_empty() { return Some(Sum::number(0)) }
            // The smallest fits everywhere.
            Some(tries.iter().find(|a| tries.iter().all(|b| b.sub(a).is_some_and(|d| self.sure(&s.facts, &d)))).unwrap_or(&tries[0]).clone())
        }).collect()
    }
}
impl Finder {
    /// The number, and what stands above a narrow input
    fn split(&self, v: &Sum) -> (Sum, Sum) {
        // Such names can also come from the landing where this way began.
        let from = if self.facts_of.is_empty() { self.here } else { self.lands.iter().rposition(|l| *l <= self.now) };
        let (above, low): (Vec<_>, Vec<_>) = v.t.iter().partition(|t| self.above.contains(&t.0) || t.0 >= self.shared && from.and_then(|f| self.shapes[f].names.get((t.0 - self.shared) as usize)).is_some_and(|n| matches!(n.0, Place::Above(_))));
        (Sum { c: v.c, t: low }, Sum { c: 0, t: above })
    }
    fn used(&mut self, what: Option<(usize, usize)>, p: &Proof) {
        if self.facts_of.is_empty() { return }
        let way = self.lands.iter().rposition(|l| *l <= self.now);
        self.uses.push((what, way, p.first.iter().map(|f| &f.1).chain([&p.last]).flat_map(|r| r.facts.iter().map(|f| f.0)).collect()));
    }
    /// What the names of a landing are, seen from an arrival.
    fn sigma(&self, i: usize, facts: &[Sum], value: impl Fn(&Place) -> Option<Sum>) -> Option<Vec<Sum>> {
        self.shapes[i].names.iter().map(|(p, off, by)| part_of(&value(p)?.sub(off)?, *by, facts)).collect()
    }
    /// Only facts learned from a branch can contradict the others. That is rare and costs time, so ask with the newest ones.
    fn dead(&mut self, s: &State) -> bool {
        s.facts.iter().rev().take(3).any(|f| { let Some(n) = f.times(-1) else { return false }; matches!(least(&s.facts, &n), Least::Never(_)) || self.low(&s.facts, &n).is_some_and(|v| v > 0) })
    }
}

/// With NOTES=1 the scout says what it tries. For those who work on it.
fn notes() -> bool { static N: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *N.get_or_init(|| std::env::var_os("NOTES").is_some()) }
/// Reads and writes of registers, for finding out which ones matter at a landing.
fn uses(op: &Op, m: &Machine, all: &[Function], calls: &[(usize, usize)], at: usize, has_output: bool) -> (u64, u64) {
    let l = |e: &Lin| e.t.iter().filter(|t| t.1 != 0).fold(0u64, |v, t| v | 1 << t.0);
    let b = |r: Reg| 1u64 << r;
    match op {
        Op::Set(r, e, _) | Op::Split(r, e, ..) | Op::Sign(r, e, ..) | Op::Find(r, e, ..) | Op::Top(r, e, _) | Op::Load(r, e, ..) => (l(e), b(*r)),
        Op::Any(r, _) => (0, b(*r)),
        Op::Bits(r, x, y, ..) | Op::Times(r, x, y, _) | Op::Pick(r, _, x, y, _) => (l(x) | l(y), b(*r)),
        Op::Store(a, _, v) => (l(a) | v.as_ref().map_or(0, l), 0),
        Op::Touch { at, .. } => (l(at), 0),
        Op::Atomic(a, _) => (l(a), 0),
        Op::Flags(x, y, ..) | Op::Also(_, x, y, ..) => (l(x) | l(y), 0),
        Op::Divide(q, r, x, y, _, _) => (l(x) | l(y), b(*q) | b(*r)),
        Op::Zero(x, _) => (l(x), 0),
        Op::Span(a, n, ..) => (l(a) | l(n), 0),
        Op::Call(_) => {
            let k = calls.iter().find(|c| c.0 == at).map_or(m.inputs.len(), |c| all[c.1].contract.inputs.iter().filter(|k| !matches!(k, Kind::Fraction(_))).count());
            let read = m.inputs[..k.min(m.inputs.len())].iter().fold(b(m.stack), |v, r| v | b(*r));
            (read, (0..TEMP).filter(|r| *r != m.stack && !m.kept.contains(r)).fold(0, |v, r| v | b(r)))
        }
        Op::Return => (m.kept.iter().fold(b(m.stack) | if has_output { b(m.output) } else { 0 }, |v, r| v | b(*r)), 0),
        // The last call as a jump
        Op::Go(_) if calls.iter().any(|c| c.0 == at) => (uses(&Op::Call(0), m, all, calls, at, false).0 | m.kept.iter().fold(b(m.stack), |v, r| v | b(*r)), 0),
        Op::NoFlags | Op::Needs(_) | Op::Go(_) | Op::Jump(..) => (0, 0),
    }
}

pub struct Found { pub body: Body, pub proof: Vec<u8> }
struct Step { ops: Vec<Op>, len: usize }
pub struct Scout<'a> { m: &'a Machine, all: Vec<Function>, which: usize, steps: BTreeMap<usize, Step>, live: BTreeMap<usize, u128>, /** Places in the stack, in the order of their bits. From the start, or from the rounded pointer */ places: Vec<(u8, i64)>, /** Look at everything, even at what seems not to matter */ everything: bool, /** All places a jump goes to */ lands: Vec<usize>, /** Numbers each register is compared with */ limits: BTreeMap<Reg, BTreeSet<i128>>, arrivals: Vec<BTreeMap<Key, Arrival>>, finder: Finder, hints: Vec<Hint>, /** Work after which an attempt is given up */ pub limit: u64, /** By all attempts before */ pub spent: u64, trouble: BTreeMap<usize, Refusal>, deep: i64, starts: usize, rich: bool, start: Vec<Sum>, budget: usize, parts: Vec<(Sum, u32)>, /** What stands at fixed places in the stack, and whether it is a register to be given back */ fixed: BTreeMap<i64, bool>, /** Where the stack pointer is rounded down */ pub round: (i64, u32), /** The order in which landings are visited: whoever leads to one comes first, except around circles */ turn: Vec<usize> }

impl<'a> Scout<'a> {
    /// The places where a jump arrives. A hint about any other place is not looked at.
    pub fn landings(&self) -> &[usize] { &self.lands }
    pub fn new(m: &'a Machine, all: &[Function], which: usize, hints: Vec<Hint>) -> Self {
        Scout { m, all: all.to_vec(), which, steps: BTreeMap::new(), live: BTreeMap::new(), places: vec![], everything: false, lands: vec![], limits: BTreeMap::new(), arrivals: vec![], finder: Finder { tables: true, ..Default::default() }, hints, limit: 3_000_000, spent: 0, trouble: BTreeMap::new(), deep: 0, starts: 0, rich: false, start: vec![], budget: 0, parts: vec![], fixed: BTreeMap::new(), round: (0, 0), turn: vec![] }
    }
    fn body(&self) -> &Body { self.all[self.which].body.as_ref().unwrap() }
    fn body_mut(&mut self) -> &mut Body { self.all[self.which].body.as_mut().unwrap() }
    fn no(at: usize, why: Why) -> Refusal { Refusal { at, why, goal: None } }

    /// Every instruction that can run, and every place a jump goes to.
    fn read(&mut self) -> Result<(), Refusal> {
        let code = self.body().code.clone();
        let mut open = vec![0usize];
        let mut lands = BTreeSet::new();
        let mut features = 0;
        while let Some(mut at) = open.pop() {
            while !self.steps.contains_key(&at) {
                let mut ops = vec![];
                let Some(len) = (self.m.decode)(&code, at, &mut ops).filter(|n| at + n <= code.len()) else { return Err(Self::no(at, Why::Instruction)) };
                let mut ends = false;
                for op in &ops {
                    match *op {
                        // What is called needs its features here, too.
                        Op::Go(_) if self.calls(at) => { features |= self.called(at); ends = true }
                        Op::Call(_) => features |= self.called(at),
                        Op::Go(to) | Op::Jump(_, to) => {
                            if to < 0 || to >= code.len() as i64 { return Err(Self::no(at, Why::Leaves)) }
                            lands.insert(to as usize);
                            open.push(to as usize);
                            ends |= matches!(op, Op::Go(_));
                        }
                        Op::Return => ends = true,
                        Op::Needs(f) => features |= f,
                        _ => {}
                    }
                }
                self.steps.insert(at, Step { ops, len });
                if ends { break }
                at += len;
            }
        }
        // Instructions must not overlap, and nothing may stand where nothing runs.
        let mut end = 0;
        let mut clean = code.clone();
        for (&at, s) in &self.steps {
            if at < end { return Err(Self::no(at, Why::Landings)) }
            clean[end..at].fill(self.m.fill);
            end = at + s.len;
        }
        clean[end..].fill(self.m.fill);
        clean.truncate(end);
        // After a gap nobody falls into the next instruction, so it is reached by a jump and is a landing already.
        let b = self.body_mut();
        b.code = clean;
        b.features = features;
        b.landings = lands.iter().map(|&at| Landing { at, ..Default::default() }).collect();
        b.stack = 1 << 20;
        b.ends = false;
        self.arrivals = vec![BTreeMap::new(); lands.len()];
        self.finder.shapes = vec![Shape::default(); lands.len()];
        self.lands = lands.into_iter().collect();
        for s in self.steps.values() { for op in &s.ops { if let Op::Flags(x, y, ..) = op { for (x, y) in [(x, y), (y, x)] { if x.t[0].1 == 1 && x.t[1].1 == 0 && y.t[0].1 == 0 && y.t[1].1 == 0 { self.limits.entry(x.t[0].0).or_default().insert(y.c as i128 - x.c as i128); } } } } }
        self.matters();
        Ok(())
    }

    /// Which registers and places in the stack have to do with addresses, jumps or divisors, and which only carry data?
    /// A wrong answer costs a fact, never safety. Bits: registers, then whether the flags are asked for, then places.
    fn matters(&mut self) {
        const FLAGS: u128 = 1 << REGS;
        let c = self.all[self.which].contract.clone();
        let has_output = match c.output { Some(Kind::Number(..)) => !c.gives.is_empty(), Some(Kind::Same(_)) => true, _ => false };
        let calls = self.body().calls.clone();
        let m = self.m;
        // Registers at a fixed distance from the stack pointer at the start (0) or from the rounded one (1)
        type Fixed = [Option<(u8, i64)>; REGS];
        let mut fixed: BTreeMap<usize, Fixed> = BTreeMap::new();
        let mut first: Fixed = [None; REGS];
        first[m.stack as usize] = Some((0, 0));
        let mut open = vec![(0usize, first)];
        let find = |f: &Fixed, e: &Lin| match (e.here, e.t) { (false, [(r, 1), (_, 0)]) => f[r as usize].map(|(t, c)| (t, c + e.c)), _ => None };
        while let Some((mut at, mut f)) = open.pop() {
            while let Some(s) = self.steps.get(&at) {
                match fixed.get_mut(&at) {
                    Some(old) => { let mut new = *old; for (a, b) in new.iter_mut().zip(&f) { if *a != *b { *a = None } } if new == *old { break } *old = new; f = new }
                    None => { fixed.insert(at, f); }
                }
                let mut ends = false;
                for op in &s.ops {
                    match op {
                        Op::Set(r, e, 64) => f[*r as usize] = find(&f, e),
                        Op::Split(r, e, 64, _, Part::Align) if find(&f, e).is_some() => f[*r as usize] = Some((1, 0)),
                        Op::Go(to) if !calls.iter().any(|c| c.0 == at) => { open.push((*to as usize, f)); ends = true }
                        Op::Jump(_, to) => open.push((*to as usize, f)),
                        Op::Go(_) | Op::Return => ends = true,
                        _ => { let (_, w) = uses(op, m, &self.all, &calls, at, true); for (r, v) in f.iter_mut().enumerate() { if w >> r & 1 == 1 && r != m.stack as usize { *v = None } } }
                    }
                }
                if ends { break }
                at += s.len;
            }
        }
        let mut places: Vec<(u8, i64)> = vec![];
        let mut place = |f: &Fixed, e: &Lin| -> Option<u128> { let p = find(f, e)?; let i = places.iter().position(|q| *q == p).unwrap_or_else(|| { places.push(p); places.len() - 1 }); if i < 80 { Some(1 << (REGS + 1 + i)) } else { None } };
        // Every operation with the place in the stack it reads or writes
        let mut list: BTreeMap<usize, Vec<(Op, Option<u128>)>> = BTreeMap::new();
        for (&at, s) in &self.steps {
            let Some(mut f) = fixed.get(&at).copied() else { continue };
            let l = s.ops.iter().map(|op| {
                let p = match op { Op::Load(_, a, ..) | Op::Store(a, ..) => place(&f, a), _ => None };
                match op { Op::Set(r, e, 64) => f[*r as usize] = find(&f, e), Op::Split(r, e, 64, _, Part::Align) if find(&f, e).is_some() => f[*r as usize] = Some((1, 0)), _ => { let (_, w) = uses(op, m, &self.all, &calls, at, true); for (r, v) in f.iter_mut().enumerate() { if w >> r & 1 == 1 && r != m.stack as usize { *v = None } } } }
                (*op, p)
            }).collect();
            list.insert(at, l);
        }
        let regs = |e: &Lin| e.t.iter().filter(|t| t.1 != 0).fold(0u128, |v, t| v | 1 << t.0);
        // Forward: what can be data, read from memory or made of it
        let mut data: BTreeMap<usize, u128> = BTreeMap::from([(0, 0)]);
        let mut before: BTreeMap<usize, Vec<u128>> = BTreeMap::new();
        loop {
            let mut changed = false;
            let mut join = |data: &mut BTreeMap<usize, u128>, at: usize, v: u128| { let o = data.get(&at).copied(); if o.is_none_or(|o| o | v != o) { data.insert(at, o.unwrap_or(0) | v); changed = true } };
            for (&at, l) in &list {
                let Some(mut d) = data.get(&at).copied() else { continue };
                let mut ends = false;
                let each = before.entry(at).or_default();
                each.clear();
                for (op, p) in l {
                    each.push(d);
                    let mut set = |r: Reg, v: bool| if v { d |= 1 << r } else { d &= !(1 << r) };
                    match op {
                        Op::Set(r, e, _) | Op::Split(r, e, ..) | Op::Sign(r, e, ..) | Op::Find(r, e, ..) | Op::Top(r, e, _) => { let v = d & regs(e) != 0; if v { d |= 1 << r } else { d &= !(1 << r) } }
                        Op::Bits(r, x, y, ..) | Op::Times(r, x, y, _) | Op::Pick(r, _, x, y, _) => { let v = d & (regs(x) | regs(y)) != 0; if v { d |= 1 << r } else { d &= !(1 << r) } }
                        Op::Any(r, _) => set(*r, true),
                        Op::Load(r, ..) => { let v = p.is_none_or(|p| d & p != 0); if v { d |= 1 << r } else { d &= !(1 << r) } }
                        Op::Store(_, _, v) => if let Some(p) = p { if v.as_ref().is_none_or(|v| d & regs(v) != 0) { d |= p } else { d &= !p } },
                        Op::Divide(q, r, x, y, _, _) => { let v = d & (regs(x) | regs(y)) != 0; for r in [q, r] { if v { d |= 1 << r } else { d &= !(1 << r) } } }
                        Op::Call(_) => for r in 0..TEMP { if r != m.stack && !m.kept.contains(&r) { d |= 1 << r } if r == m.output { d &= !(1 << r) } },
                        Op::Go(to) if !calls.iter().any(|c| c.0 == at) => { join(&mut data, *to as usize, d); ends = true }
                        Op::Jump(_, to) => join(&mut data, *to as usize, d),
                        Op::Go(_) | Op::Return => ends = true,
                        _ => {}
                    }
                }
                if !ends { join(&mut data, at + self.steps[&at].len, d) }
            }
            if !changed { break }
        }
        // Backward: what matters
        loop {
            let mut changed = false;
            for (&at, l) in list.iter().rev() {
                let next = |a: usize| self.live.get(&a).copied().unwrap_or(0);
                let mut v = if l.iter().any(|o| matches!(o.0, Op::Go(_) | Op::Return)) { 0 } else { next(at + self.steps[&at].len) };
                let each = before.get(&at).cloned().unwrap_or_default();
                for (k, (op, p)) in l.iter().enumerate().rev() {
                    let d = each.get(k).copied().unwrap_or(0);
                    let bit = |r: &Reg| 1u128 << r;
                    match op {
                        Op::Set(r, e, _) | Op::Split(r, e, ..) | Op::Sign(r, e, ..) | Op::Find(r, e, ..) | Op::Top(r, e, _) => if v & bit(r) != 0 { v = v & !bit(r) | regs(e) },
                        Op::Any(r, _) => v &= !bit(r),
                        Op::Bits(r, x, y, ..) | Op::Times(r, x, y, _) => if v & bit(r) != 0 { v = v & !bit(r) | regs(x) | regs(y) },
                        Op::Pick(r, _, x, y, _) => if v & bit(r) != 0 { v = v & !bit(r) | regs(x) | regs(y) | FLAGS },
                        Op::Load(r, a, ..) => { let was = v & bit(r) != 0; v &= !bit(r); match p { Some(p) => if was { v |= p }, None => v |= regs(a) } }
                        Op::Store(a, _, x) => match p { Some(p) => if v & p != 0 { v &= !p; if let Some(x) = x { v |= regs(x) } }, None => v |= regs(a) },
                        Op::Touch { at, .. } => v |= regs(at),
                        Op::Atomic(a, _) => v |= regs(a),
                        // A comparison of nothing but data tells nothing that is needed.
                        Op::Flags(x, y, ..) => { if v & FLAGS != 0 { let r = regs(x) | regs(y); if r & !d != 0 || r & v != 0 { v |= r } } v &= !FLAGS }
                        Op::Also(_, x, y, ..) => if v & FLAGS != 0 { v |= regs(x) | regs(y) },
                        Op::NoFlags => v &= !FLAGS,
                        Op::Go(to) if !calls.iter().any(|c| c.0 == at) => v |= next(*to as usize),
                        Op::Jump(_, to) => v |= next(*to as usize) | FLAGS,
                        Op::Divide(q, r, x, y, _, _) => { if v & (bit(q) | bit(r)) != 0 { v = v & !bit(q) & !bit(r) | regs(x) } v |= regs(y) }
                        Op::Zero(x, _) => v |= regs(x),
                        Op::Span(a, n, ..) => v |= regs(a) | regs(n),
                        Op::Call(_) | Op::Go(_) | Op::Return => { let (r, w) = uses(op, m, &self.all, &calls, at, has_output); v = v & !(w as u128) & !FLAGS | r as u128 }
                        Op::Needs(_) => {}
                    }
                }
                if self.live.get(&at) != Some(&v) { self.live.insert(at, v); changed = true }
            }
            if !changed { break }
        }
        self.places = places;
    }

    /// Follow one way and note where and how it arrives. Gives the landings reached.
    fn walk(&mut self, from: Option<usize>) -> Result<Vec<usize>, Refusal> {
        let finder = std::mem::take(&mut self.finder);
        let all = std::mem::take(&mut self.all);
        let r = self.walk_with(from, &all, finder);
        self.all = all;
        r
    }
    fn walk_with(&mut self, from: Option<usize>, all: &[Function], finder: Finder) -> Result<Vec<usize>, Refusal> {
        let mut c = Checker::new(self.m, all, self.which, finder)?;
        c.h.here = from;
        let body = all[self.which].body.as_ref().unwrap();
        let mut at = 0;
        if let Some(i) = from {
            at = body.landings[i].at;
            c.land(i);
            // Nobody can be here.
            if matches!(least(&c.s.facts, &Sum::number(0)), Least::Never(_)) { self.finder = c.h; return Ok(vec![]) }
        }
        c.at = at;
        let next = body.landings.get(from.map_or(0, |i| i + 1)).map_or(usize::MAX, |l| l.at);
        let find = |to: usize| body.landings.binary_search_by(|l| l.at.cmp(&to)).unwrap();
        let mut reached = vec![];
        'way: loop {
            c.at = at;
            if at == next { let i = find(at); self.note(&mut c, i, (from, at, false)); reached.push(i); break }
            let Step { ops, len } = &self.steps[&at];
            let (ops, len) = (ops.clone(), *len);
            for op in &ops {
                match *op {
                    Op::Go(to) if !body.calls.iter().any(|c| c.0 == at) => { let i = find(to as usize); self.note(&mut c, i, (from, at, true)); reached.push(i); break 'way }
                    Op::Jump(cond, to) => {
                        let _ = c.compare(cond);
                        let known = c.s.facts.len();
                        let f = c.learn(cond).unwrap_or_default();
                        let told = !f.is_empty();
                        for f in f { let _ = c.s.know(f); }
                        let i = find(to as usize);
                        if !(told && c.h.dead(&c.s)) { self.note(&mut c, i, (from, at, true)); reached.push(i) } else { self.arrivals[i].remove(&(from, at, true)); }
                        c.s.facts.truncate(known);
                        let f = c.learn(cond.not()).unwrap_or_default();
                        let told = !f.is_empty();
                        for f in f { let _ = c.s.know(f); }
                        if told && c.h.dead(&c.s) { break 'way }
                    }
                    Op::Return | Op::Go(_) => { self.depth(&c, op, all, body, at); if let Err(e) = c.step(op) { self.trouble.insert(at, e); } else { self.trouble.remove(&at); } break 'way }
                    _ => {
                        if let Op::Split(_, e, w, k, part) = op {
                            if *e == Lin::reg(self.m.stack) && *part == Part::Align && self.round == (0, 0) { if let Some(sp) = c.s.regs[self.m.stack as usize].as_ref().and_then(|v| c.place(v).ok()?) { self.round = (sp as i64, *k) } }
                            self.part(&mut c, e, *w, *k, *part)
                        }
                        match c.step(op) {
                            Ok(_) => { self.trouble.remove(&at); }
                            Err(e) => {
                                self.trouble.insert(at, e);
                                // Go on as if it had been allowed: the facts are not complete yet.
                                let (_, w) = uses(op, self.m, all, &body.calls, at, true);
                                for r in 0..REGS { if w >> r & 1 == 1 { c.s.regs[r] = None } }
                                if matches!(op, Op::Call(_)) { c.s.flags = None; c.s.bit = None; c.s.also = None }
                            }
                        }
                    }
                }
                self.depth(&c, op, all, body, at);
            }
            at += len;
        }
        self.finder = c.h;
        Ok(reached)
    }
    /// A quotient of the inputs alone is the same everywhere and deserves a name of its own.
    fn part(&mut self, c: &mut Checker<Finder>, e: &Lin, w: u32, k: u32, part: Part) {
        let mut v = Some(Sum::number(e.c as i128));
        for (r, n) in e.t { if n != 0 { v = v.and_then(|v| v.plus(c.s.regs[r as usize].as_ref()?, n as i128)) } }
        let Some(mut v) = v else { return };
        if part != Part::Low && !(part == Part::Align && w == 64) { let Some(t) = c.h.wrap(&c.s, &v, w, part == Part::Signed) else { return }; let Some(x) = v.plus(&t, -(1 << w)) else { return }; v = x }
        let z = 1i128 << k;
        let whole = Sum { c: v.c.div_euclid(z), t: v.t.iter().filter(|t| t.1 % z == 0).map(|t| (t.0, t.1 / z)).collect() };
        let Some(v) = v.plus(&whole, -z) else { return };
        // Only numbers: a quotient of a register that belongs to the caller helps nobody.
        if v.is_number() || v.t.iter().any(|t| t.0 >= c.h.shared || !c.h.values.iter().any(|v| v.of(t.0) != 0)) || c.body.parts.iter().chain(&self.parts).any(|p| p.0 == v && p.1 == k) || self.parts.len() > 7 { return }
        self.parts.push((v, k));
    }
    fn depth(&mut self, c: &Checker<Finder>, op: &Op, all: &[Function], body: &Body, at: usize) {
        let own = |s: &Sum| c.place(s).ok().flatten().map(|s| s as i64);
        let Some(sp) = c.s.regs[self.m.stack as usize].as_ref().and_then(own) else { return };
        self.deep = self.deep.max(-sp).max(-body.locals.0);
        if let Op::Call(_) | Op::Go(_) = op {
            let pushed = if let Op::Go(_) = op { 0 } else { self.m.pushed };
            let f = body.calls.iter().find(|c| c.0 == at).map_or(4096, |c| all[c.1].body.as_ref().map_or(4096, |b| b.stack));
            self.deep = self.deep.max(-sp + pushed + f);
        }
        for s in &c.s.slots { self.deep = self.deep.max(-s.at); *self.fixed.entry(s.at).or_insert(false) |= s.value.t.len() == 1 && s.value.c == 0 && (2..2 + self.m.kept.len() as u32).contains(&s.value.t[0].0) }
        // Below the stack pointer, on machines that allow it
        if let Op::Store(..) | Op::Load(..) | Op::Touch { .. } = op { if self.m.red > 0 && sp > -self.m.red { let e = match op { Op::Store(e, ..) | Op::Load(_, e, ..) => *e, Op::Touch { at, .. } => *at, _ => return }; let mut v = Some(Sum::number(e.c as i128)); for (r, k) in e.t { if k != 0 { v = v.and_then(|v| v.plus(c.s.regs[r as usize].as_ref()?, k as i128)) } } if let Some(o) = v.as_ref().and_then(own) { if o < 0 { self.deep = self.deep.max(-o) } } } }
    }
    fn note(&mut self, c: &mut Checker<Finder>, i: usize, key: Key) {
        let at = c.body.landings[i].at;
        let live = if self.everything { !0 } else { self.live.get(&at).copied().unwrap_or(0) | 1 << self.m.stack };
        let mut values = BTreeMap::new();
        for r in 0..TEMP { if live >> r & 1 == 1 { if let Some(v) = &c.s.regs[r as usize] { if c.h.above.is_empty() { values.insert(Place::Reg(r), v.clone()); } else { let (v, a) = c.h.split(v); values.insert(Place::Reg(r), v); values.insert(Place::Above(r), a); } } } }
        let zero = c.h.round.map_or(0, |r| r.1);
        for s in &c.s.slots {
            let bit = self.places.iter().position(|p| *p == if c.h.round.is_some() && s.at < zero { (1, s.at - zero) } else { (0, s.at) });
            if self.everything || bit.is_none_or(|b| b >= 80 || live >> (REGS + 1 + b) & 1 == 1) { values.insert(Place::Slot(s.at, s.size), s.value.clone()); }
        }
        // What the facts say about data that nobody asks for only costs time.
        let own = key.0.map_or(0, |f| c.body.landings[f].facts.len());
        let first = self.starts + own;
        let mut near: BTreeSet<u32> = values.values().flat_map(|v| v.t.iter().map(|t| t.0)).filter(|x| *x >= c.h.shared).collect();
        // What is known about where it came from is needed for the end.
        if let Some(f) = key.0 { near.extend(c.h.shared..c.h.shared + c.body.landings[f].names) }
        loop {
            let n = near.len();
            for f in &c.s.facts[first.min(c.s.facts.len())..] { if f.t.iter().any(|t| near.contains(&t.0)) { near.extend(f.t.iter().map(|t| t.0).filter(|x| *x >= c.h.shared)) } }
            if near.len() == n { break }
        }
        let facts: Vec<Sum> = c.s.facts.iter().enumerate().filter(|(i, f)| *i < first || f.t.iter().any(|t| t.0 < c.h.shared || near.contains(&t.0))).map(|f| f.1.clone()).collect();
        let plain = facts.len();
        let new = Arrival { values, facts, known: HashMap::new(), own, plain, stale: false };
        // Bounds that hold for whole numbers only
        let mut names: Vec<u32> = ((c.h.shared - c.body.parts.len() as u32)..c.h.shared).collect();
        for v in new.values.values() { for t in &v.t { if t.0 >= c.h.shared && !names.contains(&t.0) { names.push(t.0) } } }
        let mut new = new;
        let more = rounded(&new.facts, &names);
        new.facts.extend(more.into_iter().map(|f| f.0));
        let old = self.arrivals[i].get(&key);
        if old.is_some_and(|o| o.values == new.values && o.facts == new.facts) { self.arrivals[i].get_mut(&key).unwrap().stale = false; return }
        // If the way in has changed, what came around the circle is out of date.
        let before = |k: &Key| k.0.is_none_or(|f| self.turn[f] < self.turn[i]);
        if before(&key) {
            // c.h is the finder while a way is walked.
            c.h.shapes[i].facts.clear();
            c.h.shapes[i].dropped.clear();
            for (k, a) in &mut self.arrivals[i] { if !before(k) { a.stale = true } }
        }
        self.arrivals[i].insert(key, new);
    }

    /// What the arrivals at a landing have in common. True if anything is different from before.
    fn settle(&mut self, i: usize) -> bool {
        let shared = self.finder.shared;
        let arrivals: Vec<Key> = self.arrivals[i].keys().cloned().collect();
        let list: Vec<&Arrival> = self.arrivals[i].values().collect();
        let Some(first) = list.first() else { return false };
        // For each place: a common part, and for every arrival what is left.
        let mut places: Vec<(Place, Sum, Vec<Sum>, i128)> = vec![];
        for (p, v) in &first.values {
            let Some(all): Option<Vec<Sum>> = list.iter().map(|a| a.values.get(p).cloned()).collect() else { continue };
            let common = Sum { c: v.c, t: v.t.iter().filter(|t| t.0 < shared).cloned().collect() };
            let mut common = common;
            let mut rest: Vec<Sum> = all.iter().map(|v| v.sub(&common).unwrap_or_default()).collect();
            // Different numbers can be one remainder of the inputs: 0 if n is even, 4 if it is odd.
            if let Some(z) = self.remainder(&rest, &list) {
                if let Some(c) = common.add(&z) {
                    common = c;
                    for (r, a) in rest.iter_mut().zip(&list) { if let Some(d) = r.sub(&z) { *r = if r.is_number() { part_of(&d, 1, &a.facts).filter(|v| v.is_number()).unwrap_or(d) } else { d } } }
                }
            }
            let g = rest.iter().flat_map(|s| s.t.iter().map(|t| t.1).chain([s.c])).fold(0i128, |g, v| gcd(g, v));
            places.push((*p, common, rest, g));
        }
        places.sort_by_key(|p| (p.3, p.0));
        // Which rests are sums of others? Elimination over fractions, whole results only.
        let mut basis: Vec<(BTreeMap<(usize, u32), Frac>, (usize, u32), Vec<Frac>)> = vec![];
        let mut names: Vec<(Place, Sum, i128)> = vec![];
        let mut values = vec![];
        for (p, common, rest, g) in places {
            if g == 0 { values.push((p, common)); continue }
            let mut v: BTreeMap<(usize, u32), Frac> = BTreeMap::new();
            for (j, s) in rest.iter().enumerate() { for t in &s.t { v.insert((j, t.0), Frac(t.1, 1)); } if s.c != 0 { v.insert((j, u32::MAX), Frac(s.c, 1)); } }
            let mut mix = vec![Frac(0, 1); names.len()];
            for (b, key, m) in &basis {
                let Some(k) = v.get(key).cloned() else { continue };
                let k = k.over(b[key]);
                for (x, y) in b { let e = v.entry(*x).or_insert(Frac(0, 1)); *e = e.less(k.by(*y)); if e.0 == 0 { v.remove(x); } }
                for (a, b) in mix.iter_mut().zip(m) { *a = a.less(k.by(*b).neg()) }
            }
            if v.is_empty() && mix.iter().all(|m| m.1 == 1) {
                let t = Sum { c: 0, t: mix.iter().enumerate().filter(|m| m.1.0 != 0).map(|(x, m)| (shared + x as u32, m.0)).collect() };
                if let Some(s) = common.add(&t) { values.push((p, s)); continue }
            }
            // A new name. It grows if it can, so that its lower bound is what is known first.
            let sign = if rest.iter().skip(1).flat_map(|s| s.t.iter().map(|t| t.1).chain([s.c])).find(|v| *v != 0).unwrap_or(1) < 0 { -1 } else { 1 };
            let by = g * sign;
            let x = names.len() as u32;
            names.push((p, common.clone(), by));
            let Some(s) = common.plus(&Sum::name(shared + x), by) else { continue };
            values.push((p, s));
            if !v.is_empty() {
                let key = *v.keys().next().unwrap();
                let mut m: Vec<Frac> = mix.iter().map(|a| a.neg().by(Frac(1, by))).collect();
                m.push(Frac(1, 1));
                for b in &mut basis { b.2.push(Frac(0, 1)) }
                basis.push((v.into_iter().map(|(k, a)| (k, a.by(Frac(1, by)))).collect(), key, m));
            } else { for b in &mut basis { b.2.push(Frac(0, 1)) } }
        }
        values.sort_by_key(|v| v.0);
        let new_shape = !self.finder.shapes[i].seen || self.finder.shapes[i].values != values || self.finder.shapes[i].names != names;
        if new_shape {
            // What came around a circle was seen with the old shape. It has to come again before it counts.
            let turn = &self.turn;
            for (k, a) in &mut self.arrivals[i] { if k.0.is_some_and(|f| turn[f] >= turn[i]) { a.stale = true } }
        }
        let list: Vec<&Arrival> = self.arrivals[i].values().collect();
        if new_shape { self.finder.shapes[i] = Shape { seen: true, values: values.clone(), names: names.clone(), facts: BTreeMap::new(), dropped: BTreeSet::new() } }
        // What each name is on each arrival
        let ways: Vec<Vec<Sum>> = list.iter().map(|a| names.iter().map(|(p, off, by)| part_of(&a.values[p].sub(off).unwrap_or_default(), *by, &a.facts).unwrap_or_default()).collect()).collect();
        let forms = self.forms(i, &values, &ways, &list.iter().map(|a| a.facts.clone()).collect::<Vec<_>>());
        let mut found = BTreeMap::new();
        let mut shape = std::mem::take(&mut self.finder.shapes[i]);
        'form: for f in forms {
            if shape.dropped.contains(&f) { continue }
            let g = Sum { c: 0, t: f.clone() };
            let mut low = i128::MAX;
            for (key, names) in arrivals.iter().zip(&ways) {
                let Some(there) = g.replace(|n| if n < shared { Some(Sum::name(n)) } else { names.get((n - shared) as usize).cloned() }) else { continue 'form };
                let a = self.arrivals[i].get_mut(key).unwrap();
                if a.stale { continue }
                let v = if there.is_number() { Some(there.c) } else { match a.known.get(&there) { Some(v) => *v, None => {
                    let v = match least(&a.facts, &there) { Least::Is(v, _) => Some(v), Least::Never(_) => Some(i128::MAX), Least::Open => None };
                    a.known.insert(there, v);
                    v
                } } };
                // A bound that falls would fall again next time. What the way itself says has no such trouble.
                let v = match (v, shape.facts.get(&f)) {
                    (Some(v), Some(old)) if v < old.0 && a.own > 0 && old.1 > 0 => {
                        let mut path = a.facts[..self.starts].to_vec();
                        path.extend(a.facts[self.starts + a.own..a.plain].iter().cloned());
                        let g = g.replace(|n| if n < shared { Some(Sum::name(n)) } else { names.get((n - shared) as usize).cloned() }).unwrap();
                        match least(&path, &g) { Least::Is(w, _) if w <= v && (v - w < 1 << 40 || old.1 > 1) => Some(w), _ => Some(v) }
                    }
                    (v, _) => v,
                };
                match v { Some(v) => low = low.min(v), None => { shape.dropped.insert(f.clone()); shape.facts.remove(&f); continue 'form } }
            }
            if low == i128::MAX || low.abs() > 1 << 66 { continue }
            let (old, times) = shape.facts.get(&f).cloned().unwrap_or((low, 0));
            // A bound that keeps falling has no bottom.
            let times = if low < old { times + 1 } else { times };
            // Before that, the numbers the register is compared with are tried: 0, 1, then 63, because it says 64.
            if low < old && f.len() == 1 && f[0].1.abs() == 1 {
                if let Some((Place::Reg(r), off, by)) = names.get(f[0].0.wrapping_sub(shared) as usize) {
                    let sign = -f[0].1;
                    let all = self.limits.get(r).into_iter().flatten().filter(|_| off.is_number()).map(|c| sign * (c - off.c).div_euclid(*by)).flat_map(|c| [c - 1, c, c + 1]);
                    if let Some(t) = all.filter(|c| *c >= -low).min() { low = -t }
                }
            }
            if times > 8 || times > 4 && f.len() > 1 { shape.dropped.insert(f.clone()); continue }
            found.insert(f, (low.min(old), times));
        }
        let changed = new_shape || shape.facts.len() != found.len() || shape.facts.iter().any(|(k, v)| found.get(k).map(|f| f.0) != Some(v.0));
        shape.facts = found;
        self.finder.shapes[i] = shape;
        if changed { self.write_landing(i) }
        changed
    }
    fn remainder(&self, rest: &[Sum], list: &[&Arrival]) -> Option<Sum> {
        let numbers: Vec<(i128, &Arrival)> = rest.iter().zip(list).filter(|r| r.0.is_number()).map(|r| (r.0.c, *r.1)).collect();
        let (a, b) = (numbers.first()?, numbers.iter().find(|n| n.0 != numbers[0].0)?);
        let first = self.finder.shared - self.body().parts.len() as u32;
        self.body().parts.iter().enumerate().find_map(|(i, (x, k))| {
            let r = x.plus(&Sum::name(first + i as u32), -(1 << k))?;
            let at = |a: &Arrival| part_of(&r, 1, &a.facts).filter(|v| v.is_number() || r.is_number()).map(|v| v.c);
            let exact = |a: &Arrival| { let (Least::Is(l, _), Least::Is(h, _)) = (least(&a.facts, &r), least(&a.facts, &r.times(-1)?)) else { return None }; if l == -h { Some(l) } else { None } };
            let _ = at;
            let (u, v) = (exact(a.1)?, exact(b.1)?);
            if u == v || (a.0 - b.0) % (u - v) != 0 { return None }
            let m = (a.0 - b.0) / (u - v);
            let d = a.0 - m * u;
            if numbers.iter().all(|n| exact(n.1).is_some_and(|w| m * w + d == n.0)) { r.times(m)?.shift(d) } else { None }
        })
    }
    /// Comparisons that could hold at a landing.
    fn forms(&self, i: usize, values: &[(Place, Sum)], ways: &[Vec<Sum>], facts: &[Vec<Sum>]) -> BTreeSet<Vec<(u32, i128)>> {
        let shared = self.finder.shared;
        let mut out: BTreeSet<Vec<(u32, i128)>> = BTreeSet::new();
        let mut add = |s: Option<Sum>| if let Some(s) = s { let s = Sum { c: 0, ..s }.tight(); if !s.is_number() && s.t.iter().all(|t| t.1.abs() < 1 << 40) { out.insert(s.t); } };
        let bases: Vec<u32> = self.finder.regions.iter().filter_map(|r| r.base.t.first().map(|t| t.0)).collect();
        let mut v: Vec<Sum> = vec![];
        for (p, s) in values {
            if let Place::Above(_) = p { continue }
            let s = Sum { c: 0, t: s.t.iter().filter(|t| !(bases.contains(&t.0) && t.1 == 1)).cloned().collect() };
            // As it is, to compare with numbers, and in its own units, to compare with elements.
            for s in [s.clone().tight(), s] { if s.t.iter().any(|t| t.0 >= shared) && !v.contains(&s) { v.push(s) } }
        }
        for x in 0..self.finder.shapes[i].names.len() as u32 { let s = Sum::name(shared + x); if !v.contains(&s) { v.push(s) } }
        let mut p: Vec<Sum> = self.finder.values.clone();
        let mut factors = BTreeSet::from([1i128]);
        for (_, k) in &self.body().parts { if *k < 7 { factors.insert(1 << k); } }
        for r in &self.finder.regions { if !r.bytes.is_number() { let s = Sum { c: 0, ..r.bytes.clone() }.tight(); for t in &r.bytes.t { factors.insert(t.1); } for t in &s.t { factors.insert(t.1); } if !p.contains(&s) { p.push(s) } } }
        for a in v.iter().chain(&p) { add(Some(a.clone())); add(a.times(-1)) }
        for a in &p { for b in &p { if a != b { add(a.sub(b)) } } }
        for a in &v {
            for (n, b) in v.iter().chain(&p).enumerate() {
                if a == b { continue }
                // Each value is there in its own unit already. More combinations only if these do not do.
                if !self.rich { add(a.sub(b)); add(b.sub(a)); if n >= v.len() { for &k in &factors { if k != 1 && a.t.len() + b.t.len() < 3 { add(a.plus(b, -k)); add(b.times(k).and_then(|b| b.sub(a))) } } } continue }
                for &k in &factors { if k != 1 && a.t.len() + b.t.len() > 2 { continue } add(a.times(k).and_then(|a| a.sub(b))); add(b.plus(a, -k)); if k != 1 { add(a.plus(b, -k)); add(b.times(k).and_then(|b| b.sub(a))) } }
            }
        }
        // One against two others: k = i + j. Many, so only if it does not work without.
        if self.rich {
            for (n, a) in v.iter().enumerate() { for b in &v[n + 1..] { let s = a.add(b); add(s.clone()); add(s.and_then(|s| s.times(-1))) } }
            for a in &v { for (n, b) in v.iter().enumerate() { for c in v[n + 1..].iter().chain(&p) {
                if a == b || a == c || b == c || a.t.len() + b.t.len() + c.t.len() > 4 { continue }
                let d = b.add(c).and_then(|s| s.sub(a));
                add(d.clone());
                add(d.and_then(|d| d.times(-1)));
            } } }
            for a in &v { for b in &p { for c in &p {
                if b == c || a.t.len() + b.t.len() + c.t.len() > 4 { continue }
                add(c.sub(b).and_then(|d| d.sub(a)));
                add(a.add(b).and_then(|d| d.sub(c)));
            } } }
        }
        // Facts of the arrivals, said in the names of the landing where that is possible.
        for (names, facts) in ways.iter().zip(facts) {
            let mut back: BTreeMap<u32, Sum> = BTreeMap::new();
            for _ in 0..2 {
                for (x, s) in names.iter().enumerate() {
                    let open: Vec<_> = s.t.iter().filter(|t| t.0 >= shared && !back.contains_key(&t.0)).collect();
                    if let [&(y, k @ (1 | -1))] = open[..] {
                        // x = k·y + rest
                        let rest = s.sub(&Sum { c: 0, t: vec![(y, k)] }).and_then(|r| r.replace(|n| if n < shared { Some(Sum::name(n)) } else { back.get(&n).cloned() }));
                        if let Some(v) = rest.and_then(|r| Sum::name(shared + x as u32).sub(&r)).and_then(|v| v.times(k)) { back.insert(y, v); }
                    }
                }
            }
            for f in facts.iter().skip(self.start_facts()) { add(f.replace(|n| if n < shared { Some(Sum::name(n)) } else { back.get(&n).cloned() })) }
        }
        // What somebody believes about this place
        let at = self.body().landings[i].at;
        for h in self.hints.iter().filter(|h| h.at == at) {
            let mut s = Some(Sum::number(h.c));
            for (r, k) in &h.regs { s = s.and_then(|s| s.plus(&values.iter().find(|v| v.0 == Place::Reg(*r))?.1, *k)) }
            for (n, k) in &h.names { s = s.and_then(|s| s.plus(self.finder.values.get(*n as usize)?, *k)) }
            add(s);
        }
        out
    }
    fn start_facts(&self) -> usize { self.starts }
    fn write_landing(&mut self, i: usize) {
        let s = self.finder.shapes[i].clone();
        let l = &mut self.body_mut().landings[i];
        l.names = s.names.len() as u32;
        l.regs = s.values.iter().filter_map(|(p, v)| if let Place::Reg(r) = p { Some((*r, s.values.iter().find(|a| a.0 == Place::Above(*r)).and_then(|a| v.add(&a.1)).unwrap_or(v.clone()))) } else { None }).collect();
        l.slots = s.values.iter().filter_map(|(p, v)| if let Place::Slot(at, size) = p { Some(Slot { at: *at, size: *size, value: v.clone() }) } else { None }).collect();
        let all: Vec<Sum> = s.facts.iter().map(|(t, (low, _))| Sum { c: -low, t: t.clone() }).collect();
        let kept = prune(&self.start, all);
        self.body_mut().landings[i].facts = kept;
    }

    pub fn run(&mut self) -> Result<Found, Refusal> {
        self.read()?;
        self.finder.contracts = self.all.iter().map(|f| f.contract.clone()).collect();
        WORK.set(0);
        let mut r = self.explore();
        if self.round != (0, 0) { self.body_mut().round = self.round; r = self.again(false, false) }
        // Some things will not get better by thinking longer.
        if let Err(e) = &r { if matches!(e.why, Why::Stack | Why::Kept | Why::Permission) && self.finder.lent.is_empty() { return r.map(|_| unreachable!()) } }
        if r.is_err() { r = self.again(true, false) }
        if r.is_err() && !self.finder.lent.is_empty() {
            // A part of the stack is used as memory. Where it starts and ends has to be guessed.
            let round = |x: i64| (x + self.m.entry).div_euclid(16) * 16 - self.m.entry;
            let (low, high) = (*self.finder.lent.first().unwrap(), *self.finder.lent.last().unwrap());
            let above = |any: bool| self.fixed.iter().find(|f| *f.0 > high && (any || *f.1)).map_or(0, |f| *f.0);
            let (kept, next, bottom) = (above(false), above(true), round(-self.deep));
            let mut tries = vec![(round(low), kept), (round(low), next), (bottom, kept), (bottom, next)];
            if let (at, k @ 1..) = self.round { let zero = at - (1 << k) + 16 - ((at + self.m.entry) & 15); for t in &mut tries { t.1 = t.1.min(zero) } }
            tries.retain(|t| t.0 < t.1);
            tries.dedup();
            if notes() { eprintln!("stack: from {:?}, fixed {:?}, tries {tries:?}", self.finder.lent, self.fixed) }
            for t in tries {
                self.body_mut().locals = t;
                r = self.again(false, false);
                if r.is_err() { r = self.again(true, false) }
                if r.is_ok() { break }
            }
        }
        if r.is_err() { r = self.again(true, true) }
        r?;
        let first = self.finish()?;
        if first.body.ends || self.everything { return Ok(first) }
        // The end can depend on what was left out.
        self.all[self.which].body = Some(Body { landings: self.lands.iter().map(|&at| Landing { at, ..Default::default() }).collect(), ends: false, stack: 1 << 20, ..first.body.clone() });
        self.arrivals = vec![BTreeMap::new(); self.lands.len()];
        self.finder.shapes = vec![Shape::default(); self.lands.len()];
        if self.again(false, true).is_ok() { if let Ok(f) = self.finish() { if f.body.ends { return Ok(f) } } }
        Ok(first)
    }
    fn again(&mut self, rich: bool, everything: bool) -> Result<(), Refusal> {
        (self.rich, self.everything) = (rich, everything);
        self.spent += WORK.replace(0);
        self.body_mut().parts.clear();
        self.reset();
        self.explore()
    }
    fn calls(&self, at: usize) -> bool { self.body().calls.iter().any(|c| c.0 == at) }
    /// What the processor needs for the function that is called there
    fn called(&self, at: usize) -> u32 { self.body().calls.iter().find(|c| c.0 == at).and_then(|c| self.all.get(c.1)?.body.as_ref()).map_or(0, |b| b.features) }
    fn explore(&mut self) -> Result<(), Refusal> {
        loop {
            let r = self.search();
            let new = std::mem::take(&mut self.parts);
            if notes() { eprintln!("{} new parts {:?}, work {}", r.as_ref().map_or_else(|e| format!("{:?} at {:#x} {}", e.why, e.at, e.goal.as_ref().map_or(String::new(), short)), |_| "yes".into()), new.iter().map(|p| format!("({}) >> {}", short(&p.0), p.1)).collect::<Vec<_>>(), WORK.get()) }
            if new.is_empty() || self.body().parts.len() > 12 { return r }
            self.body_mut().parts.extend(new);
            self.reset();
        }
    }
    fn reset(&mut self) {
        for a in &mut self.arrivals { a.clear() }
        for s in &mut self.finder.shapes { *s = Shape::default() }
        for l in &mut self.body_mut().landings { *l = Landing { at: l.at, ..Default::default() } }
        self.trouble.clear();
        self.deep = 0;
    }
    fn turns(&self) -> Vec<usize> {
        let l = &self.body().landings;
        let find = |to: usize| l.binary_search_by(|l| l.at.cmp(&to)).ok();
        // Where each way can lead
        let next = |mut at: usize| {
            let mut out = vec![];
            let mut first = true;
            while let Some(s) = self.steps.get(&at) {
                if !first { if let Some(i) = find(at) { out.push(i); break } }
                first = false;
                for o in &s.ops { if let Op::Go(to) | Op::Jump(_, to) = o { if self.calls(at) { continue } out.extend(find(*to as usize)) } }
                if s.ops.iter().any(|o| matches!(o, Op::Go(_) | Op::Return)) { break }
                at += s.len;
            }
            out
        };
        let mut done = vec![];
        let mut seen = vec![false; l.len()];
        // Depth first; the place where a circle is entered comes before what is in it.
        let start = if let Some(0) = l.first().map(|l| l.at) { vec![0] } else { next(0) };
        let mut open: Vec<(usize, Vec<usize>)> = vec![(usize::MAX, start)];
        while let Some((x, list)) = open.last_mut() {
            match list.pop() {
                Some(y) => if !seen[y] { seen[y] = true; let n = next(l[y].at); open.push((y, n)) },
                None => { if *x != usize::MAX { done.push(*x) } open.pop(); }
            }
        }
        let mut turn = vec![usize::MAX; l.len()];
        for (k, x) in done.iter().rev().enumerate() { turn[*x] = k + 1 }
        turn
    }
    fn search(&mut self) -> Result<(), Refusal> {
        let f = frame(self.m, &self.all[self.which].contract, self.body()).ok_or(Self::no(0, Why::Contract))?;
        self.starts = f.start.facts.len();
        self.start = f.start.facts.clone();
        self.finder.regions = f.regions;
        self.finder.shared = f.start.names;
        self.finder.round = f.round;
        let c = &self.all[self.which].contract;
        let parts = self.body().parts.clone();
        let first = f.start.names - parts.len() as u32;
        self.finder.values = f.names.iter().enumerate().filter(|(i, _)| c.inputs.get(*i).is_none_or(|k| matches!(k, Kind::Number(..)))).map(|n| n.1.clone()).collect();
        for (i, (x, k)) in parts.iter().enumerate() {
            // The quotient and what is left
            let q = Sum::name(first + i as u32);
            if let Some(low) = x.plus(&q, -(1 << k)) { self.finder.values.push(Sum { c: 0, ..low }.tight()) }
            self.finder.values.push(q);
        }
        self.turn = self.turns();
        self.finder.above.clear();
        for (k, n) in c.inputs.iter().zip(&f.names) { if let Kind::Number(8..=32, _) = k { self.finder.above.push(n.t[0].0 + 1) } }
        let mut queue: BTreeSet<(usize, Option<usize>)> = BTreeSet::from([(0, None)]);
        let most = 40 * (self.body().landings.len() + 2);
        for turn in 0.. {
            let Some((_, from)) = queue.pop_first() else {
                // Nobody may be left out because nothing seemed to change.
                let left: BTreeSet<usize> = self.arrivals.iter().flat_map(|a| a.iter().filter(|a| a.1.stale).filter_map(|a| a.0.0)).collect();
                for f in left { queue.insert((self.turn[f], Some(f))); }
                if queue.is_empty() { break }
                continue
            };
            if turn > most || WORK.get() > self.limit { return Err(self.trouble.values().next().cloned().unwrap_or(Self::no(0, Why::Arrival))) }
            let mut reached = self.walk(from)?;
            reached.sort();
            reached.dedup();
            for i in reached {
                if self.settle(i) {
                    queue.insert((self.turn[i], Some(i)));
                    if notes() { eprintln!("from {from:?} landing {i} at {:#x}: {:?}\n   facts {:?}\n   of {:?}", self.body().landings[i].at, self.finder.shapes[i].values.iter().filter(|v| v.0 != Place::Reg(self.m.stack)).map(|v| format!("{:?}={}", v.0, short(&v.1))).collect::<Vec<_>>(), self.body().landings[i].facts.iter().map(short).collect::<Vec<_>>(), self.arrivals[i].iter().map(|a| (a.0.clone(), a.1.facts[self.starts..].iter().map(short).collect::<Vec<_>>())).collect::<Vec<_>>()) }
                }
            }
        }
        if let Some(e) = self.trouble.values().next() { return Err(e.clone()) }
        Ok(())
    }
    fn finish(&mut self) -> Result<Found, Refusal> {
        // Landings nobody reaches go, and so does the code behind them.
        let gone: Vec<usize> = (0..self.finder.shapes.len()).filter(|&i| !self.finder.shapes[i].seen).collect();
        for i in gone.into_iter().rev() { self.finder.shapes.remove(i); self.arrivals.remove(i); self.body_mut().landings.remove(i); for a in &mut self.arrivals { *a = std::mem::take(a).into_iter().filter(|(k, _)| k.0 != Some(i)).map(|((f, at, t), v)| ((f.map(|f| if f > i { f - 1 } else { f }), at, t), v)).collect() } }
        self.bury();
        let deep = self.deep;
        self.body_mut().stack = deep;
        let r = self.ranks();
        if notes() { eprintln!("ends: {} budget left {}", r.is_some(), self.budget) }
        if let Some(r) = r {
            let mut ends = true;
            for (at, _) in self.body().calls.clone() { let f = self.body().calls.iter().find(|c| c.0 == at).unwrap().1; ends &= self.all[f].body.as_ref().is_some_and(|b| b.ends) }
            if ends { for (l, r) in self.body_mut().landings.iter_mut().zip(r) { l.rank = r } self.body_mut().ends = true }
        }
        // Say it all once, keep only what is needed, and say it again.
        let (proof, uses) = self.record()?;
        let whole = Found { body: self.body().clone(), proof };
        self.sweep(&uses);
        Ok(match self.record() { Ok((proof, _)) => Found { body: self.body().clone(), proof }, Err(_) => whole })
    }
    /// Code that cannot run becomes a trap.
    fn bury(&mut self) {
        let b = self.body().clone();
        let mut alive = vec![false; b.code.len()];
        let mut open: Vec<usize> = vec![0];
        open.extend(b.landings.iter().map(|l| l.at));
        while let Some(mut at) = open.pop() {
            while let Some(s) = self.steps.get(&at) {
                if alive[at] { break }
                alive[at..at + s.len].fill(true);
                if s.ops.iter().any(|o| matches!(o, Op::Go(_) | Op::Return)) { break }
                at += s.len;
            }
        }
        let fill = self.m.fill;
        let b = self.body_mut();
        for (c, a) in b.code.iter_mut().zip(&alive) { if !a { *c = fill } }
    }
    fn record(&mut self) -> Result<(Vec<u8>, Vec<(Option<(usize, usize)>, Option<usize>, Vec<u32>)>), Refusal> {
        let mut finder = std::mem::take(&mut self.finder);
        finder.lands = self.body().landings.iter().map(|l| l.at).collect();
        finder.facts_of = self.body().landings.iter().map(|l| l.facts.clone()).collect();
        finder.uses.clear();
        finder.waiting.clear();
        let all = self.all.clone();
        let mut c = Checker::new(self.m, &all, self.which, Recorded(finder, Writer::default()))?;
        let r = c.run();
        let Recorded(mut finder, w) = c.h;
        let uses = std::mem::take(&mut finder.uses);
        finder.facts_of.clear();
        self.finder = finder;
        r.map(|_| (w.b, uses))
    }
    /// Facts at landings that nothing needs, not even another needed fact, are taken out.
    fn sweep(&mut self, uses: &[(Option<(usize, usize)>, Option<usize>, Vec<u32>)]) {
        let mut need: BTreeSet<(usize, usize)> = BTreeSet::new();
        loop {
            let before = need.len();
            for (what, way, facts) in uses {
                if what.is_some_and(|w| !need.contains(&w)) { continue }
                let Some(w) = way else { continue };
                for f in facts { let k = (*f as usize).wrapping_sub(self.starts); if k < self.body().landings[*w].facts.len() { need.insert((*w, k)); } }
            }
            if need.len() == before { break }
        }
        for (i, l) in self.body_mut().landings.iter_mut().enumerate() { let mut k = 0; l.facts.retain(|_| { k += 1; need.contains(&(i, k - 1)) }) }
    }

    /// Numbers that fall on every way from landing to landing, if they can be found.
    /// How often a number went around is mostly known at the end of a way, though not where it was counted down. Then the facts
    /// are said without it.
    fn still(&self, mut names: Vec<Sum>, facts: &[Sum]) -> (Vec<Sum>, Vec<Sum>) {
        let mut facts = facts.to_vec();
        let mut turns: Vec<u32> = vec![];
        for f in &facts { for t in &f.t { if t.1.abs() >= 1 << 32 && t.0 >= self.finder.shared && !turns.contains(&t.0) && turns.len() < 6 { turns.push(t.0) } } }
        for q in turns {
            let (Least::Is(low, _), Least::Is(high, _)) = (least(&facts, &Sum::name(q)), least(&facts, &Sum { c: 0, t: vec![(q, -1)] })) else { continue };
            if low != -high { continue }
            let known = |x: &Sum| x.replace(|n| Some(if n == q { Sum::number(low) } else { Sum::name(n) })).unwrap_or_else(|| x.clone());
            for x in facts.iter_mut().chain(&mut names) { *x = known(x); }
        }
        (names, facts)
    }
    fn ranks(&mut self) -> Option<Vec<Vec<Sum>>> {
        let n = self.body().landings.len();
        let mut edges = vec![];
        for v in 0..n { for (k, a) in &self.arrivals[v] { if let Some(u) = k.0 { let names = self.finder.sigma(v, &a.facts, |p| a.values.get(p).cloned())?; let (names, facts) = self.still(names, &a.facts); edges.push(Edge { u, v, names, plain: a.plain.min(facts.len()), facts }) } } }
        self.budget = 60000;
        let all: Vec<usize> = (0..edges.len()).collect();
        let mut out = vec![vec![]; n];
        self.order(&(0..n).collect::<Vec<_>>(), &all, &edges, &mut out)?;
        Some(out)
    }
    fn order(&mut self, nodes: &[usize], alive: &[usize], edges: &[Edge], out: &mut Vec<Vec<Sum>>) -> Option<()> {
        let parts = circles(nodes, &alive.iter().map(|e| (edges[*e].u, edges[*e].v)).collect::<Vec<_>>());
        let count = parts.len();
        for (k, part) in parts.into_iter().enumerate() {
            for &x in &part { out[x].push(Sum::number((count - 1 - k) as i128)) }
            let inside: Vec<usize> = alive.iter().cloned().filter(|e| part.contains(&edges[*e].u) && part.contains(&edges[*e].v)).collect();
            if inside.is_empty() { continue }
            // A counter, or the distance between two: the same register or place in the stack at every landing
            if let Some((f, rest)) = self.counter(&part, &inside, edges) {
                let saved = out.clone();
                for (&x, f) in part.iter().zip(&f) { out[x].push(f.clone()) }
                if self.order(&part, &rest, edges, out).is_some() { continue }
                *out = saved;
            }
            // One number for each landing, none of which rises, and which fall on as many ways as possible
            if let Some(f) = [(true, 10), (false, 10), (true, 17), (true, 34), (false, 34)].iter().find_map(|(plain, k)| self.falling(&part, &inside, edges, *plain, 1 << k)) {
                if notes() { eprintln!("{:?}", f.iter().map(short).collect::<Vec<_>>()) }
                let of = |x: usize| part.iter().position(|p| *p == x).unwrap();
                if inside.iter().all(|&e| self.falls(&edges[e], &f[of(edges[e].u)], &f[of(edges[e].v)], 0)) {
                    let rest: Vec<usize> = inside.iter().cloned().filter(|&e| !self.falls(&edges[e], &f[of(edges[e].u)], &f[of(edges[e].v)], 1)).collect();
                    if rest.len() < inside.len() {
                        let saved = out.clone();
                        for (&x, f) in part.iter().zip(&f) { out[x].push(f.clone()) }
                        if self.order(&part, &rest, edges, out).is_some() { continue }
                        *out = saved;
                    }
                }
            }
            let mut pools: Vec<Vec<Sum>> = part.iter().map(|&x| {
                let mut p: Vec<Sum> = self.finder.shapes[x].facts.iter().map(|(t, (low, _))| Sum { c: -low, t: t.clone() }).filter(|s| s.t.iter().all(|t| t.1.abs() < 1 << 20) && s.c.abs() < 1 << 66).collect();
                p.sort_by_key(|s| (s.t.len(), s.t.iter().map(|t| t.1.abs()).sum::<i128>()));
                p.truncate(80);
                p
            }).collect();
            // One landing after another gets a number that does not rise on any way seen so far.
            let mut chosen: Vec<usize> = vec![0; part.len()];
            let mut k = 0;
            let mut fine = false;
            let saved = out.clone();
            loop {
                if self.budget == 0 { return None }
                if chosen[k] >= pools[k].len() { chosen[k] = 0; if k == 0 { break } k -= 1; chosen[k] += 1; continue }
                let of = |x: usize| part.iter().position(|p| *p == x).unwrap();
                let mut good = true;
                for &e in &inside {
                    let (a, b) = (of(edges[e].u), of(edges[e].v));
                    if a.max(b) != k { continue }
                    if !self.falls(&edges[e], &pools[a][chosen[a]], &pools[b][chosen[b]], 0) { good = false; break }
                }
                if !good { chosen[k] += 1; continue }
                if k + 1 < part.len() { k += 1; chosen[k] = 0; continue }
                let rest: Vec<usize> = inside.iter().cloned().filter(|&e| !self.falls(&edges[e], &pools[of(edges[e].u)][chosen[of(edges[e].u)]], &pools[of(edges[e].v)][chosen[of(edges[e].v)]], 1)).collect();
                if rest.len() < inside.len() {
                    for (j, &x) in part.iter().enumerate() { out[x].push(pools[j][chosen[j]].clone()) }
                    if self.order(&part, &rest, edges, out).is_some() { fine = true; break }
                    *out = saved.clone();
                }
                chosen[k] += 1;
            }
            pools.clear();
            if !fine { return None }
        }
        Some(())
    }
    fn counter(&mut self, part: &[usize], inside: &[usize], edges: &[Edge]) -> Option<(Vec<Sum>, Vec<usize>)> {
        let shape = |me: &Self, x: usize| -> BTreeMap<Place, Sum> { me.finder.shapes[x].values.iter().filter(|v| !matches!(v.0, Place::Above(_))).cloned().collect() };
        let all: Vec<BTreeMap<Place, Sum>> = part.iter().map(|&x| shape(self, x)).collect();
        let places: Vec<Place> = all[0].keys().filter(|p| all.iter().all(|a| a.contains_key(p)) && all.iter().any(|a| a[p].t.iter().any(|t| t.0 >= self.finder.shared))).cloned().collect();
        let fixed: Vec<Sum> = std::iter::once(Sum::default()).chain(self.finder.values.iter().cloned()).collect();
        let mut tries: Vec<Vec<Sum>> = vec![];
        for p in &places {
            for f in &fixed { for k in [-1, 1] { if k == 1 && !f.is_number() { continue } tries.extend(all.iter().map(|a| f.plus(&a[p], k)).collect::<Option<Vec<Sum>>>()) } }
            for q in &places { if p != q { tries.extend(all.iter().map(|a| a[q].sub(&a[p])).collect::<Option<Vec<Sum>>>()) } }
        }
        let of = |x: usize| part.iter().position(|p| *p == x).unwrap();
        for mut f in tries {
            if self.budget < 1000 { return None }
            if !inside.iter().all(|&e| self.falls(&edges[e], &f[of(edges[e].u)], &f[of(edges[e].v)], 0)) { continue }
            let rest: Vec<usize> = inside.iter().cloned().filter(|&e| !self.falls(&edges[e], &f[of(edges[e].u)], &f[of(edges[e].v)], 1)).collect();
            if rest.len() == inside.len() { continue }
            // It needs a bottom.
            let low = part.iter().zip(&f).map(|(&x, f)| {
                let facts: Vec<Sum> = self.start.iter().cloned().chain(self.finder.shapes[x].facts.iter().map(|(t, (low, _))| Sum { c: -low, t: t.clone() })).collect();
                match least(&facts, f) { Least::Is(v, _) if v.abs() < 1 << 66 => Some(v), _ => None }
            }).collect::<Option<Vec<i128>>>();
            let Some(low) = low.and_then(|l| l.into_iter().min()) else { continue };
            for f in &mut f { if let Some(s) = f.shift((-low).max(0)) { *f = s } }
            return Some((f, rest));
        }
        None
    }
    /// Numbers are sums with unknown coefficients. That they fall is itself a sum of facts, so all unknowns together are one
    /// linear problem. It is solved with fractions, rounded to whole numbers and checked afterwards.
    fn falling(&self, part: &[usize], inside: &[usize], edges: &[Edge], plain: bool, small: i128) -> Option<Vec<Sum>> {
        let shared = self.finder.shared;
        let fine = |f: &&Sum| f.c.abs() < small && f.t.iter().all(|t| t.1.abs() < 1 << 20);
        let facts: Vec<Vec<Sum>> = part.iter().map(|&x| self.finder.shapes[x].facts.iter().map(|(t, (low, _))| Sum { c: -low, t: t.clone() }).filter(|f| fine(&f)).collect()).collect();
        // Columns: for each landing its coefficients and a constant, each as two numbers that are not negative; then the factors
        let names: Vec<Vec<u32>> = facts.iter().map(|f| { let mut n: Vec<u32> = f.iter().flat_map(|f| f.t.iter().map(|t| t.0)).collect(); n.sort(); n.dedup(); n }).collect();
        let mut first = vec![];
        let mut n = 0;
        for l in &names { first.push(n); n += 2 * (l.len() + 1) }
        let mut rows: Vec<BTreeMap<usize, i128>> = vec![];
        let own = |k: usize, x: Option<u32>| first[k] + 2 * x.map_or(names[k].len(), |x| names[k].iter().position(|y| *y == x).unwrap());
        for (k, l) in facts.iter().enumerate() {
            // It is never negative.
            for x in names[k].iter().map(|x| Some(*x)).chain([None]) {
                let mut r = BTreeMap::from([(own(k, x), 1), (own(k, x) + 1, -1)]);
                for (i, f) in l.iter().enumerate() { let v = x.map_or(f.c, |x| f.of(x)); if v != 0 { r.insert(n + i, -v as i128); } }
                if x.is_none() { r.insert(n + l.len(), -1); }
                rows.push(r);
            }
            n += l.len() + 1;
        }
        let mut falls = vec![];
        for &e in inside {
            let e = &edges[e];
            let (a, b) = (part.iter().position(|p| *p == e.u)?, part.iter().position(|p| *p == e.v)?);
            let l = thin(&[], e.facts[..if plain { e.plain } else { e.facts.len() }].iter().filter(fine).cloned().collect());
            let mut all: BTreeMap<Option<u32>, BTreeMap<usize, i128>> = BTreeMap::new();
            all.entry(None).or_default();
            for x in names[a].iter().map(|x| Some(*x)).chain([None]) { let r = all.entry(x).or_default(); *r.entry(own(a, x)).or_default() += 1; *r.entry(own(a, x) + 1).or_default() -= 1; }
            for x in names[b].iter().map(|x| Some(*x)).chain([None]) {
                let v = match x { None => Sum::number(1), Some(x) if x < shared => Sum::name(x), Some(x) => e.names.get((x - shared) as usize)?.clone() };
                for (y, k) in v.t.iter().map(|t| (Some(t.0), t.1)).chain([(None, v.c)]) { if k != 0 { let r = all.entry(y).or_default(); *r.entry(own(b, x)).or_default() -= k as i128; *r.entry(own(b, x) + 1).or_default() += k as i128; } }
            }
            for (i, f) in l.iter().enumerate() { for (y, k) in f.t.iter().map(|t| (Some(t.0), t.1)).chain([(None, f.c)]) { if k != 0 { *all.entry(y).or_default().entry(n + i).or_default() -= k as i128 } } }
            let r = all.get_mut(&None)?;
            r.insert(n + l.len(), -1);
            r.insert(n + l.len() + 1, -1);
            falls.push(n + l.len() + 1);
            n += l.len() + 2;
            rows.extend(all.into_values());
        }
        if rows.len() > 400 || n > 1500 { return None }
        // As a question for the search for reasons: the columns are its facts, the rows its names. Falling more is a better bound.
        let mut columns = vec![Sum::default(); n];
        for (i, r) in rows.iter().enumerate() { for (j, v) in r { if *v != 0 { columns[*j].t.push((i as u32, *v)) } } }
        let mut goal = Sum::default();
        for f in &falls { let i = (rows.len() + goal.t.len()) as u32; columns[*f].c = -1; columns[*f].t.push((i, 1)); columns.push(Sum { c: 0, t: vec![(i, 1)] }); goal.t.push((i, 1)) }
        let r = crate::lp::exactly(&columns, &goal);
        if notes() { eprintln!("part {part:?} small {small}: {} rows, {n} columns, {}", rows.len(), r.is_some()) }
        let r = r?;
        let mut x = vec![0i128; columns.len()];
        for (i, v) in r.facts { x[i as usize] = v }
        if falls.iter().all(|f| x[*f] == 0) { return None }
        Some(part.iter().enumerate().map(|(k, _)| {
            let at = |i: usize| x[i] - x[i + 1];
            let mut s = Sum::number(at(own(k, None)));
            for y in &names[k] { if let Some(v) = s.plus(&Sum::name(*y), at(own(k, Some(*y)))) { s = v } }
            s
        }).collect())
    }
    fn falls(&mut self, e: &Edge, a: &Sum, b: &Sum, by: i128) -> bool {
        self.budget = self.budget.saturating_sub(1);
        let shared = self.finder.shared;
        let there = b.replace(|n| if n < shared { Some(Sum::name(n)) } else { e.names.get((n - shared) as usize).cloned() });
        let Some(g) = there.and_then(|b| a.sub(&b)).and_then(|d| d.shift(-by)) else { return false };
        if g.is_number() { g.c >= 0 } else { reason(&e.facts, &g).is_some() }
    }
}
fn short(s: &Sum) -> String { s.t.iter().map(|t| format!("{:+}x{}", t.1, t.0)).collect::<String>() + &format!("{:+}", s.c) }
/// v divided by k. If it is not written as a multiple but the facts leave only one number, that number.
fn part_of(v: &Sum, k: i128, facts: &[Sum]) -> Option<Sum> {
    if v.c % k == 0 && v.t.iter().all(|t| t.1 % k == 0) && (k != 1 || v.is_number()) { return Some(Sum { c: v.c / k, t: v.t.iter().map(|t| (t.0, t.1 / k)).collect() }) }
    if let (Least::Is(l, _), Some(n)) = (least(facts, v), v.times(-1)) { if let Least::Is(h, _) = least(facts, &n) { if l == -h && l % k == 0 { return Some(Sum::number(l / k)) } } }
    if k.abs() == 1 { return v.times(k) }
    None
}
struct Edge { u: usize, v: usize, names: Vec<Sum>, facts: Vec<Sum>, /** How many of them are there without rounding */ plain: usize }
/// Parts of a graph in which every place can reach every other, in an order in which edges between parts lead forward.
fn circles(nodes: &[usize], edges: &[(usize, usize)]) -> Vec<Vec<usize>> {
    let reach = |from: usize| { let mut seen = BTreeSet::from([from]); let mut open = vec![from]; while let Some(x) = open.pop() { for e in edges { if e.0 == x && seen.insert(e.1) { open.push(e.1) } } } seen };
    let all: BTreeMap<usize, BTreeSet<usize>> = nodes.iter().map(|&x| (x, reach(x))).collect();
    let mut left: Vec<usize> = nodes.to_vec();
    let mut out = vec![];
    while !left.is_empty() {
        // One that nobody else outside its own circle leads to
        let x = *left.iter().find(|&&x| left.iter().all(|y| !all[y].contains(&x) || all[&x].contains(y))).unwrap();
        let part: Vec<usize> = left.iter().cloned().filter(|y| all[&x].contains(y) && all[y].contains(&x)).collect();
        left.retain(|y| !part.contains(y));
        out.push(part);
    }
    out
}
/// Facts that follow from others are dropped, the long ones first.
fn prune(start: &[Sum], all: Vec<Sum>) -> Vec<Sum> {
    let mut all = thin(start, all);
    let mut i = all.len();
    while i > 0 {
        i -= 1;
        let f = all.remove(i);
        let mut facts = start.to_vec();
        facts.extend(all.iter().cloned());
        if !plainly(&facts, &f) { all.insert(i, f) }
    }
    all
}
fn thin(start: &[Sum], mut all: Vec<Sum>) -> Vec<Sum> {
    all.sort_by_key(|f| (f.t.len(), f.t.iter().map(|t| t.1.abs()).sum::<i128>(), f.t.clone()));
    // Most are the sum of two others, and that is quickly seen.
    let mut known: HashMap<Vec<(u32, i128)>, i128> = HashMap::new();
    for f in start.iter().chain(&all) { let c = known.entry(f.t.clone()).or_insert(f.c); *c = (*c).min(f.c) }
    let mut i = all.len();
    while i > 0 {
        i -= 1;
        let f = all[i].clone();
        if f.t.len() < 2 { continue }
        let two = (0..all.len()).filter(|j| *j != i).map(|j| &all[j]).chain(start).any(|a| a.t.len() <= f.t.len() && a.t.iter().any(|t| f.t.contains(t)) && f.sub(a).is_some_and(|b| b.t != f.t && known.get(&b.t).is_some_and(|c| *c <= b.c)));
        if two { all.remove(i); known.remove(&f.t); if let Some(s) = start.iter().find(|s| s.t == f.t) { known.insert(f.t, s.c); } }
    }
    all
}
#[derive(Clone, Copy, PartialEq, Debug)]
struct Frac(i128, i128);
impl Frac {
    fn make(a: i128, b: i128) -> Frac { let g = gcd(a, b).max(1) * b.signum(); Frac(a / g, b / g) }
    fn by(self, o: Frac) -> Frac { Frac::make(self.0 * o.0, self.1 * o.1) }
    fn over(self, o: Frac) -> Frac { Frac::make(self.0 * o.1, self.1 * o.0) }
    fn less(self, o: Frac) -> Frac { Frac::make(self.0 * o.1 - o.0 * self.1, self.1 * o.1) }
    fn neg(self) -> Frac { Frac(-self.0, self.1) }
}
fn gcd(a: i128, b: i128) -> i128 { let (mut a, mut b) = (a.abs(), b.abs()); while b != 0 { (a, b) = (b, a % b) } a }
