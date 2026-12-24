use canary::{check::*, module::*};
fn main() { for p in ["std/x86-64.canary", "std/x86-64-v3.canary", "std/arm64.canary"] {
    let Some(m) = Module::read(&std::fs::read(p).unwrap()) else { println!("{p}: cannot read"); continue }; let mc = machine(m.machine).unwrap();
    let (mut round, mut parts, mut locals, mut n) = (vec![], vec![], vec![], 0);
    let mut ops = std::collections::BTreeMap::<String, (usize, std::collections::BTreeSet<usize>)>::new();
    for (i, f) in m.functions.iter().enumerate() { let Some(b) = &f.body else { continue }; n += 1; let nm = m.names[i].trim_start_matches("canary_").to_string();
        if b.round != (0, 0) { round.push(nm.clone()) } if !b.parts.is_empty() { parts.push(format!("{nm}:{}", b.parts.len())) } if b.locals != (0, 0) { locals.push(nm.clone()) }
        let mut at = 0; while at < b.code.len() { let mut v = vec![]; match (mc.decode)(&b.code, at, &mut v) { Some(k) if k > 0 => { for o in &v { let s = format!("{o:?}"); let e = ops.entry(s.split(['(', ' ', '{']).next().unwrap().to_string()).or_default(); e.0 += 1; e.1.insert(i); } at += k } _ => at += if m.machine == 2 { 4 } else { 1 } } } }
    println!("{p}: {n} functions\n round {round:?}\n parts {parts:?}\n locals {locals:?}"); for (k, (c, f)) in ops { print!(" {k}:{c}/{}", f.len()) } println!();
} }
