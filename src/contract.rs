//! Contracts as people and machines write them: `read u32[n]`, `size`, `result <= 2*n + 1`. And as C sees them.
use canary::{check::{Contract, Kind, Mode}, sum::Sum};
use crate::json::Json;

/// A contract and the names used in it: inputs, free names, `result`.
#[derive(Clone, Debug)]
pub struct Named { pub name: String, pub contract: Contract, pub names: Vec<String>, pub types: Vec<String>, pub out: String, pub about: String, /** For each input how many bytes belong to one step of the length the work is shared out by */ pub pieces: Option<(usize, Vec<i128>)>, pub needs: Vec<String>, pub gives: Vec<String> }

/// What stands in memory. A module knows only how large an element is; the contract knows the rest.
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Element { Unsigned, Signed, Fraction, Unknown }
impl Named {
    /// For each input what its memory holds
    pub fn elements(&self) -> Vec<Element> {
        self.types.iter().map(|t| match t.split_once('[').and_then(|t| t.0.trim().rsplit(' ').next()) { Some(t) if t.starts_with('f') => Element::Fraction, Some(t) if t.starts_with('i') => Element::Signed, Some(t) if t.starts_with('u') => Element::Unsigned, _ => Element::Unknown }).collect()
    }
}

/// Everything a contract can say about a function.
const WORDS: [&str; 12] = ["name", "about", "in", "out", "needs", "gives", "free", "pieces", "ends", "given", "optional", "facts"];
/// Refuses a word that is not known. Passed over in silence, `"end": true` would be a promise that somebody wrote down and nobody keeps.
pub fn words(j: &Json, known: &[&str]) -> Result<(), String> {
    let Json::Object(o) = j else { return Err("an object {...} is needed here".into()) };
    let Some((w, _)) = o.iter().find(|e| !known.contains(&e.0.as_str())) else { return Ok(()) };
    let near = known.iter().map(|k| (far(k, &w.trim().to_lowercase()), k)).min().filter(|n| n.0 <= 2 && n.0 < w.chars().count());
    Err(match near { Some((_, k)) => format!("there is no {} here. Is {} meant?", crate::json::quote(w), crate::json::quote(k)), None => format!("there is no {} here. There are {}", crate::json::quote(w), known.join(", ")) })
}
/// How many letters have to be changed, added or taken away to make one word of the other
fn far(a: &str, b: &str) -> usize {
    let b: Vec<char> = b.chars().collect();
    let mut row: Vec<usize> = (0..=b.len()).collect();
    for (i, x) in a.chars().enumerate() { let mut left = i + 1; for (j, y) in b.iter().enumerate() { let v = (row[j] + (x != *y) as usize).min(row[j + 1] + 1).min(left + 1); row[j] = left; left = v } row[b.len()] = left }
    row[b.len()]
}
/// A name that sums can use: letters, digits and _, and no digit first
fn plain(n: &str) -> bool { n.chars().next().is_some_and(|c| c.is_alphabetic() || c == '_') && n.chars().all(|c| c.is_alphanumeric() || c == '_') }

