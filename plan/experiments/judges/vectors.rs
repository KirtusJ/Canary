use canary::{check::*, module::*, sum::Sum};
use std::io::Write;
struct H<'a>(Stored<'a>, &'a mut Vec<u64>, &'a mut u64, &'a mut (u64, u64, u64));
fn sum(out: &mut Vec<u64>, s: &Sum) -> bool {
    let at = out.len();
    let mut t: Vec<(u64, i128)> = s.t.iter().map(|t| (t.0 as u64, t.1)).collect(); t.push((256, s.c));
    if t.len() > 7 || t.iter().any(|t| t.0 > 256) { return false }
    out.push(t.len() as u64); for (n, k) in t { out.push(n); out.push(k as u64); out.push((k >> 64) as u64) }
    out.resize(at + 24, 0); true
}
impl H<'_> {
    fn one(&mut self, facts: &[Sum], goal: &Sum, r: &Reason) {
        let at = self.1.len();
        // record: expected, 9 sums, reason of 18
        self.1.push(holds(facts, goal, r) as u64);
        let mut ok = sum(self.1, goal) && r.facts.len() <= 8 && r.times < 1 << 30 && r.facts.iter().all(|f| f.1 < 1 << 30);
        for i in 0..8 { match r.facts.get(i).and_then(|f| facts.get(f.0 as usize)) { Some(f) => ok &= sum(self.1, f), None => { let n = self.1.len(); self.1.resize(n + 24, 0) } } }
        if !ok { self.1.truncate(at); self.3.2 += 1; return }
        self.1.push(0); self.1.push(r.times as u64);
        for i in 0..8 { match r.facts.get(i) { Some(f) => { self.1.push(1 + i as u64); self.1.push(f.1 as u64) } None => { self.1.push(0); self.1.push(0) } } }
        if self.1[at] == 1 { self.3.0 += 1 } else { self.3.1 += 1 }
    }
    fn all(&mut self, facts: &[Sum], goal: &Sum, r: &Reason) {
        self.one(facts, goal, r);
        for _ in 0..6 {
            *self.2 ^= *self.2 << 13; *self.2 ^= *self.2 >> 7; *self.2 ^= *self.2 << 17; let x = *self.2;
            let (mut g, mut q) = (goal.clone(), r.clone());
            match x % 6 {
                0 => g.c -= 1 + (x >> 8) as i128 % 3,
                1 => if let Some(t) = g.t.first_mut() { t.1 += 1 } else { g.c = -g.c },
                2 => q.times += 1,
                3 => if let Some(f) = q.facts.first_mut() { f.1 += 1 },
                4 => if !facts.is_empty() { if let Some(f) = q.facts.last_mut() { f.0 = (x >> 8) as u32 % facts.len() as u32 } },
                _ => { q.facts.pop(); }
            }
            self.one(facts, &g, &q);
        }
    }
}
impl Helper for H<'_> {
    fn reason(&mut self, s: &State, g: &Sum) -> Option<Proof> { let v = self.0.reason(s, g); if let Some(p) = &v { let mut f = s.facts.clone(); for (x, r) in &p.first { self.all(&f, x, r); f.push(x.clone().tight()) } self.all(&f, g, &p.last) } v }
    fn wrap(&mut self, s: &State, x: &Sum, n: u32, signed: bool) -> Option<Sum> { self.0.wrap(s, x, n, signed) }
    fn differ(&mut self, s: &State, d: &Sum, n: u32, e: bool) -> Option<(Sum, bool)> { self.0.differ(s, d, n, e) }
    fn memory(&mut self, s: &State, a: &Sum, n: u32, x: bool) -> Option<(usize, Sum)> { self.0.memory(s, a, n, x) }
    fn bits(&mut self, s: &State, x: &Sum) -> Option<u32> { self.0.bits(s, x) }
    fn table(&mut self, s: &State, o: &Sum, n: u32) -> Option<(usize, usize)> { self.0.table(s, o, n) }
    fn arrive(&mut self, s: &State, l: Option<usize>) -> Option<Way> { let v = self.0.arrive(s, l); if let Some(Way::Never(p)) = &v { self.all(&s.facts, &Sum::number(-1), &p.last) } v }
    fn choice(&mut self, s: &State, c: Cond, x: &Sum, y: &Sum) -> Option<Vec<Sum>> { self.0.choice(s, c, x, y) }
    fn call(&mut self, s: &State, f: usize, i: &[Sum]) -> Option<Vec<Sum>> { self.0.call(s, f, i) }
}
fn main() {
    let (mut out, mut seed, mut n) = (vec![], 88172645463325252u64, (0, 0, 0));
    for p in ["std/x86-64.canary", "std/x86-64-v3.canary", "std/arm64.canary"] {
        let m = Module::read(&std::fs::read(p).unwrap()).unwrap(); let mc = machine(m.machine).unwrap();
        for i in 0..m.functions.len() { if m.functions[i].body.is_none() { continue }
            Checker::new(mc, &m.functions, i, H(Stored(Reader { b: &m.proofs[i], at: 0 }), &mut out, &mut seed, &mut n)).map_err(|_| ()).unwrap().run().unwrap(); }
    }
    std::fs::File::create(std::env::args().nth(1).unwrap()).unwrap().write_all(&out.iter().flat_map(|v| v.to_le_bytes()).collect::<Vec<_>>()).unwrap();
    println!("holding {} not holding {} left out {}", n.0, n.1, n.2);
}
