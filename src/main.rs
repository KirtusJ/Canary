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
use contract::{Element, Named};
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
  canary call MODULE NAME [ARGUMENTS] [--contracts CONTRACTS.json]
        runs a function; arguments are a JSON list: numbers, texts, and lists for memory. A module knows how large the
        elements of its memory are; the contracts also know whether they are fractions or have a sign. `std` brings its own
  canary filter MODULE NAME < IN > OUT          runs a function with (in: read u8[n], n, out: write u8[m], m) -> size
  canary pick MODULE NAME... -o OUT.canary      a smaller module: these functions and what they call
  canary object MODULE [NAME]... -o OUT.o       for a linker. OUT.obj: for Windows. OUT.s: for an assembler
  canary header CONTRACTS.json [-o OUT.h]       the header for C and C++
  canary graph MODULE [--at T]                  what calls what, in space and time, as JSON
  canary mcp [MODULE]... [--contracts CONTRACTS.json]...
        a tool server for language models, on standard input and output. Without modules it has std
  canary version

MODULE can be `std`: the standard library for this processor.
The exit status is 0 if all is well, 1 if something was refused, 2 if the question could not be answered (a missing file, a
mistake in a contract), and 3 if something happened that the checker had excluded.";

/// Why a command ends without success, and with which status
#[derive(Debug, PartialEq)]
pub struct No(pub i32, pub String);
impl From<String> for No { fn from(s: String) -> No { No(2, s) } }
impl From<&str> for No { fn from(s: &str) -> No { No(2, s.into()) } }
impl From<Fault> for No {
    fn from(f: Fault) -> No { match f { Fault::Contract(s) => No(1, format!("the contract is not kept: {s}")), Fault::Alarm(s) => No(3, format!("ALARM: {s}. The checker had excluded this; please report it")), Fault::Time => No(1, "it took too long".into()) } }
}

const STD: [(&str, &[u8]); 3] = [("x86-64", include_bytes!("../std/x86-64.canary")), ("x86-64-v3", include_bytes!("../std/x86-64-v3.canary")), ("arm64", include_bytes!("../std/arm64.canary"))];
pub const STD_CONTRACTS: &str = include_str!("../std/std.json");

pub fn open(name: &str) -> Result<Module, String> {
    let file = match name {
        "std" => STD[if native::HERE == 2 { 2 } else if native::features() & 2 != 0 { 1 } else { 0 }].1.to_vec(),
        _ => match name.strip_prefix("std-").and_then(|n| STD.iter().find(|s| s.0 == n)) { Some(s) => s.1.to_vec(), None => std::fs::read(name).map_err(|e| format!("{name}: {e}"))? },
    };
    Module::read(&file).ok_or(format!("{name}: this is not a module, or it was damaged: the fingerprint does not fit"))
}
fn checked(name: &str) -> Result<Module, No> {
    let m = open(name)?;
    m.check().map_err(|(f, r)| No(1, format!("{name}: {} is refused at {:#x}: {:?}", m.names.get(f).cloned().unwrap_or_default(), r.at, r.why)))?;
    Ok(m)
}
/// The contract of a function as somebody wrote it down for this module, with names and types. It has to be the one in the module.
pub fn said<'a>(list: &'a [Named], m: &Module, name: &str) -> Result<Option<&'a Named>, String> {
    let (Some(n), Some(i)) = (list.iter().rev().find(|n| n.name == name), m.names.iter().position(|n| n == name)) else { return Ok(None) };
    if n.contract != m.functions[i].contract { return Err(format!("the contract given for {name} is not the one in the module")) }
    Ok(Some(n))
}
/// The contracts of the library that are in the module, whatever its file is called. Another function of the same name is another function.
pub fn library(m: &Module) -> Result<Vec<Named>, String> {
    Ok(Contracts::read(STD_CONTRACTS)?.list.into_iter().filter(|n| m.names.iter().position(|x| *x == n.name).is_some_and(|i| m.functions[i].contract == n.contract)).collect())
}
fn hex(b: &[u8]) -> String { b.iter().map(|b| format!("{b:02x}")).collect() }