pub fn read(j: &Json) -> Result<Named, String> {
    let name = j.get("name").and_then(Json::text).filter(|n| !n.is_empty()).ok_or("a function has a name")?.to_string();
    let say = |m: String| format!("{name}: {m}");
    // The rule of the file: `Module::read` takes no other names.
    if name.len() > 64 || !name.is_ascii() || !plain(&name) { return Err(say("the name of a function has at most 64 letters from A to Z, digits and _, and no digit first. `objcopy --redefine-sym` gives a function another name".into())) }
    words(j, &WORDS).map_err(&say)?;
    for k in ["about", "out", "pieces"] { if !matches!(j.get(k), None | Some(Json::Null | Json::Text(_))) { return Err(say(format!("{k} is a text"))) } }
    for k in ["ends", "given", "optional"] { if !matches!(j.get(k), None | Some(Json::Null | Json::Bool(_))) { return Err(say(format!("{k} is true or false, without quotes"))) } }
    let list = |k: &str| -> Result<Vec<Json>, String> { match j.get(k) { None | Some(Json::Null) => Ok(vec![]), Some(v) => v.list().map(|l| l.to_vec()).ok_or(say(format!("{k} is a list"))) } };
    let (mut names, mut types) = (vec![], vec![]);
    for i in list("in")? {
        let p: Vec<&str> = i.list().map(|l| l.iter().filter_map(Json::text).collect()).unwrap_or_default();
        let [n, t] = p[..] else { return Err(say("an input is a name and a type".into())) };
        new(n, &names).map_err(&say)?;
        names.push(n.to_string());
        types.push(t.to_string());
    }
    let mut free = 0;
    for f in list("free")? { let n = f.text().ok_or(say("a free name is a text".into()))?; new(n, &names).map_err(&say)?; names.push(n.to_string()); free += 1 }
    names.push("result".into());
    let inputs = types.iter().map(|t| kind(t, &names)).collect::<Result<Vec<_>, _>>().map_err(&say)?;
    let out = j.get("out").and_then(Json::text).unwrap_or("").to_string();
    let output = if out.is_empty() { None } else if let Some(i) = names[..inputs.len()].iter().position(|n| *n == out) { Some(Kind::Same(i as u32)) } else { Some(kind(&out, &names).map_err(&say)?) };
    let rules = |k: &str| -> Result<Vec<Sum>, String> { let mut v = vec![]; for r in list(k)? { v.extend(rule(r.text().ok_or(say(format!("{k} holds texts")))?, &names).map_err(&say)?) } Ok(v) };
    let contract = Contract { needs: rules("needs")?, gives: rules("gives")?, inputs, free, output };
    if !contract.gives.is_empty() && contract.output.is_none() { return Err(say("gives says something about the result, and there is no \"out\"".into())) }
    let texts = |k: &str| list(k).unwrap_or_default().iter().filter_map(|t| t.text().map(|t| t.to_string())).collect();
    let pieces = match j.get("pieces").and_then(Json::text) {
        None => None,
        Some(p) => { let x = names.iter().position(|n| n == p).ok_or(say(format!("there is no name {p}")))?; Some((x, pieces(&contract, x).ok_or(say(format!("the work cannot be shared out by {p}: every memory that is written has to be a multiple of {p} long, and nothing else")))?)) }
    };
    let about = j.get("about").and_then(Json::text).unwrap_or("").to_string();
    Ok(Named { name: name.clone(), contract, names, types, out, about, pieces, needs: texts("needs"), gives: texts("gives") })
}
/// `"pieces": "n"` says that the work makes sense in parts of the length n. Whether that is safe the contract has to show: then
/// a call with a part of the memory is in the contract too, and parts that do not overlap write nothing another one uses.
/// Gives for each input how many bytes belong to one step of n; 0 is the whole.
fn pieces(c: &Contract, x: usize) -> Option<Vec<i128>> {
    if c.free > 0 || matches!(c.output, Some(Kind::Same(_))) || c.inputs.get(x) != Some(&Kind::Number(64, false)) { return None }
    // What holds for the whole length has to hold for every smaller one.
    if c.needs.iter().any(|s| s.of(x as u32) > 0) { return None }
    c.inputs.iter().map(|k| match k {
        Kind::Memory { bytes, mode, .. } => match (bytes.of(x as u32), mode) {
            (0, Mode::Read | Mode::Shared) => Some(0),
            (k @ 1.., Mode::Read | Mode::Write) if bytes.c == 0 && bytes.t.len() == 1 => Some(k),
            _ => None,
        },
        _ => Some(0),
    }).collect()
}
fn new(n: &str, names: &[String]) -> Result<(), String> {
    if !plain(n) { return Err(format!("{} cannot be a name here: letters, digits and _, and no digit first", crate::json::quote(n))) }
    if names.iter().any(|x| x == n) || n == "result" { return Err(format!("the name {n} is taken")) }
    Ok(())
}
fn kind(t: &str, names: &[String]) -> Result<Kind, String> {
    let number = |t: &str| Some(match t { "u8" => (8, false), "u16" => (16, false), "u32" => (32, false), "u64" | "size" => (64, false), "i8" => (8, true), "i16" => (16, true), "i32" => (32, true), "i64" => (64, true), _ => return None });
    let t = t.trim();
    if let Some((w, s)) = number(t) { return Ok(Kind::Number(w, s)) }
    if t == "f32" { return Ok(Kind::Fraction(4)) }
    if t == "f64" { return Ok(Kind::Fraction(8)) }
    let bad = || format!("no such type: {t}. There are u8 to u64, i8 to i64, size, f32, f64, and memory: read u32[n], write u8[2*n], shared u64[1]");
    let (mode, rest) = t.split_once(' ').ok_or_else(bad)?;
    let mode = match mode { "read" => Mode::Read, "write" => Mode::Write, "shared" => Mode::Shared, _ => return Err(bad()) };
    let (e, n) = rest.trim().strip_suffix(']').and_then(|r| r.split_once('[')).ok_or_else(bad)?;
    let element = match e.trim() { "f32" => 4, "f64" => 8, "v128" => 16, "v256" => 32, e => number(e).ok_or_else(bad)?.0 / 8 };
    let bytes = sum(n, names)?.times(element as i128).ok_or("a number is too large")?;
    Ok(Kind::Memory { element, bytes, mode })
}
/// `a <= b`, with <, >=, > and ==
pub fn rule(t: &str, names: &[String]) -> Result<Vec<Sum>, String> {
    for op in ["<=", ">=", "==", "<", ">"] {
        let Some((a, b)) = t.split_once(op) else { continue };
        if b.contains(['<', '>', '=']) { return Err(format!("{t}: one comparison at a time")) }
        let (a, b) = (sum(a, names)?, sum(b, names)?);
        let big = "a number is too large";
        return Ok(match op { "<=" => vec![b.sub(&a).ok_or(big)?], ">=" => vec![a.sub(&b).ok_or(big)?], "<" => vec![b.sub(&a).and_then(|s| s.shift(-1)).ok_or(big)?], ">" => vec![a.sub(&b).and_then(|s| s.shift(-1)).ok_or(big)?], _ => vec![b.sub(&a).ok_or(big)?, a.sub(&b).ok_or(big)?] });
    }
    Err(format!("this is not a comparison: {t}"))
}
/// Numbers, names, products of a number and a name, sums.
pub fn sum(t: &str, names: &[String]) -> Result<Sum, String> {
    let t: String = t.chars().filter(|c| !c.is_whitespace()).collect();
    let mut s = Sum::default();
    let mut rest = &t[..];
    if rest.is_empty() { return Err("a sum is missing".into()) }
    let mut sign = 1;
    if let Some(r) = rest.strip_prefix('-') { sign = -1; rest = r }
    loop {
        let end = rest.find(['+', '-']).unwrap_or(rest.len());
        let mut k = Sum::number(sign);
        for f in rest[..end].split('*') {
            let v = if let Ok(n) = f.parse::<u64>() { Sum::number(n as i128) } else { Sum::name(names.iter().position(|n| n == f).ok_or_else(|| if plain(f) { format!("there is no name {f}") } else if f.is_empty() { "a number or a name is missing in a sum".into() } else { format!("{f} cannot stand in a sum: there are whole numbers up to 18446744073709551615, names, and a number times a name, with + and -") })? as u32) };
            k = if k.is_number() { v.times(k.c) } else if v.is_number() { k.times(v.c) } else { return Err(format!("{}: only sums are possible, not products of names", &rest[..end])) }.ok_or("a number is too large")?;
        }
        s = s.add(&k).ok_or("a number is too large")?;
        if end == rest.len() { return Ok(s) }
        sign = if rest.as_bytes()[end] == b'-' { -1 } else { 1 };
        rest = &rest[end + 1..];
    }
}
/// A sum in names a reader knows.
pub fn show(s: &Sum, name: &dyn Fn(u32) -> String) -> String {
    let mut o = String::new();
    for (x, k) in &s.t { let n = name(*x); o += &match (o.is_empty(), *k) { (true, 1) => n, (true, -1) => format!("-{n}"), (true, k) => format!("{k}*{n}"), (_, 1) => format!(" + {n}"), (_, -1) => format!(" - {n}"), (_, k) if k < 0 => format!(" - {}*{n}", -k), (_, k) => format!(" + {k}*{n}") } }
    if s.c != 0 || o.is_empty() { o += &if o.is_empty() { format!("{}", s.c) } else if s.c < 0 { format!(" - {}", -s.c) } else { format!(" + {}", s.c) } }
    o
}
