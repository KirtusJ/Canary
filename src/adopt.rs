//! From an object file and contracts to a module: takes the functions, orders them so that each comes after those it calls,
//! brings in what is called from other modules, and lets the scout explain each one.
use crate::{contract::{self, Named}, elf, json::Json, lp, scout::{self, Hint, Scout}};
use canary::{check::*, module::*, sum::Sum};

/// What compilers call on their own, and what does it here.
pub const OWN: [(&str, &str); 6] = [("memcpy", "canary_move"), ("memmove", "canary_move"), ("memset", "canary_set"), ("memcmp", "canary_compare"), ("bcmp", "canary_compare"), ("__memcpy_chk", "canary_move")];

#[derive(Default)]
pub struct Contracts { pub list: Vec<Named>, pub given: Vec<bool>, /** Nothing is wrong if the object files do not have it */ pub optional: Vec<bool>, /** Refused if it cannot be shown to end */ pub ends: Vec<bool>, pub hints: Vec<Vec<Hint>> }
impl Contracts {
    pub fn read(text: &str) -> Result<Contracts, String> {
        let j = Json::read(text).ok_or_else(|| format!("the contracts are not JSON: {}", crate::json::trouble(text)))?;
        let l = j.get("functions").and_then(Json::list).ok_or("contracts are an object with a list \"functions\"")?;
        contract::words(&j, &["functions", "about"])?;
        let mut c = Contracts { list: vec![], given: vec![], optional: vec![], ends: vec![], hints: vec![] };
        for f in l {
            let n = contract::read(f)?;
            if c.list.iter().any(|m| m.name == n.name) { return Err(format!("two contracts for {}", n.name)) }
            if empty(&n.contract) { return Err(format!("{}: no input can keep this contract: what it needs contradicts itself, or a length would be below 0", n.name)) }
            c.given.push(matches!(f.get("given"), Some(Json::Bool(true))));
            c.optional.push(matches!(f.get("optional"), Some(Json::Bool(true))));
            c.ends.push(matches!(f.get("ends"), Some(Json::Bool(true))));
            if !matches!(f.get("facts"), None | Some(Json::Null | Json::List(_))) { return Err(format!("{}: facts is a list", n.name)) }
            c.hints.push(f.get("facts").and_then(Json::list).unwrap_or(&[]).iter().map(|h| hint(h, &n)).collect::<Result<_, _>>()?);
            c.list.push(n);
        }
        Ok(c)
    }
}
/// `{"at": 64, "fact": "r1 + 4*n - r2 >= 0"}`: registers are r0 to r31, the rest are names of the contract.
fn hint(h: &Json, n: &Named) -> Result<Hint, String> {
    let bad = || format!("{}: a fact is {{\"at\": place in the code, \"fact\": \"r1 + 4*n >= r2\"}}", n.name);
    contract::words(h, &["at", "fact"]).map_err(|e| format!("{}: in facts, {e}", n.name))?;
    // Refusals give places in hexadecimal, so facts take them that way too: "at": "0x1c"
    let at = h.get("at").and_then(|a| a.whole().or_else(|| i64::from_str_radix(a.text()?.strip_prefix("0x")?, 16).ok())).filter(|a| *a >= 0).ok_or_else(bad)? as usize;
    let count = n.contract.inputs.len() + n.contract.free as usize;
    let mut names: Vec<String> = n.names[..count].to_vec();
    names.extend((0..32).map(|r| format!("r{r}")));
    let s = contract::rule(h.get("fact").and_then(Json::text).ok_or_else(bad)?, &names).map_err(|e| format!("{}: in facts, {e}", n.name))?.remove(0);
    let (a, b): (Vec<&(u32, i128)>, Vec<&(u32, i128)>) = s.t.iter().partition(|t| (t.0 as usize) < count);
    if a.iter().any(|t: &&(u32, i128)| matches!(n.contract.inputs.get(t.0 as usize), Some(k) if !matches!(k, Kind::Number(..)))) { return Err(format!("{}: facts are about numbers, not about addresses", n.name)) }
    Ok(Hint { at, regs: b.iter().map(|t| ((t.0 as usize - count) as Reg, t.1)).collect(), names: a.iter().map(|t| (t.0, t.1)).collect(), c: s.c })
}