fn main() {
    // Whoever reads our output may stop early.
    let quiet = std::panic::take_hook();
    std::panic::set_hook(Box::new(move |p| {
        let t = p.to_string();
        if t.contains("Broken pipe") { std::process::exit(0) }
        if let Some((_, why)) = t.split_once("failed printing to stdout: ") { eprintln!("canary: the output cannot be written: {why}"); std::process::exit(2) }
        quiet(p)
    }));
    let a: Vec<String> = std::env::args().skip(1).collect();
    if let Err(No(status, e)) = run(&a) { eprintln!("canary: {e}"); std::process::exit(status) }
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
/// Nothing that somebody typed is passed over in silence.
fn most(rest: &[&str], n: usize) -> Result<(), String> { rest.get(n).map_or(Ok(()), |x| Err(format!("{x} is one argument too many"))) }
fn run(a: &[String]) -> Result<(), No> {
    if a.len() > 1 && a[1..].iter().any(|x| x == "--help" || x == "-h") { println!("{HELP}"); return Ok(()) }
    let get = |o: &[(&str, &str)], k: &str| o.iter().find(|x| x.0 == k).map(|x| x.1.to_string());
    let write = |p: &str, b: &[u8]| std::fs::write(p, b).map_err(|e| format!("{p}: {e}"));
    let text = |p: &str| if p == "std" { Ok(STD_CONTRACTS.to_string()) } else { std::fs::read_to_string(p).map_err(|e| format!("{p}: {e}")) };
    // Contracts from the files of --contracts
    let known = |o: &[(&str, &str)]| -> Result<Vec<Named>, String> {
        let mut l = vec![];
        for x in o.iter().filter(|x| x.0 == "--contracts") { l.extend(Contracts::read(&text(x.1)?).map_err(|e| format!("{}: {e}", x.1))?.list) }
        Ok(l)
    };
    match a.first().map(|s| s.as_str()) {
        Some("adopt") => {
            let (o, r) = sort(&a[1..], &["-o", "--with", "--limit", "--machine"], &["--json"])?;
            let (contracts, objects) = r.split_last().filter(|r| !r.1.is_empty()).ok_or("adopt needs object files and contracts")?;
            let c = Contracts::read(&text(contracts)?).map_err(|e| format!("{contracts}: {e}"))?;
            if c.list.is_empty() { return Err(format!("{contracts} has a contract for no function").into()) }
            let own = match get(&o, "--machine").as_deref() { None => native::HERE, Some("x86-64") => 1, Some("arm64") => 2, Some(m) => return Err(format!("no such machine: {m}. There are x86-64 and arm64").into()) };
            let files = objects.iter().map(|p| {
                let b = std::fs::read(p).map_err(|e| format!("{p}: {e}"))?;
                // NAME.bin is the machine code of one function and nothing else, as Emperor keeps it.
                let Some(name) = std::path::Path::new(p).file_name().and_then(|n| n.to_str()).and_then(|n| n.strip_suffix(".bin")) else { return Ok(b) };
                let i = c.list.iter().position(|n| n.name == name).ok_or(format!("{p} holds machine code, and the contracts have no {name}"))?;
                Ok(object::bare(own, name, &c.list[i].contract, b))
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
            // A module without functions helps nobody, and would replace one that does.
            let none = r.module.names.is_empty();
            if let Some(p) = get(&o, "-o") { if !none { write(&p, &file)? } }
            if !json { if none { println!("0 of {} accepted{}", r.reports.len(), match get(&o, "-o") { Some(p) if refused == 0 => format!(", and {p} was not written"), _ => String::new() }) } else { println!("{} of {} accepted, {} bytes, {}", r.reports.len() - refused, r.reports.len(), file.len(), hex(&file[file.len() - 32..])) } }
            if refused > 0 { return Err(No(1, format!("{refused} refused{}", match get(&o, "-o") { Some(p) if none => format!(", and {p} was not written"), Some(p) => format!("; {p} has the others"), None => String::new() }))) }
        }
        Some("check") => {
            let r = sort(&a[1..], &[], &["--bare"])?.1;
            if r.is_empty() { return Err("check needs a module".into()) }
            for p in r {
                let t = std::time::Instant::now();
                let m = checked(p)?;
                if a.iter().any(|x| x == "--bare") { m.check_bare().map_err(|(i, _)| No(1, format!("{p}: {} uses the bytes below the stack pointer", m.names[i])))? }
                let f = m.write();
                println!("{p}: {} functions hold, checked in {:?}, {}", m.functions.len(), t.elapsed(), hex(&f[f.len() - 32..]));
            }
        }
        Some("show") => { let (_, r) = sort(&a[1..], &[], &[])?; most(&r, 2)?; let m = checked(r.first().ok_or("show needs a module")?)?; println!("{}", show(&m, r.get(1).copied())?) }
        Some("call") => {
            let (o, r) = sort(&a[1..], &["--contracts"], &[])?;
            let [p, name, ref rest @ ..] = r[..] else { return Err("call needs a module and a name".into()) };
            most(&r, 3)?;
            let m = checked(p)?;
            let mut list = library(&m)?;
            list.extend(known(&o)?);
            let (out, open) = call(&m, name, rest.first().unwrap_or(&"[]"), said(&list, &m, name)?)?;
            println!("{out}");
            if let Some(o) = open { eprintln!("canary: {o}. `--contracts CONTRACTS.json` says it") }
        }
        Some("filter") => {
            let (_, r) = sort(&a[1..], &[], &[])?;
            most(&r, 2)?;
            let [p, name] = r[..] else { return Err("filter needs a module and a name".into()) };
            use std::io::{Read, Write};
            let m = checked(p)?;
            let mut b = vec![];
            std::io::stdin().read_to_end(&mut b).map_err(|e| e.to_string())?;
            let out = filter(&m, name, b)?;
            if let Err(e) = std::io::stdout().write_all(&out) { if e.kind() != std::io::ErrorKind::BrokenPipe { return Err(format!("the output cannot be written: {e}").into()) } }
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
            let b = if out.to_lowercase().ends_with(".obj") { object::coff(&m)? } else if out.ends_with(".asm") { return Err(format!("{out}: the lines are for the assembler of gcc and clang, and end in .s").into()) } else if out.to_lowercase().ends_with(".s") { object::lines(&m, get(&o, "--mac").is_some()).into_bytes() } else { object::elf(&m) };
            write(&out, &b)?;
        }
        Some("header") => {
            let (o, r) = sort(&a[1..], &["-o"], &[])?;
            let p = r.first().ok_or("header needs contracts")?;
            most(&r, 1)?;
            let t = text(p)?;
            let name: String = std::path::Path::new(p).file_stem().map_or("CANARY".into(), |s| s.to_string_lossy().to_uppercase().chars().map(|c| if c.is_ascii_alphanumeric() { c } else { '_' }).collect());
            // Two files with the same name in different folders are two headers.
            let guard = format!("CANARY_{name}_{}_H", hex(&sha256(t.as_bytes())[..4]).to_uppercase());
            let h = object::header(&Contracts::read(&t).map_err(|e| format!("{p}: {e}"))?.list, &guard)?;
            match get(&o, "-o") { Some(f) => write(&f, h.as_bytes())?, None => print!("{h}") }
        }
        Some("graph") => {
            let (o, r) = sort(&a[1..], &["--at"], &[])?;
            most(&r, 1)?;
            let m = checked(r.first().ok_or("graph needs a module")?)?;
            println!("{}", graph::of_module(&m)?.show(get(&o, "--at").map(|t| t.parse().map_err(|_| "--at needs a time")).transpose()?)?);
        }
        Some("mcp") => { let (o, r) = sort(&a[1..], &["--contracts"], &[])?; let list = known(&o)?; mcp::serve(&r, list)? }
        Some("version" | "--version" | "-V") => println!("canary {}", env!("CARGO_PKG_VERSION")),
        None | Some("help" | "--help" | "-h") => println!("{HELP}"),
        Some(x) => return Err(format!("no such command: {x}. `canary help` lists them").into()),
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
/// The largest whole number up to which every whole number is exact in JSON as most programs read it
const EXACT: f64 = 9007199254740991.0;
/// A whole number of so many bits, or why not
fn whole(j: &Json, bits: u32, signed: Option<bool>) -> Result<u64, String> {
    let v: i128 = match j {
        Json::Number(n) if n.fract() != 0.0 => return Err(format!("{n} is no whole number")),
        Json::Number(n) if n.abs() > EXACT => return Err(format!("{n:e} may have been rounded on its way here. Write numbers above 9007199254740991 as texts, \"12345678901234567890\"")),
        Json::Number(n) => *n as i128,
        Json::Text(t) => t.parse().map_err(|_| format!("{} is no whole number", quote(t)))?,
        _ => return Err("a whole number is needed".into()),
    };
    // If nobody says whether there is a sign, both are possible.
    let low = if signed == Some(false) { 0 } else { -1i128 << (bits - 1) };
    let high = if signed == Some(true) { (1i128 << (bits - 1)) - 1 } else { (1i128 << bits) - 1 };
    if v < low || v > high { return Err(format!("{v} is not between {low} and {high}")) }
    Ok(v as u64)
}
/// A fraction. Three have no number in JSON and are texts, with the names Protocol Buffers and others use.
fn fraction(j: &Json, bytes: usize) -> Result<f64, String> {
    let v = match j { Json::Number(v) if v.is_infinite() => return Err("this number is too large for a fraction. \"Infinity\" is written as a text".into()), Json::Number(v) => *v, Json::Text(t) if t == "NaN" => f64::NAN, Json::Text(t) if t == "Infinity" => f64::INFINITY, Json::Text(t) if t == "-Infinity" => f64::NEG_INFINITY, _ => return Err("a fraction is a number, or \"NaN\", \"Infinity\" or \"-Infinity\"".into()) };
    if v.is_finite() && bytes == 4 && (v as f32).is_infinite() { return Err(format!("{v:e} is too large for f32")) }
    Ok(v)
}
fn bytes(v: f64, bytes: usize) -> Vec<u8> { if bytes == 4 { (v as f32).to_le_bytes().to_vec() } else { v.to_le_bytes().to_vec() } }
/// The shortest number that is read as the same fraction again
fn fraction_text(v: f64, bytes: usize) -> String { if v.is_nan() { "\"NaN\"".into() } else if v.is_infinite() { if v > 0.0 { "\"Infinity\"" } else { "\"-Infinity\"" }.into() } else if bytes == 4 { format!("{:?}", v as f32) } else { format!("{v:?}") } }
/// What an input holds: as the contract says, or if nobody knows, as far as its value shows it
type Holds = Vec<Element>;
/// Arguments as JSON: numbers, texts and lists for memory. `{"zero": 40}` is memory with 40 elements that are 0.
pub fn values(c: &Contract, text: &str, said: Option<&Named>) -> Result<(Vec<Value>, Vec<u64>, Holds), String> {
    let j = Json::read(text).ok_or_else(|| format!("the arguments are not JSON: {}", json::trouble(text)))?;
    let l = j.list().ok_or("the arguments are a list")?;
    let name = |i: usize| said.and_then(|n| n.names.get(i).cloned()).unwrap_or_else(|| if i < c.inputs.len() { format!("a{i}") } else { format!("f{}", i - c.inputs.len()) });
    let count = c.inputs.len() + c.free as usize;
    if l.len() != count { return Err(format!("{count} arguments are needed ({}), not {}", (0..count).map(name).collect::<Vec<_>>().join(", "), l.len())) }
    let mut holds = said.map_or(vec![Element::Unknown; c.inputs.len()], |n| n.elements());
    let mut out = vec![];
    for (i, (j, k)) in l.iter().zip(&c.inputs).enumerate() {
        let say = |e: String| format!("{}: {e}", name(i));
        out.push(match k {
            Kind::Number(w, s) => Value::Number(whole(j, *w as u32, Some(*s)).map_err(say)?),
            Kind::Fraction(n) => { let v = fraction(j, *n as usize).map_err(say)?; if *n == 4 { Value::F32(v as f32) } else { Value::F64(v) } }
            Kind::Same(_) => return Err("this is no input".into()),
            Kind::Memory { element, .. } => {
                let e = *element as usize;
                // Blocks of more than 8 bytes are given and shown as bytes.
                let unit = if e > 8 { 1 } else { e };
                let form = || say("memory is a list, a text (its bytes), {\"fractions\": [...]} or {\"zero\": N}".into());
                let known = holds[i];
                let broken = |l: &[Json]| l.iter().any(|x| matches!(x, Json::Number(v) if v.fract() != 0.0) || matches!(x, Json::Text(t) if ["NaN", "Infinity", "-Infinity"].contains(&t.as_str())));
                let (list, parts) = match j {
                    Json::Text(t) => { out.push(Value::Memory(t.clone().into_bytes())); continue }
                    // One fraction in a list makes all of them fractions: 1 beside 2.5 is 1.0.
                    Json::List(l) => (&l[..], known == Element::Fraction || known == Element::Unknown && (unit == 4 || unit == 8) && broken(l)),
                    Json::Object(o) => match (&o[..], j.get("zero").and_then(Json::whole), j.get("fractions").and_then(Json::list)) {
                        ([_], Some(n), _) if (0..1 << 28).contains(&n) => { out.push(Value::Memory(vec![0; n as usize * e])); continue }
                        ([_], _, Some(l)) if known == Element::Fraction || known == Element::Unknown && (unit == 4 || unit == 8) => (l, true),
                        ([_], _, Some(_)) => return Err(say("the contract says that there are no fractions here".into())),
                        _ => return Err(form()),
                    },
                    _ => return Err(form()),
                };
                // What somebody writes with a sign has one.
                if parts { holds[i] = Element::Fraction } else if known == Element::Unknown && list.iter().any(|x| matches!(x, Json::Number(v) if *v < 0.0) || matches!(x, Json::Text(t) if t.starts_with('-'))) { holds[i] = Element::Signed }
                let signed = match known { Element::Signed => Some(true), Element::Unsigned if e <= 8 => Some(false), _ => None };
                let mut b = Vec::with_capacity(list.len() * unit);
                for (k, x) in list.iter().enumerate() { let at = |e| say(format!("element {k}: {e}")); if parts { b.extend(bytes(fraction(x, unit).map_err(at)?, unit)) } else { b.extend(&whole(x, 8 * unit as u32, signed).map_err(at)?.to_le_bytes()[..unit]) } }
                Value::Memory(b)
            }
        })
    }
    let free = l[c.inputs.len()..].iter().enumerate().map(|(i, j)| whole(j, 64, Some(false)).map_err(|e| format!("{}: {e}", name(c.inputs.len() + i)))).collect::<Result<_, _>>()?;
    Ok((out, free, holds))
}
/// Runs a function. Gives the answer as JSON, and what could not be known about it.
pub fn call(m: &Module, name: &str, arguments: &str, said: Option<&Named>) -> Result<(String, Option<String>), No> {
    let i = m.names.iter().position(|n| n == name).ok_or(format!("there is no function {name}"))?;
    // Only what is needed is loaded.
    let m = pick(m, &[&m.names[i]])?;
    let i = m.names.iter().position(|n| n == name).unwrap();
    let c = &m.functions[i].contract;
    let (v, free, holds) = values(c, arguments, said)?;
    let l = native::Loaded::new(&m, &|_| None)?;
    let r = native::call(&l, &m, i, &v, &free, true)?;
    // The tripwire: is the code still what was checked?
    if !l.intact() { return Err(No(3, "ALARM: the code was changed while it ran".into())) }
    let mut out = vec![];
    match c.output { Some(Kind::Number(_, false)) => out.push(format!("\"result\":{}", big(r.number))), Some(Kind::Number(_, true)) => out.push(format!("\"result\":{}", big_signed(r.number as i64))), Some(Kind::Fraction(n)) => out.push(format!("\"result\":{}", fraction_text(r.fraction, n as usize))), _ => {} }
    let (mut k, mut open) = (0, vec![]);
    for (j, x) in c.inputs.iter().enumerate() {
        if let Kind::Memory { element, mode, .. } = x {
            let e = *element as usize;
            let unit = if e > 8 { 1 } else { e };
            if *mode != Mode::Read {
                let one = |b: &[u8]| { let mut v = [0; 8]; v[..b.len()].copy_from_slice(b); let v = u64::from_le_bytes(v); match holds[j] { Element::Fraction => fraction_text(if unit == 4 { f32::from_bits(v as u32) as f64 } else { f64::from_bits(v) }, unit), Element::Signed => { let k = 64 - 8 * unit; big_signed((v << k) as i64 >> k) } _ => big(v) } };
                out.push(format!("\"a{j}\":[{}]", r.memory[k].chunks(unit).map(one).collect::<Vec<_>>().join(",")));
            }
            // Bytes are mostly texts, so for them and for pairs of bytes it is said only if another input shows that signs are meant.
            if holds[j] == Element::Unknown && (e == 4 || e == 8 || e < 4 && *mode != Mode::Read && holds.contains(&Element::Signed)) { open.push(format!("a{j}")) }
            k += 1;
        }
    }
    let open = if open.is_empty() { None } else { Some(format!("the module does not say whether {} {} fractions or numbers with a sign, and they were taken as whole numbers without one", open.join(" and "), if open.len() == 1 { "holds" } else { "hold" })) };
    Ok((format!("{{{}}}", out.join(",")), open))
}
/// Numbers above 2^53 as texts, because many who read JSON would round them.
fn big(v: u64) -> String { if v < 1 << 53 { v.to_string() } else { format!("\"{v}\"") } }
fn big_signed(v: i64) -> String { if v.unsigned_abs() < 1 << 53 { v.to_string() } else { format!("\"{v}\"") } }
fn filter(m: &Module, name: &str, input: Vec<u8>) -> Result<Vec<u8>, No> {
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
            Ok(r) => { if !l.intact() { return Err(No(3, "ALARM: the code was changed while it ran".into())) } if r.number as i64 > room as i64 || (r.number as i64) < 0 { return Err(No(1, format!("it gives {}", r.number as i64))) } return Ok(r.memory[1][..r.number as usize].to_vec()) }
            Err(Fault::Contract(_)) if room < n.saturating_mul(64).max(1 << 20) => room *= 2,
            Err(e) => return Err(e.into()),
        }
    }
}
