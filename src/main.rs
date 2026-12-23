mod contract;
mod elf;
mod json;
mod lp;
mod scout;
use canary::{check::*, module::*, sum::Sum};
use json::Json;

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let a: Vec<&str> = a.iter().map(|s| s.as_str()).collect();
    match a[..] {
        ["try", object, contracts] => {
            let file = std::fs::read(object).unwrap();
            let j = Json::read(&std::fs::read_to_string(contracts).unwrap()).unwrap();
            let (mut ok, mut all) = (0, 0);
            for f in j.get("functions").unwrap().list().unwrap() {
                all += 1;
                let c = match contract::read(f) { Ok(c) => c, Err(e) => { println!("{e}"); continue } };
                let t = std::time::Instant::now();
                match elf::take(&file, &c.name) {
                    Err(e) => println!("{:20} no: {e}", c.name),
                    Ok(t_) => {
                        if !t_.calls.is_empty() { println!("{:20} no: calls {:?}", c.name, t_.calls); continue }
                        let body = Body { code: t_.code, data: t_.data, ..Default::default() };
                        let f = [Function { contract: c.contract.clone(), body: Some(body) }];
                        let m = machine(1).unwrap();
                        match scout::Scout::new(m, &f, 0, vec![]).run() {
                            Ok(r) => {
                                ok += 1;
                                let m = Module { machine: 1, names: vec![c.name.clone()], functions: vec![Function { contract: c.contract.clone(), body: Some(r.body) }], proofs: vec![r.proof] };
                                let w = m.write();
                                let took = t.elapsed();
                                let back = Module::read(&w).unwrap();
                                assert_eq!(back, m);
                                let t = std::time::Instant::now();
                                let r = back.check();
                                let b = back.functions[0].body.as_ref().unwrap();
                                println!("{:20} yes {:5} code {:5} all, found {took:?}, checked {:?} ends {} stack {} {r:?}", c.name, b.code.len(), w.len(), t.elapsed(), b.ends, b.stack);
                            }
                            Err(e) => {
                                let mut n = vec!["sp".to_string(), "data".into()];
                                n.extend(m.kept.iter().map(|r| format!("kept{r}")));
                                for (k, x) in c.contract.inputs.iter().zip(&c.names) { match k { Kind::Fraction(_) => {} Kind::Number(w, _) if *w < 64 => { n.push(x.clone()); n.push(format!("{x}'")) } _ => n.push(x.clone()) } }
                                let g = e.goal.as_ref().map(|g: &Sum| contract::show(g, &|x| n.get(x as usize).cloned().unwrap_or(format!("x{x}")))).unwrap_or_default();
                                println!("{:20} no at {:#x}: {:?} {g} ({:?})", c.name, e.at, e.why, t.elapsed());
                            }
                        }
                    }
                }
            }
            println!("{ok} of {all}");
        }
        _ => eprintln!("canary try OBJECT CONTRACTS"),
    }
}