/// Is there no input at all that keeps this contract? Then everything would be true of the function, and nothing worth knowing.
/// This finds what sums can show. It is a service to the writer and no part of what is checked.
fn empty(c: &Contract) -> bool {
    let mut f = c.needs.clone();
    for (i, k) in c.inputs.iter().enumerate() {
        let x = Sum::name(i as u32);
        let mut between = |low: i128, high: i128| f.extend([x.shift(-low), Sum::number(high).sub(&x)].into_iter().flatten());
        match k { Kind::Number(w, true) => between(-(1i128 << (w - 1)), (1i128 << (w - 1)) - 1), Kind::Number(w, false) => between(0, (1i128 << w) - 1), Kind::Memory { bytes, .. } => f.push(bytes.clone()), _ => {} }
    }
    lp::reason(&f, &Sum::number(-1)).is_some()
}

pub struct Report { /** Which of the object files */ pub object: usize, pub name: String, pub refusal: Option<String>, /** Where, and what is missing, in the names of the contract and of registers */ pub at: usize, pub kind: String, pub work: u64, pub time: std::time::Duration }
thread_local! { static SPENT: std::cell::Cell<u64> = const { std::cell::Cell::new(0) }; }
pub struct Adopted { pub module: Module, pub reports: Vec<Report> }

/// Copies a function and everything it calls out of another module, unless it is there already. Gives its place.
/// A chain of calls can be as long as the file, so this must not call itself.
pub fn bring(to: &mut Module, from: &Module, name: &str) -> Option<usize> {
    let there: std::collections::HashMap<String, usize> = to.names.iter().cloned().zip(0..).collect();
    if let Some(i) = there.get(name) { return Some(*i) }
    let k = from.names.iter().position(|n| n == name)?;
    // Whoever is called stands before the caller. So one look backwards finds all that are needed.
    let mut place: Vec<Option<usize>> = from.names[..k].iter().map(|n| there.get(n).copied()).collect();
    let mut needed = vec![false; k + 1];
    needed[k] = true;
    for i in (0..=k).rev() {
        if !needed[i] || i < k && place[i].is_some() { continue }
        for c in from.functions[i].body.iter().flat_map(|b| &b.calls) { if c.1 >= i { return None } needed[c.1] = true }
    }
    place.push(None);
    for i in 0..=k {
        if !needed[i] || place[i].is_some() { continue }
        let mut f = from.functions[i].clone();
        if let Some(b) = &mut f.body { for c in &mut b.calls { c.1 = place[c.1]? } }
        place[i] = Some(to.names.len());
        to.names.push(from.names[i].clone());
        to.functions.push(f);
        to.proofs.push(from.proofs[i].clone());
    }
    place[k]
}

