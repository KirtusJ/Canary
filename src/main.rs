//! The command: takes machine code in, checks it, runs it, hands it to linkers and to language models.
mod adopt;
mod contract;
mod elf;
mod graph;
mod json;
mod lp;
mod mcp;
mod native;
mod object;
mod scout;
use adopt::Contracts;
use canary::{check::*, module::*};
use json::{quote, Json};
use native::{Fault, Value};

const HELP: &str = "canary: machine code with a contract, checked before it runs

  canary adopt OBJECT... CONTRACTS.json [-o OUT.canary] [--with MODULE]... [--limit N] [--json]
        takes functions out of object files, looks for the reasons, and writes a checked module.
        Of several object files the first that is accepted counts, for each function.
        NAME.bin: only the machine code of one function (--machine x86-64 or arm64)
  canary check MODULE... [--bare]               checks modules and prints their fingerprints. --bare: also that nothing
                                                below the stack pointer is used, for kernels and interrupts
  canary show MODULE [NAME]                     what is in it, as JSON
  canary call MODULE NAME [ARGUMENTS]           runs a function; arguments are a JSON list
  canary filter MODULE NAME < IN > OUT          runs a function with (in: read u8[n], n, out: write u8[m], m) -> size
  canary pick MODULE NAME... -o OUT.canary      a smaller module: these functions and what they call
  canary object MODULE [NAME]... -o OUT.o       for a linker. OUT.obj: for Windows. OUT.s: for an assembler
  canary header CONTRACTS.json                  the C header
  canary graph MODULE [--at T]                  what calls what, in space and time, as JSON
  canary mcp [MODULE]...                        a tool server for language models, on standard input and output

MODULE can be `std`: the standard library for this processor.";

const STD: [(&str, &[u8]); 3] = [("x86-64", include_bytes!("../std/x86-64.canary")), ("x86-64-v3", include_bytes!("../std/x86-64-v3.canary")), ("arm64", include_bytes!("../std/arm64.canary"))];
pub const STD_CONTRACTS: &str = include_str!("../std/std.json");

pub fn open(name: &str) -> Result<Module, String> {
    let file = match name {
        "std" => STD[if native::HERE == 2 { 2 } else if native::features() & 2 != 0 { 1 } else { 0 }].1.to_vec(),
        _ => match name.strip_prefix("std-").and_then(|n| STD.iter().find(|s| s.0 == n)) { Some(s) => s.1.to_vec(), None => std::fs::read(name).map_err(|e| format!("{name}: {e}"))? },
    };
    Module::read(&file).ok_or(format!("{name}: this is not a module, or it was damaged: the fingerprint does not fit"))
}
fn checked(name: &str) -> Result<Module, String> {
    let m = open(name)?;
    m.check().map_err(|(f, r)| format!("{name}: {} is refused at {:#x}: {:?}", m.names.get(f).cloned().unwrap_or_default(), r.at, r.why))?;
    Ok(m)
}
fn hex(b: &[u8]) -> String { b.iter().map(|b| format!("{b:02x}")).collect() }

