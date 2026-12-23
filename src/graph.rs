//! What calls what, as things that have a place, a size and a time. Layers, places and who is there when are worked out by the
//! standard library itself, as checked machine code. The graph is made from modules and never changes them: what a node
//! has here (width, height, depth, a place, a life) is not seen by the function it stands for, and the other way round.
use crate::{json::quote, native::{self, Loaded, Value}};
use canary::{check::Kind, module::Module};

#[derive(Default)]
pub struct Graph { pub names: Vec<String>, /** Bytes of code, bytes of stack, facts that are known at landings */ pub size: Vec<[f32; 3]>, /** From, and up to but not including */ pub life: Vec<[i64; 2]>, pub group: Vec<u32>, /** Who is called, by whom */ pub links: Vec<(u32, u32)> }
pub const OPEN: i64 = i64::MAX;

fn bytes<T, const N: usize>(l: &[T], f: impl Fn(&T) -> [u8; N]) -> Value { Value::Memory(l.iter().flat_map(f).collect()) }
fn words(b: &[u8]) -> Vec<u32> { b.chunks_exact(4).map(|b| u32::from_le_bytes([b[0], b[1], b[2], b[3]])).collect() }
struct Std { m: Module, l: Loaded }
impl Std {
    fn new(names: &[&str]) -> Result<Std, String> { let m = crate::pick(&crate::open("std")?, names)?; let l = Loaded::new(&m, &|_| None)?; Ok(Std { m, l }) }
    fn call(&self, name: &str, v: &[Value]) -> Result<native::Ran, String> { let i = self.m.names.iter().position(|n| n == name).unwrap(); native::call(&self.l, &self.m, i, v, &[], true).map_err(|e| format!("{name}: {e:?}")) }
}
impl Graph {
    pub fn add(&mut self, m: &Module, i: usize, born: i64, group: u32, find: impl Fn(&str) -> Option<u32>) {
        let b = m.functions[i].body.as_ref();
        let me = self.names.len() as u32;
        self.names.push(m.names[i].clone());
        self.size.push(b.map_or([0.0; 3], |b| [(b.code.len() + b.data.len()) as f32, b.stack as f32, b.landings.iter().map(|l| l.facts.len()).sum::<usize>() as f32]));
        self.life.push([born, OPEN]);
        self.group.push(group);
        for c in b.map_or(&[][..], |b| &b.calls) { if let Some(k) = find(&m.names[c.1]) { if !self.links.contains(&(k, me)) { self.links.push((k, me)) } } }
    }
    /// `at`: only what is there at that time.
    pub fn show(&self, at: Option<i64>) -> Result<String, String> {
        let (n, m) = (self.names.len(), self.links.len());
        let s = Std::new(&["canary_links", "canary_layers", "canary_place", "canary_alive"])?;
        let size = |v: usize| Value::Number(v as u64);
        let (from, to) = (bytes(&self.links, |l| l.0.to_le_bytes()), bytes(&self.links, |l| l.1.to_le_bytes()));
        let r = s.call("canary_links", &[from, to, size(m), Value::Memory(vec![0; 4 * n + 4]), size(n), Value::Memory(vec![0; 4 * m])])?;
        if r.number != 1 { return Err("a link leads to nothing".into()) }
        let (first, to) = (r.memory[2].clone(), r.memory[3].clone());
        let r = s.call("canary_layers", &[Value::Memory(first), size(n), Value::Memory(to), size(m), Value::Memory(vec![0; 4 * n]), Value::Memory(vec![0; 4 * n])])?;
        if r.number != n as u64 { return Err("something calls itself".into()) }
        let layers = r.memory[2].clone();
        let layer = words(&layers);
        let r = s.call("canary_place", &[Value::Memory(layers), bytes(&self.group, |g| g.to_le_bytes()), size(n), Value::Memory(vec![0; 4 * n]), Value::Memory(vec![0; 24 * n])])?;
        let place: Vec<f32> = words(&r.memory[3]).into_iter().map(f32::from_bits).collect();
        let there: Vec<u32> = match at { None => (0..n as u32).collect(), Some(t) => {
            let life = Value::Memory(self.life.iter().flatten().flat_map(|v| v.to_le_bytes()).collect());
            let r = s.call("canary_alive", &[life, size(n), Value::Number(t as u64), Value::Memory(vec![0; 4 * n])])?;
            words(&r.memory[1][..4 * r.number as usize])
        } };
        // Rows far enough apart for the largest
        let wide = |k: usize| self.size.iter().map(|s| s[k]).fold(1.0f32, f32::max);
        let step = [wide(0), wide(1), wide(2)];
        let nodes: Vec<String> = there.iter().map(|&i| { let i = i as usize; let p = &place[6 * i..6 * i + 3]; let z = self.size[i]; let l = self.life[i];
            format!("{{\"name\":{},\"place\":[{},{},{}],\"size\":[{},{},{}],\"life\":[{},{}],\"layer\":{}}}", quote(&self.names[i]), p[0] * step[0], p[1] * step[1], p[2] * step[2], z[0], z[1], z[2], l[0], if l[1] == OPEN { "null".into() } else { l[1].to_string() }, layer[i]) }).collect();
        let links: Vec<String> = self.links.iter().filter(|l| there.contains(&l.0) && there.contains(&l.1)).map(|l| format!("[{},{}]", quote(&self.names[l.1 as usize]), quote(&self.names[l.0 as usize]))).collect();
        Ok(format!("{{\"about\":\"size: bytes of code and data, bytes of stack, facts known at landings. life: from, and up to but not including; null: still there. links: who calls whom.\",\n\"nodes\":[\n{}\n],\n\"links\":[{}]}}", nodes.join(",\n"), links.join(",")))
    }
}
/// The time is the order in which a program loads what it needs: one step for each function, and nothing before what it calls.
pub fn of_module(m: &Module) -> Result<Graph, String> {
    let mut g = Graph::default();
    for i in 0..m.functions.len() {
        let names = g.names.clone();
        let shared = m.functions[i].contract.inputs.iter().any(|k| matches!(k, Kind::Memory { mode: canary::check::Mode::Shared, .. }));
        g.add(m, i, i as i64, shared as u32, |n| names.iter().position(|x| x == n).map(|k| k as u32));
    }
    Ok(g)
}
