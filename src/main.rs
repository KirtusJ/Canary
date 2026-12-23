mod adopt;
mod contract;
mod elf;
mod json;
mod lp;
mod scout;
use adopt::*;
use canary::module::*;

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let a: Vec<&str> = a.iter().map(|s| s.as_str()).collect();
    match a[..] {
        ["try", object, contracts, ref with @ ..] => {
            let with: Vec<Module> = with.iter().map(|f| Module::read(&std::fs::read(f).unwrap()).unwrap()).collect();
            let object = std::fs::read(object).unwrap();
            let c = Contracts::read(&std::fs::read_to_string(contracts).unwrap()).unwrap();
            let t = elf::take(&object, &c.list[0].name).map_or(1, |t| t.machine);
            let r = adopt(&object, &c, t, &with, 3_000_000).unwrap();
            for x in &r.reports {
                let i = r.module.names.iter().position(|n| *n == x.name);
                match (&x.refusal, i) { (Some(e), _) => println!("{:20} no at {:#x}: {e} ({:?}, {})", x.name, x.at, x.time, x.work), (None, i) => { let b = r.module.functions[i.unwrap()].body.as_ref().unwrap(); println!("{:20} yes {:5} code, found {:?}, {} work, ends {} stack {} locals {:?}", x.name, b.code.len(), x.time, x.work, b.ends, b.stack, b.locals) } }
            }
            println!("{} of {}", r.reports.iter().filter(|r| r.refusal.is_none()).count(), c.list.len());
            let t = std::time::Instant::now();
            let w = r.module.write();
            println!("{} bytes, {:?} {:?}", w.len(), Module::read(&w).unwrap().check(), t.elapsed());
            std::fs::write("/tmp/out.canary", w).unwrap();
        }
        _ => eprintln!("canary try OBJECT CONTRACTS"),
    }
}
