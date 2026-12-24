//! Listens to the checker while it goes through modules, and writes down every reason it is given: one line of JSON each, with the
//! facts used and how often, the goal and how often. For a second opinion, see splendida.py. usage: reasons MODULE...
use canary::{check::*, module::*, sum::Sum};
use std::io::Write;

struct Listen<'a> { stored: Stored<'a>, name: &'a str, out: &'a mut dyn Write }
fn sum(s: &Sum) -> String { format!("[{}{}]", s.c, s.t.iter().map(|t| format!(",[{},{}]", t.0, t.1)).collect::<String>()) }
impl Listen<'_> {
    fn write(&mut self, facts: &[Sum], goal: &Sum, r: &Reason) {
        let f: Vec<String> = r.facts.iter().map(|(i, k)| format!("[{k},{}]", facts.get(*i as usize).map_or("null".into(), sum))).collect();
        writeln!(self.out, "{{\"function\":\"{}\",\"goal\":{},\"times\":{},\"facts\":[{}]}}", self.name, sum(goal), r.times, f.join(",")).unwrap();
    }
    fn proof(&mut self, s: &State, goal: &Sum, p: &Proof) {
        let mut s = s.clone();
        for (fact, r) in &p.first { self.write(&s.facts, fact, r); s.know(fact.clone()); }
        self.write(&s.facts, goal, &p.last);
    }
}
impl Helper for Listen<'_> {
    fn reason(&mut self, s: &State, g: &Sum) -> Option<Proof> { let p = self.stored.reason(s, g)?; self.proof(s, g, &p); Some(p) }
    fn arrive(&mut self, s: &State, l: Option<usize>) -> Option<Way> { let w = self.stored.arrive(s, l)?; if let Way::Never(p) = &w { self.proof(s, &Sum::number(-1), p) } Some(w) }
    fn wrap(&mut self, s: &State, x: &Sum, w: u32, signed: bool) -> Option<Sum> { self.stored.wrap(s, x, w, signed) }
    fn differ(&mut self, s: &State, d: &Sum, w: u32, e: bool) -> Option<(Sum, bool)> { self.stored.differ(s, d, w, e) }
    fn memory(&mut self, s: &State, a: &Sum, n: u32, w: bool) -> Option<(usize, Sum)> { self.stored.memory(s, a, n, w) }
    fn bits(&mut self, s: &State, x: &Sum) -> Option<u32> { self.stored.bits(s, x) }
    fn table(&mut self, s: &State, o: &Sum, n: u32) -> Option<(usize, usize)> { self.stored.table(s, o, n) }
    fn choice(&mut self, s: &State, c: Cond, x: &Sum, y: &Sum) -> Option<Vec<Sum>> { self.stored.choice(s, c, x, y) }
    fn call(&mut self, s: &State, f: usize, i: &[Sum]) -> Option<Vec<Sum>> { self.stored.call(s, f, i) }
}
fn main() {
    let mut out = std::io::BufWriter::new(std::io::stdout());
    for p in std::env::args().skip(1) {
        let m = Module::read(&std::fs::read(&p).unwrap()).expect("not a module");
        for i in 0..m.functions.len() {
            if m.functions[i].body.is_none() { continue }
            let h = Listen { stored: Stored(Reader { b: &m.proofs[i], at: 0 }), name: &m.names[i], out: &mut out };
            Checker::new(machine(m.machine).unwrap(), &m.functions, i, h).unwrap().run().expect("the function does not hold");
        }
    }
}
