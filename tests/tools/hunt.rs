//! Hunts for lies of the checker. Takes accepted machine code, changes it, lets the scout try to explain the result, and runs
//! whatever is accepted with fenced memory. Every fault is a mistake in Canary.
//! usage: hunt OBJECT CONTRACTS CHANGES [SEED]
#![allow(dead_code)]
#[path = "../../src/contract.rs"] mod contract;
#[path = "../../src/elf.rs"] mod elf;
#[path = "../../src/json.rs"] mod json;
#[path = "../../src/lp.rs"] mod lp;
#[path = "../../src/native.rs"] mod native;
#[path = "../../src/scout.rs"] mod scout;
use canary::{check::*, module::*, sum::Sum};
use native::{Fault, Value};
struct Rng(u64);
impl Rng { fn below(&mut self, n: u64) -> u64 { self.0 ^= self.0 << 13; self.0 ^= self.0 >> 7; self.0 ^= self.0 << 17; (self.0.wrapping_mul(0x2545F4914F6CDD1D) >> 11) % n } }
/// Arguments that keep the contract. Small lengths are the interesting ones.
fn inputs(c: &Contract, r: &mut Rng) -> Option<(Vec<Value>, Vec<u64>)> {
    for _ in 0..200 {
        let count = c.inputs.len();
        let sizes: Vec<bool> = (0..count + c.free as usize).map(|i| c.inputs.iter().any(|k| matches!(k, Kind::Memory { bytes, .. } if bytes.of(i as u32) != 0)) || i >= count).collect();
        let n: Vec<i128> = (0..count + c.free as usize).map(|i| {
            let v = if sizes[i] { match r.below(4) { 0 => r.below(4), 1 => r.below(20), 2 => r.below(80), _ => r.below(600) } } else { match r.below(6) { 0 => r.below(8), 1 => r.below(300), 2 => u64::MAX - r.below(5), 3 => 1 << r.below(64), 4 => r.below(1 << 32), _ => r.below(u64::MAX) } };
            match c.inputs.get(i) { Some(Kind::Number(w, true)) => ((v << (64 - w)) as i64 >> (64 - w)) as i128, Some(Kind::Number(w, false)) => (v << (64 - w) >> (64 - w)) as i128, Some(_) => 0, None => v as i128 }
        }).collect();
        let at = |s: &Sum| s.c + s.t.iter().map(|t| t.1 * n[t.0 as usize]).sum::<i128>();
        if c.needs.iter().any(|x| at(x) < 0) { continue }
        let mut args = vec![];
        for (i, k) in c.inputs.iter().enumerate() {
            args.push(match k {
                Kind::Number(w, _) => Value::Number(if *w < 64 { n[i] as u64 & ((1 << w) - 1) | r.below(1 << 40) << w } else { n[i] as u64 }),
                Kind::Fraction(4) => Value::F32(r.below(1000) as f32 / 7.0), Kind::Fraction(_) | Kind::Same(_) => Value::F64(r.below(1000) as f64 / 7.0),
                Kind::Memory { bytes, .. } => { let b = at(bytes); if !(0..1 << 20).contains(&b) { return None } let kind = r.below(4); Value::Memory((0..b).map(|_| match kind { 0 => 0, 1 => r.below(3) as u8, 2 => b" \n,aZ09"[r.below(7) as usize], _ => r.below(256) as u8 }).collect()) }
            })
        }
        return Some((args, n[count..].iter().map(|v| *v as u64).collect()));
    }
    None
}
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (object, changes) = (std::fs::read(&a[1]).unwrap(), a[3].parse::<usize>().unwrap());
    let mut r = Rng(a.get(4).map_or(1, |s| s.parse().unwrap()) * 0x9E3779B97F4A7C15 | 1);
    let j = json::Json::read(&std::fs::read_to_string(&a[2]).unwrap()).unwrap();
    let m = machine(native::HERE).unwrap();
    let mut good = vec![];
    let explain = |c: &contract::Named, code: Vec<u8>, data: Vec<u8>| {
        let f = [Function { contract: c.contract.clone(), body: Some(Body { code, data, ..Default::default() }) }];
        let mut s = scout::Scout::new(m, &f, 0, vec![]);
        s.limit = 20000;
        let r = s.run().ok()?;
        Some(Module { machine: native::HERE, names: vec![c.name.clone()], functions: vec![Function { contract: c.contract.clone(), body: Some(r.body) }], proofs: vec![r.proof] })
    };
    let (mut runs, mut accepted, mut tried, mut alarms, mut endless) = (0u64, 0, 0, 0, 0);
    let mut slow = 0;
    // A clock that rings while the function is entered or left: ret, 30000 times with 1 to 6 microseconds.
    let c = Contract { inputs: vec![], free: 0, output: None, needs: vec![], gives: vec![] };
    let code = if native::HERE == 1 { vec![0xc3] } else { vec![0xc0, 0x03, 0x5f, 0xd6] };
    let x = Module { machine: native::HERE, names: vec!["f".into()], functions: vec![Function { contract: c, body: Some(Body { code, ..Default::default() }) }], proofs: vec![vec![]] };
    let l = native::Loaded::new(&x, &|_| None).unwrap();
    let mut rang = 0;
    for i in 0..30_000 { native::LIMIT.set(1 + i % 6); match native::call(&l, &x, 0, &[], &[], true) { Ok(_) => {} Err(Fault::Time) => rang += 1, Err(e) => { println!("ALARM {e:?}"); std::process::exit(1) } } }
    println!("a function that only returns, stopped by the clock {rang} times of 30000");
    native::LIMIT.set(20_000);
    let mut run = |c: &contract::Named, x: &Module, r: &mut Rng, times: usize, what: &str| {
        let ends = x.functions[0].body.as_ref().unwrap().ends;
        if !ends { return (0, 0) }
        let l = match native::Loaded::new(x, &|_| None) { Ok(l) => l, Err(e) => { println!("{} {what}: {e}", c.name); return (0, 1) } };
        let mut n = 0;
        for i in 0..times {
            let Some((v, free)) = inputs(&c.contract, r) else { continue };
            n += 1;
            match native::call(&l, x, 0, &v, &free, i % 2 == 0) { Ok(_) => {} Err(Fault::Time) => { slow += 1; break } Err(e) => {
                println!("ALARM {} {what}: {e:?}\n  code {}\n  arguments {:?} {free:?}", c.name, x.functions[0].body.as_ref().unwrap().code.iter().map(|b| format!("{b:02x}")).collect::<String>(), v.iter().map(|v| match v { Value::Memory(b) => format!("[{} bytes]", b.len()), v => format!("{v:?}") }).collect::<Vec<_>>());
                if matches!(e, Fault::Alarm(_)) { return (n, 1) }
            } }
        }
        (n, 0)
    };
    for f in j.get("functions").unwrap().list().unwrap() {
        let Ok(c) = contract::read(f) else { continue };
        let Ok(t) = elf::take(&object, &c.name) else { continue };
        if !t.calls.is_empty() { continue }
        let Some(x) = explain(&c, t.code, t.data) else { continue };
        let (n, bad) = run(&c, &x, &mut r, 2000, "as compiled");
        runs += n; alarms += bad;
        good.push((c, x));
    }
    println!("{} functions as compiled: {runs} runs, {alarms} alarms", good.len());
    // Changed code: flipped bits, other bytes, other small numbers, instructions left out
    let start = std::time::Instant::now();
    for k in 0..changes {
        let (c, x) = &good[k % good.len()];
        let b = x.functions[0].body.as_ref().unwrap();
        let mut code = b.code.clone();
        for _ in 0..1 + r.below(2) {
            let i = r.below(code.len() as u64) as usize;
            match r.below(6) {
                0 | 1 => code[i] ^= 1 << r.below(8),
                2 => code[i] = r.below(256) as u8,
                3 => code[i] = code[i].wrapping_add([1, 255, 4, 252, 8, 248][r.below(6) as usize]),
                4 => { let n = r.below(5) as usize + 1; for x in code.iter_mut().skip(i).take(n) { *x = 0x90 } }
                _ => { let j = r.below(code.len() as u64) as usize; code[i] = code[j] }
            }
        }
        if code == b.code { continue }
        tried += 1;
        let Some(y) = explain(c, code, b.data.clone()) else { continue };
        accepted += 1;
        endless += !y.functions[0].body.as_ref().unwrap().ends as usize;
        let (n, bad) = run(c, &y, &mut r, 60, "changed");
        runs += n; alarms += bad;
    }
    println!("{tried} changed, {accepted} accepted again ({endless} without a promise to end, not run), {runs} runs in all, {alarms} alarms, {slow} stopped after 20 ms, {:?}", start.elapsed());
    if alarms > 0 { std::process::exit(1) }
}
