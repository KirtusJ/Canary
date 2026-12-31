use canary::{check::*, module::*, sum::Sum};
use std::collections::BTreeMap;
type M = BTreeMap<String, BTreeMap<u64, u64>>;
struct H<'a>(Stored<'a>, M);
fn add(m: &mut M, k: &str, v: u64) { *m.entry(k.into()).or_default().entry(v).or_default() += 1 }
fn bits(v: i128) -> u64 { 128 - v.unsigned_abs().leading_zeros() as u64 }
impl H<'_> {
    fn sum(&mut self, k: &str, s: &Sum) { add(&mut self.1, &format!("{k} terms"), s.t.len() as u64); let b = bits(s.c).max(s.t.iter().map(|t| bits(t.1)).max().unwrap_or(0)); add(&mut self.1, &format!("{k} bits"), b); }
    fn state(&mut self, s: &State) {
        add(&mut self.1, "state facts", s.facts.len() as u64); add(&mut self.1, "state names", s.names as u64); add(&mut self.1, "state slots", s.slots.len() as u64);
    }
    fn proof(&mut self, s: &State, p: &Proof) {
        let vi = |mut v: i128| { let mut n = 1; while v > 127 { v >>= 7; n += 1 } n };
        let old = 1 + 1 + vi(p.last.times) + 1 + p.last.facts.iter().map(|f| vi(f.0 as i128) + vi(f.1)).sum::<u64>();
        let ones = p.last.times == 1 && p.last.facts.iter().all(|f| f.1 == 1);
        let n = s.facts.len() as i128;
        let new = if ones && p.last.facts.len() == 1 && p.first.is_empty() && n - p.last.facts[0].0 as i128 <= 192 { 1 } else { 1 + p.last.facts.len() as u64 + if ones { 0 } else { vi(p.last.times) + p.last.facts.iter().map(|f| vi(f.1)).sum::<u64>() } };
        *self.1.entry("SIZE old".into()).or_default().entry(0).or_default() += old; *self.1.entry("SIZE new".into()).or_default().entry(0).or_default() += new;
        add(&mut self.1, "first", p.first.len() as u64);
        for (f, r) in &p.first { self.sum("conclusion", f); self.reason1("first", r, s) }
        self.reason1("last", &p.last, s);
        let n = s.facts.len();
        for (i, _) in &p.last.facts { add(&mut self.1, "age of fact used", (n + p.first.len()).saturating_sub(*i as usize) as u64); }
    }
    fn reason1(&mut self, k: &str, r: &Reason, s: &State) {
        add(&mut self.1, &format!("{k} facts used"), r.facts.len() as u64);
        add(&mut self.1, &format!("{k} mu bits"), bits(r.times));
        for f in &r.facts { add(&mut self.1, &format!("{k} lambda bits"), bits(f.1)); if let Some(x) = s.facts.get(f.0 as usize).cloned() { self.sum("fact used", &x) } }
        // is it: goal = sum of facts + nonneg constant, all lambda 1
        add(&mut self.1, &format!("{k} all lambda 1 and mu 1"), (r.times == 1 && r.facts.iter().all(|f| f.1 == 1)) as u64);
    }
}
impl Helper for H<'_> {
    fn reason(&mut self, s: &State, g: &Sum) -> Option<Proof> { self.state(s); let v = self.0.reason(s, g); add(&mut self.1, "asked reason", v.is_some() as u64); self.sum("goal", g); if let Some(p) = &v { self.proof(s, p) } v }
    fn wrap(&mut self, s: &State, x: &Sum, n: u32, signed: bool) -> Option<Sum> { let v = self.0.wrap(s, x, n, signed); add(&mut self.1, "asked wrap", v.as_ref().map_or(0, |v| if v.is_number() { 1 } else { 2 })); v }
    fn differ(&mut self, s: &State, d: &Sum, n: u32, e: bool) -> Option<(Sum, bool)> { let v = self.0.differ(s, d, n, e); add(&mut self.1, "asked differ", v.is_some() as u64); v }
    fn memory(&mut self, s: &State, a: &Sum, n: u32, x: bool) -> Option<(usize, Sum)> { let v = self.0.memory(s, a, n, x); add(&mut self.1, "asked memory", v.as_ref().map_or(0, |v| if v.1.is_number() { 1 } else { 2 })); v }
    fn bits(&mut self, s: &State, x: &Sum) -> Option<u32> { let v = self.0.bits(s, x); add(&mut self.1, "asked bits", v.is_some() as u64); v }
    fn table(&mut self, s: &State, o: &Sum, n: u32) -> Option<(usize, usize)> { let v = self.0.table(s, o, n); add(&mut self.1, "asked table", v.is_some() as u64); v }
    fn arrive(&mut self, s: &State, l: Option<usize>) -> Option<Way> { let v = self.0.arrive(s, l); match &v { Some(Way::Names(n)) => { add(&mut self.1, "asked arrive", 1); add(&mut self.1, "arrive names", n.len() as u64); for x in n { self.sum("arrive", x) } } Some(Way::Never(p)) => { add(&mut self.1, "asked arrive", 2); self.proof(s, p) } None => add(&mut self.1, "asked arrive", 0) } v }
    fn choice(&mut self, s: &State, c: Cond, x: &Sum, y: &Sum) -> Option<Vec<Sum>> { let v = self.0.choice(s, c, x, y); add(&mut self.1, "asked choice", v.as_ref().map_or(0, |v| 1 + v.len() as u64)); v }
    fn call(&mut self, s: &State, f: usize, i: &[Sum]) -> Option<Vec<Sum>> { let v = self.0.call(s, f, i); add(&mut self.1, "asked call", v.is_some() as u64); v }
}
fn main() {
    let f = std::fs::read(std::env::args().nth(1).unwrap()).unwrap();
    let m = Module::read(&f).unwrap();
    let mc = machine(m.machine).unwrap();
    let mut all = M::new();
    let (mut code, mut data, mut proof, mut lands) = (0, 0, 0, 0);
    for i in 0..m.functions.len() {
        let Some(b) = &m.functions[i].body else { continue };
        code += b.code.len(); data += b.data.len(); proof += m.proofs[i].len(); lands += b.landings.len();
        let h = H(Stored(Reader { b: &m.proofs[i], at: 0 }), std::mem::take(&mut all));
        let mut c = Checker::new(mc, &m.functions, i, h).unwrap();
        for l in &b.landings { add(&mut c.h.1, "landing names", l.names as u64); add(&mut c.h.1, "landing regs", l.regs.len() as u64); add(&mut c.h.1, "landing facts", l.facts.len() as u64); add(&mut c.h.1, "landing slots", l.slots.len() as u64); add(&mut c.h.1, "landing rank", l.rank.len() as u64); }
        c.run().unwrap();
        all = std::mem::take(&mut c.h.1);
    }
    println!("code {code} data {data} proofs {proof} landings {lands} file {}", f.len());
    for (k, h) in &all {
        let n: u64 = h.values().sum(); let mut acc = 0; let mut q = vec![];
        for (v, c) in h { let before = acc; acc += c; for p in [50, 90, 99, 100] { if before * 100 < n * p && acc * 100 >= n * p { q.push(format!("p{p}={v}")) } } }
        let few: Vec<_> = if h.len() <= 8 { h.iter().map(|(v, c)| format!("{v}:{c}")).collect() } else { vec![] };
        println!("{k:28} n={n:6} {} {}", q.join(" "), few.join(" "));
    }
}