/// `with`: modules other functions may be taken from.
/// Of several object files the first one counts from which a function is accepted that always ends, or else the first that is accepted.
pub fn adopt(objects: &[Vec<u8>], c: &Contracts, number: u8, with: &[Module], limit: u64, tell: &dyn Fn(&Report, &Module)) -> Result<Adopted, String> {
    let m = machine(number).ok_or("no such machine")?;
    let mut out = Adopted { module: Module { machine: number, ..Default::default() }, reports: vec![] };
    let mut state = vec![0u8; c.list.len()];
    for i in 0..c.list.len() { one(i, objects, c, m, with, limit, &mut state, &mut out, tell); }
    Ok(out)
}
#[allow(clippy::too_many_arguments)]
fn one(i: usize, objects: &[Vec<u8>], c: &Contracts, m: &'static Machine, with: &[Module], limit: u64, state: &mut [u8], out: &mut Adopted, tell: &dyn Fn(&Report, &Module)) -> Option<usize> {
    let n = &c.list[i];
    let place = |o: &Adopted| o.module.names.iter().position(|x| *x == n.name);
    match state[i] { 2 => return place(out), 1 => return None, _ => state[i] = 1 }
    let start = std::time::Instant::now();
    lp::WORK.set(0);
    let say = |out: &mut Adopted, object: usize, at: usize, kind: &str, r: Option<String>| { out.reports.push(Report { object, name: n.name.clone(), refusal: r, at, kind: kind.into(), work: lp::WORK.get() + SPENT.replace(0), time: start.elapsed() }); tell(out.reports.last().unwrap(), &out.module) };
    // Each function on the way down takes room on the stack of this program. An endless chain must not end it.
    if state.iter().filter(|s| **s == 1).count() > 1000 { state[i] = 2; say(out, 0, 0, "Call", Some("more than 1000 functions call one another in a row".into())); return None }
    let put = |out: &mut Adopted, f: Function, p: Vec<u8>| { out.module.names.push(n.name.clone()); out.module.functions.push(f); out.module.proofs.push(p) };
    if c.given[i] {
        put(out, Function { contract: n.contract.clone(), body: None }, vec![]);
        state[i] = 2;
        return Some(out.module.names.len() - 1);
    }
    let mut first: Option<(usize, usize, String, String)> = None;
    let mut no = |object: usize, at: usize, kind: &str, why: String| if first.is_none() || kind != "Object" && first.as_ref().is_some_and(|f| f.2 == "Object") { first = Some((object, at, kind.into(), why)) };
    let mut second: Option<(usize, scout::Found)> = None;
    'object: for (o, object) in objects.iter().enumerate() {
        let t = match elf::take(object, &n.name) { Ok(t) => t, Err(e) => { no(o, 0, "Object", e); continue } };
        if t.machine != out.module.machine { no(o, 0, "Object", "the object file is for another kind of processor".into()); continue }
        let mut calls = vec![];
        for (at, name) in &t.calls {
            let own = c.list.iter().position(|x| x.name == *name);
            let found = match own {
                Some(k) => one(k, objects, c, m, with, limit, state, out, tell),
                None => { let name = OWN.iter().find(|o| o.0 == name).map_or(name.as_str(), |o| o.1); if let Some(k) = c.list.iter().position(|x| x.name == name) { one(k, objects, c, m, with, limit, state, out, tell) } else { with.iter().find_map(|w| bring(&mut out.module, w, name)) } }
            };
            let Some(k) = found else {
                let why = if own.is_some_and(|k| state[k] == 1) { format!("it calls {name}, which calls it again. Nothing may call itself: the stack would have no limit") } else if own.is_some() { format!("it calls {name}, which was refused") } else { format!("it calls {name}, which has no contract. Give one, or a module that contains it") };
                no(o, *at, "Call", why);
                continue 'object
            };
            calls.push((*at, k));
        }
        let mut all = out.module.functions.clone();
        all.push(Function { contract: n.contract.clone(), body: Some(Body { code: t.code, data: t.data, calls, ..Default::default() }) });
        let mut s = Scout::new(m, &all, all.len() - 1, c.hints[i].clone());
        s.limit = limit;
        let found = s.run();
        SPENT.set(SPENT.get() + s.spent);
        match found {
            Ok(f) if f.body.ends => { second = Some((o, f)); break }
            Ok(_) if c.ends[i] => no(o, 0, "End", "nobody could show that it always ends".into()),
            Ok(f) => if second.is_none() { second = Some((o, f)) },
            Err(e) => {
                let place = |l: &[usize]| l.iter().map(|a| format!("{a:#x}")).collect::<Vec<_>>().join(", ");
                let idle: Vec<usize> = c.hints[i].iter().map(|h| h.at).filter(|a| !s.landings().contains(a)).collect();
                let more = if idle.is_empty() { String::new() } else { format!(". The fact at {} was not used: facts are for places where a jump arrives, and here that is {}", place(&idle), if s.landings().is_empty() { "none".into() } else { place(s.landings()) }) };
                no(o, e.at, &format!("{:?}", e.why), explain(&e, m, n, s.round != (0, 0)) + &more)
            }
        }
    }
    state[i] = 2;
    if let Some((o, f)) = second {
        put(out, Function { contract: n.contract.clone(), body: Some(f.body) }, f.proof);
        say(out, o, 0, "", None);
        return Some(out.module.names.len() - 1);
    }
    let (o, at, kind, why) = first.unwrap_or_default();
    if c.optional[i] && kind == "Object" { return None }
    say(out, o, at, &kind, Some(why));
    None
}
/// The names of a function's own numbers, as the checker counts them.
pub fn names(m: &Machine, n: &Named, round: bool) -> Vec<String> {
    let mut v = vec!["the stack pointer".to_string(), "the data".into()];
    v.extend(m.kept.iter().map(|r| format!("the first {}", register(m, *r))));
    if round { v.push("the rounded stack pointer".into()) }
    let count = n.contract.inputs.len();
    for (k, x) in n.contract.inputs.iter().zip(&n.names) { match k { Kind::Fraction(_) => {} Kind::Number(w, _) if *w < 64 => { v.push(x.clone()); v.push(format!("({x} >> {w})")) } _ => v.push(x.clone()) } }
    v.extend(n.names[count..count + n.contract.free as usize].iter().cloned());
    v
}
pub fn register(m: &Machine, r: Reg) -> String {
    if m.pushed == 8 { ["rax", "rcx", "rdx", "rbx", "rsp", "rbp", "rsi", "rdi", "r8", "r9", "r10", "r11", "r12", "r13", "r14", "r15"].get(r as usize).map_or(format!("t{r}"), |s| s.to_string()) } else if r == 31 { "sp".into() } else { format!("x{r}") }
}
pub fn explain(e: &Refusal, m: &Machine, n: &Named, round: bool) -> String {
    let v = names(m, n, round);
    let goal = e.goal.as_ref().map(|g: &Sum| contract::show(g, &|x| v.get(x as usize).cloned().unwrap_or(format!("v{x}"))));
    match e.why {
        Why::Instruction => "this instruction is not one Canary knows".into(),
        Why::Leaves => "a jump leaves the function".into(),
        // Without a name in it, nothing the caller could promise would help as it stands.
        Why::NotShown => match &e.goal {
            Some(g) if g.is_number() && g.c < -(1 << 62) => "a number may go below 0 or above its largest value here and wrap around. A condition may be missing, such as \"needs\": [\"n >= 1\"]".into(),
            Some(g) if g.is_number() && g.c < 0 => format!("nobody could show that {} >= 0: as far as is known, this goes {} beyond what is allowed whenever it is reached", g.c, -g.c),
            _ => format!("nobody could show that {} >= 0", goal.unwrap_or_default()),
        },
        Why::Memory => "the address is in none of the memory the contract gives".into(),
        Why::Permission => "memory is used in a way the contract does not allow: written though it may only be read, or shared and not".into(),
        Why::Aligned => "an address may not be aligned as this instruction needs it".into(),
        Why::Stack => "the stack is used in a way that is not clear, or outside the function's own part".into(),
        Why::Kept => "a register that belongs to the caller is not given back".into(),
        Why::Divisor => "a divisor may be 0, or a quotient too large".into(),
        Why::Output => "the result is not known well enough for what the contract gives".into(),
        Why::Arrival => "the scout found no description that fits every way to a landing".into(),
        Why::NotEnding => "it calls a function that may never end".into(),
        Why::Contract => format!("the contract does not fit the machine: at most {} whole numbers and addresses and 8 fractions go in, and only an address can be given back by its name", m.inputs.len()),
        Why::CallUnknown => "it calls something the object file has no name for, such as a static function in the same section. `-ffunction-sections` keeps functions apart".into(),
        w => format!("{w:?}"),
    }
}