fn main() {
    // Whoever reads our output may stop early.
    let quiet = std::panic::take_hook();
    std::panic::set_hook(Box::new(move |p| { if p.to_string().contains("Broken pipe") { std::process::exit(0) } quiet(p) }));
    let a: Vec<String> = std::env::args().skip(1).collect();
    if let Err(e) = run(&a) { eprintln!("canary: {e}"); std::process::exit(1) }
}
/// Options with a value, options without, and the rest
fn sort<'a>(a: &'a [String], with: &[&str], without: &[&str]) -> Result<(Vec<(&'a str, &'a str)>, Vec<&'a str>), String> {
    let (mut o, mut rest) = (vec![], vec![]);
    let mut i = a.iter();
    while let Some(x) = i.next() {
        if with.contains(&x.as_str()) { o.push((x.as_str(), i.next().ok_or(format!("{x} needs a value"))?.as_str())) }
        else if without.contains(&x.as_str()) { o.push((x.as_str(), "")) }
        else if x.starts_with('-') && x.len() > 1 { return Err(format!("no such option: {x}")) }
        else { rest.push(x.as_str()) }
    }
    Ok((o, rest))
}
fn run(a: &[String]) -> Result<(), String> {
    let get = |o: &[(&str, &str)], k: &str| o.iter().find(|x| x.0 == k).map(|x| x.1.to_string());
    let write = |p: &str, b: &[u8]| std::fs::write(p, b).map_err(|e| format!("{p}: {e}"));
    let text = |p: &str| if p == "std" { Ok(STD_CONTRACTS.to_string()) } else { std::fs::read_to_string(p).map_err(|e| format!("{p}: {e}")) };
    match a.first().map(|s| s.as_str()) {
        Some("adopt") => {
            let (o, r) = sort(&a[1..], &["-o", "--with", "--limit", "--machine"], &["--json"])?;
            let (contracts, objects) = r.split_last().filter(|r| !r.1.is_empty()).ok_or("adopt needs object files and contracts")?;
            let c = Contracts::read(&text(contracts)?)?;
            let own = match get(&o, "--machine").as_deref() { None => native::HERE, Some("x86-64") => 1, Some("arm64") => 2, Some(m) => return Err(format!("no such machine: {m}. There are x86-64 and arm64")) };
            let files = objects.iter().map(|p| {
                let b = std::fs::read(p).map_err(|e| format!("{p}: {e}"))?;
                // NAME.bin is the machine code of one function and nothing else, as Emperor keeps it.
                let Some(name) = std::path::Path::new(p).file_name().and_then(|n| n.to_str()).and_then(|n| n.strip_suffix(".bin")) else { return Ok(b) };
                let i = c.list.iter().position(|n| n.name == name).ok_or(format!("{p} holds machine code, and the contracts have no {name}"))?;
                Ok(object::elf(&Module { machine: own, names: vec![name.into()], functions: vec![Function { contract: c.list[i].contract.clone(), body: Some(Body { code: b, ..Default::default() }) }], proofs: vec![vec![]] }))
            }).collect::<Result<Vec<_>, String>>()?;
            let with = o.iter().filter(|x| x.0 == "--with").map(|x| checked(x.1)).collect::<Result<Vec<_>, _>>()?;
            let limit = get(&o, "--limit").map_or(Ok(2_000_000), |l| l.parse().map_err(|_| "--limit needs a number"))?;
            let json = get(&o, "--json").is_some();
            let machine = files.iter().find_map(|f| c.list.iter().find_map(|n| elf::take(f, &n.name).ok())).map_or(own, |t| t.machine);
            let r = adopt::adopt(&files, &c, machine, &with, limit, &|x, m| if !json { println!("{}", report(x, m)) })?;
            if json { println!("[{}]", r.reports.iter().map(|x| report_json(x, &r.module)).collect::<Vec<_>>().join(",\n")) }
            let refused = r.reports.iter().filter(|x| x.refusal.is_some()).count();
            // Nothing leaves without having been checked the way everybody else will check it.
            let file = r.module.write();
            Module::read(&file).ok_or("the module cannot be read again")?.check().map_err(|e| format!("the module does not hold: {e:?}"))?;
            if let Some(p) = get(&o, "-o") { write(&p, &file)? }
            if !json { println!("{} of {} accepted, {} bytes, {}", r.reports.len() - refused, r.reports.len(), file.len(), hex(&file[file.len() - 32..])) }
            if refused > 0 { return Err(format!("{refused} refused")) }
        }
        Some("check") if a.len() > 1 => for p in sort(&a[1..], &[], &["--bare"])?.1 {
            let t = std::time::Instant::now();
            let m = checked(p)?;
            if a.iter().any(|x| x == "--bare") { m.check_bare().map_err(|(i, _)| format!("{p}: {} uses the bytes below the stack pointer", m.names[i]))? }
            let f = m.write();
            println!("{p}: {} functions hold, checked in {:?}, {}", m.functions.len(), t.elapsed(), hex(&f[f.len() - 32..]));
        },
        Some("show") => { let (_, r) = sort(&a[1..], &[], &[])?; let m = checked(r.first().ok_or("show needs a module")?)?; println!("{}", show(&m, r.get(1).copied())?) }
        Some("call") => {
            let (_, r) = sort(&a[1..], &[], &[])?;
            let [p, name, ref rest @ ..] = r[..] else { return Err("call needs a module and a name".into()) };
            let m = checked(p)?;
            println!("{}", call(&m, name, rest.first().unwrap_or(&"[]"))?);
        }
        Some("filter") => {
            let (_, r) = sort(&a[1..], &[], &[])?;
            let [p, name] = r[..] else { return Err("filter needs a module and a name".into()) };
            use std::io::{Read, Write};
            let m = checked(p)?;
            let mut b = vec![];
            std::io::stdin().read_to_end(&mut b).map_err(|e| e.to_string())?;
            let out = filter(&m, name, b)?;
            std::io::stdout().write_all(&out).map_err(|e| e.to_string())?;
        }
        Some("pick") => {
            let (o, r) = sort(&a[1..], &["-o"], &[])?;
            let (p, names) = r.split_first().filter(|r| !r.1.is_empty()).ok_or("pick needs a module and names")?;
            write(&get(&o, "-o").ok_or("-o says where to")?, &pick(&checked(p)?, names)?.write())?;
        }
        Some("object") => {
            let (o, r) = sort(&a[1..], &["-o"], &["--mac"])?;
            let (p, names) = r.split_first().ok_or("object needs a module")?;
            let m = checked(p)?;
            let m = if names.is_empty() { m } else { pick(&m, names)? };
            let out = get(&o, "-o").ok_or("-o says where to")?;
            let b = if out.ends_with(".obj") { object::coff(&m)? } else if out.ends_with(".s") { object::lines(&m, get(&o, "--mac").is_some()).into_bytes() } else { object::elf(&m) };
            write(&out, &b)?;
        }
        Some("header") => {
            let p = a.get(1).ok_or("header needs contracts")?;
            let name: String = std::path::Path::new(p).file_stem().map_or("CANARY".into(), |s| s.to_string_lossy().to_uppercase().chars().map(|c| if c.is_ascii_alphanumeric() { c } else { '_' }).collect());
            print!("{}", object::header(&Contracts::read(&text(p)?)?.list, &format!("CANARY_{name}_H")));
        }
        Some("graph") => {
            let (o, r) = sort(&a[1..], &["--at"], &[])?;
            let m = checked(r.first().ok_or("graph needs a module")?)?;
            println!("{}", graph::of_module(&m)?.show(get(&o, "--at").map(|t| t.parse().map_err(|_| "--at needs a time")).transpose()?)?);
        }
        Some("mcp") => mcp::serve(&a[1..])?,
        Some("version") => println!("canary {}", env!("CARGO_PKG_VERSION")),
        None | Some("help" | "--help" | "-h") => println!("{HELP}"),
        Some(x) => return Err(format!("no such command, or something is missing: {x}. `canary help` lists them")),
    }
    Ok(())
}
pub fn report(x: &adopt::Report, m: &Module) -> String {
    match &x.refusal {
        Some(e) => format!("{:24} refused at {:#x}: {e}", x.name, x.at),
        None => match m.names.iter().position(|n| *n == x.name).and_then(|i| m.functions[i].body.as_ref()) {
            Some(b) => format!("{:24} accepted: {} bytes, stack {}, {}, found in {:?}", x.name, b.code.len(), b.stack, if b.ends { "always ends" } else { "no promise to end" }, x.time),
            None => format!("{:24} given from outside", x.name),
        },
    }
}
pub fn report_json(x: &adopt::Report, m: &Module) -> String {
    let b = m.names.iter().position(|n| *n == x.name).and_then(|i| m.functions[i].body.as_ref());
    match (&x.refusal, b) {
        (Some(e), _) => format!("{{\"name\":{},\"accepted\":false,\"object\":{},\"at\":{},\"kind\":{},\"why\":{},\"work\":{}}}", quote(&x.name), x.object, x.at, quote(&x.kind), quote(e), x.work),
        (None, b) => format!("{{\"name\":{},\"accepted\":true,\"object\":{},\"code\":{},\"stack\":{},\"ends\":{},\"work\":{}}}", quote(&x.name), x.object, b.map_or(0, |b| b.code.len()), b.map_or(0, |b| b.stack), b.is_some_and(|b| b.ends), x.work),
    }
}
pub fn pick(m: &Module, names: &[&str]) -> Result<Module, String> {
    let mut out = Module { machine: m.machine, ..Default::default() };
    for n in names { adopt::bring(&mut out, m, n).ok_or(format!("there is no function {n}"))?; }
    Ok(out)
}
/// Contracts and numbers of a module, or everything about one function.
pub fn show(m: &Module, name: Option<&str>) -> Result<String, String> {
    if name.is_some_and(|n| !m.names.iter().any(|x| x == n)) { return Err(format!("there is no function {}", name.unwrap())) }
    let mut out = vec![];
    for (i, f) in m.functions.iter().enumerate() {
        if name.is_some_and(|n| *n != m.names[i]) { continue }
        let c = &f.contract;
        let label = |x: u32| if (x as usize) < c.inputs.len() { format!("a{x}") } else if x < c.inputs.len() as u32 + c.free { format!("f{}", x as usize - c.inputs.len()) } else { "result".into() };
        let kind = |k: &Kind| match k {
            Kind::Number(w, s) => format!("{}{w}", if *s { "i" } else { "u" }), Kind::Fraction(n) => format!("f{}", n * 8), Kind::Same(i) => format!("a{i}"),
            Kind::Memory { element, bytes, mode } => format!("{} {} bytes in units of {element}", match mode { Mode::Read => "read", Mode::Write => "write", Mode::Shared => "shared" }, contract::show(bytes, &label)),
        };
        let sums = |l: &[canary::sum::Sum]| format!("[{}]", l.iter().map(|s| quote(&format!("{} >= 0", contract::show(s, &label)))).collect::<Vec<_>>().join(","));
        let mut s = format!("{{\"name\":{},\"in\":[{}],\"out\":{},\"needs\":{},\"gives\":{}", quote(&m.names[i]), c.inputs.iter().map(|k| quote(&kind(k))).collect::<Vec<_>>().join(","), c.output.as_ref().map_or("null".into(), |k| quote(&kind(k))), sums(&c.needs), sums(&c.gives));
        if let Some(b) = &f.body {
            s += &format!(",\"code\":{},\"data\":{},\"proof\":{},\"stack\":{},\"ends\":{},\"features\":{},\"landings\":{},\"calls\":[{}]", b.code.len(), b.data.len(), m.proofs[i].len(), b.stack, b.ends, b.features, b.landings.len(), b.calls.iter().map(|c| quote(&m.names[c.1])).collect::<Vec<_>>().join(","));
            if name.is_some() {
                let own = |x: u32| format!("v{x}");
                s += &format!(",\"bytes\":\"{}\",\"known\":[{}]", hex(&b.code), b.landings.iter().map(|l| format!("{{\"at\":{},\"values\":{{{}}},\"facts\":[{}],\"falls\":[{}]}}", l.at,
                    l.regs.iter().map(|(r, v)| format!("{}:{}", quote(&adopt::register(machine(m.machine).unwrap(), *r)), quote(&contract::show(v, &own)))).collect::<Vec<_>>().join(","),
                    l.facts.iter().map(|f| quote(&format!("{} >= 0", contract::show(f, &own)))).collect::<Vec<_>>().join(","),
                    l.rank.iter().map(|f| quote(&contract::show(f, &own))).collect::<Vec<_>>().join(","))).collect::<Vec<_>>().join(",\n"));
            }
        } else { s += ",\"given\":true" }
        out.push(s + "}");
    }
    Ok(if name.is_some() { out.remove(0) } else { format!("{{\"machine\":{},\"functions\":[\n{}\n]}}", quote(["", "x86-64", "arm64"][m.machine as usize]), out.join(",\n")) })
}
/// Arguments as JSON: numbers, texts and lists for memory. `{"zero": 40}` is memory with 40 elements that are 0.
pub fn values(c: &Contract, text: &str) -> Result<(Vec<Value>, Vec<u64>), String> {
    let j = Json::read(text).ok_or("the arguments are not JSON")?;
    let l = j.list().ok_or("the arguments are a list")?;
    if l.len() != c.inputs.len() + c.free as usize { return Err(format!("{} arguments are needed, not {}", c.inputs.len() + c.free as usize, l.len())) }
    let whole = |j: &Json| -> Result<u64, String> { match j { Json::Number(n) if n.fract() == 0.0 && n.abs() < 9.1e15 => Ok(*n as i64 as u64), Json::Text(t) => t.parse::<u64>().or_else(|_| t.parse::<i64>().map(|v| v as u64)).map_err(|_| format!("{t} is not a whole number")), _ => Err("a whole number is needed; large ones as a text".into()) } };
    let mut out = vec![];
    for (j, k) in l.iter().zip(&c.inputs) {
        out.push(match k {
            Kind::Number(..) => Value::Number(whole(j)?),
            Kind::Fraction(n) => match j { Json::Number(v) => if *n == 4 { Value::F32(*v as f32) } else { Value::F64(*v) }, _ => return Err("a fraction is needed".into()) },
            Kind::Same(_) => return Err("this is no input".into()),
            Kind::Memory { element, .. } => {
                let e = *element as usize;
                if e > 8 { return Err("memory in units of more than 8 bytes is given as bytes".into()) }
                Value::Memory(match j {
                    Json::Text(t) => t.clone().into_bytes(),
                    Json::List(l) => { let mut b = vec![]; for x in l { match x { Json::Number(v) if v.fract() != 0.0 => if e == 4 { b.extend((*v as f32).to_le_bytes()) } else { b.extend(v.to_le_bytes()) }, x => b.extend(&whole(x)?.to_le_bytes()[..e]) } } b }
                    Json::Object(_) => { if let Some(n) = j.get("zero").and_then(Json::whole).filter(|n| (0..1 << 28).contains(n)) { vec![0; n as usize * e] } else if let Some(l) = j.get("fractions").and_then(Json::list) { let mut b = vec![]; for x in l { let Json::Number(v) = x else { return Err("fractions are numbers".into()) }; if e == 4 { b.extend((*v as f32).to_le_bytes()) } else { b.extend(v.to_le_bytes()) } } b } else { return Err("memory is a text, a list, {\"fractions\": [...]} or {\"zero\": N}".into()) } }
                    _ => return Err("memory is a text, a list, {\"fractions\": [...]} or {\"zero\": N}".into()),
                })
            }
        })
    }
    Ok((out, l[c.inputs.len()..].iter().map(whole).collect::<Result<_, _>>()?))
}
pub fn call(m: &Module, name: &str, arguments: &str) -> Result<String, String> {
    let i = m.names.iter().position(|n| n == name).ok_or(format!("there is no function {name}"))?;
    // Only what is needed is loaded.
    let m = pick(m, &[&m.names[i]])?;
    let i = m.names.iter().position(|n| n == name).unwrap();
    let c = &m.functions[i].contract;
    let (v, free) = values(c, arguments)?;
    let l = native::Loaded::new(&m, &|_| None)?;
    let r = native::call(&l, &m, i, &v, &free, true).map_err(|e| match e { Fault::Contract(s) => format!("the contract is not kept: {s}"), Fault::Alarm(s) => format!("ALARM: {s}. The checker had excluded this; please report it"), Fault::Time => "it took too long".into() })?;
    // The tripwire: is the code still what was checked?
    if !l.intact() { return Err("ALARM: the code was changed while it ran".into()) }
    let mut out = vec![];
    match c.output { Some(Kind::Number(64, false)) => out.push(format!("\"result\":{}", big(r.number))), Some(Kind::Number(w, s)) => out.push(format!("\"result\":{}", if s { let k = 64 - w; big_signed((r.number << k) as i64 >> k) } else { big(r.number) })), Some(Kind::Fraction(_)) => out.push(format!("\"result\":{}", fraction(r.fraction))), _ => {} }
    let mut k = 0;
    for (j, x) in c.inputs.iter().enumerate() {
        if let Kind::Memory { element, mode, .. } = x {
            if *mode != Mode::Read { let e = (*element as usize).min(8); out.push(format!("\"a{j}\":[{}]", r.memory[k].chunks(e).map(|b| { let mut v = [0; 8]; v[..b.len()].copy_from_slice(b); big(u64::from_le_bytes(v)) }).collect::<Vec<_>>().join(","))) }
            k += 1;
        }
    }
    Ok(format!("{{{}}}", out.join(",")))
}
/// Numbers above 2^53 as texts, because many who read JSON would round them.
fn big(v: u64) -> String { if v < 1 << 53 { v.to_string() } else { format!("\"{v}\"") } }
fn big_signed(v: i64) -> String { if v.unsigned_abs() < 1 << 53 { v.to_string() } else { format!("\"{v}\"") } }
/// JSON has no infinity or not-a-number, so a result that is neither is null.
fn fraction(v: f64) -> String { if v.is_finite() { v.to_string() } else { "null".into() } }
fn filter(m: &Module, name: &str, input: Vec<u8>) -> Result<Vec<u8>, String> {
    let i = m.names.iter().position(|n| n == name).ok_or(format!("there is no function {name}"))?;
    let c = &m.functions[i].contract;
    let fits = matches!(c.inputs[..], [Kind::Memory { mode: Mode::Read, .. }, Kind::Number(64, false), Kind::Memory { mode: Mode::Write, .. }, Kind::Number(64, false)]) && matches!(c.output, Some(Kind::Number(64, _)));
    if !fits { return Err("a filter has the inputs (read u8[n], n, write u8[m], m) and gives a size".into()) }
    let l = native::Loaded::new(m, &|_| None)?;
    // The function says with its contract how much room it needs. Try more until it is content.
    let n = input.len() as u64;
    let mut room = n.max(4096);
    loop {
        let v = [Value::Memory(input.clone()), Value::Number(n), Value::Memory(vec![0; room as usize]), Value::Number(room)];
        match native::call(&l, m, i, &v, &[], true) {
            Ok(r) => { if r.number as i64 > room as i64 || (r.number as i64) < 0 { return Err(format!("it gives {}", r.number as i64)) } return Ok(r.memory[1][..r.number as usize].to_vec()) }
            Err(Fault::Contract(_)) if room < n.saturating_mul(64).max(1 << 20) => room *= 2,
            Err(e) => return Err(format!("{e:?}")),
        }
    }
}
