//! A tool server for language models: one JSON-RPC message on each line. Speaks the stateless protocol of 28 July 2026 and the
//! ones before it. It reads no files and writes none. Everything that runs has been checked, and gets two seconds on Linux.
//! A model can propose facts for a function that was refused. They are checked like everything else.
use crate::{adopt::{self, Contracts}, contract, elf, graph::{Graph, OPEN}, json::{quote, Json}, native, object};
use canary::{check::*, module::Module};
use std::io::{BufRead, Write};

const ABOUT: &str = "Machine code with contracts, checked before it runs. Use this for fast work on arrays, text and numbers with the functions that are here, and for running machine code that nobody has to trust. functions lists what is here, call runs one, adopt takes new functions with their contracts out of an object file (ELF, x86-64 or ARM64, base64), or one function as its bare machine code in hexadecimal. If adopt refuses, it says at which place in the code what could not be shown; a fact you give there is tried and checked, never believed. graph shows what calls what in space and time.";
struct Server { module: Module, about: Vec<contract::Named>, graph: Graph, clock: i64, fixed: usize }

/// `about`: the contracts somebody wrote down, for names and types a module does not have
pub fn serve(paths: &[&str], about: Vec<contract::Named>) -> Result<(), String> {
    let mut s = Server { module: Module { machine: native::HERE, ..Default::default() }, about, graph: Graph::default(), clock: 0, fixed: 0 };
    for p in if paths.is_empty() { &["std"] } else { paths } {
        let m = crate::open(p)?;
        if cfg!(windows) { m.check_bare() } else { m.check() }.map_err(|e| format!("{p}: {e:?}"))?;
        if m.machine != native::HERE { return Err(format!("{p} is for another kind of processor")) }
        for n in &m.names { s.take(&m, n)? }
    }
    // What the library says of its functions, wherever they come from, and what was given for these modules
    let own = std::mem::replace(&mut s.about, crate::library(&s.module)?);
    s.about.extend(own);
    for n in &s.module.names { crate::said(&s.about, &s.module, n)?; }
    s.fixed = s.module.names.len();
    native::LIMIT.set(2_000_000);
    let (input, mut out) = (std::io::stdin().lock(), std::io::stdout().lock());
    for line in input.lines() {
        let line = line.map_err(|e| e.to_string())?;
        if line.trim().is_empty() { continue }
        if let Some(a) = s.answer(&line) { writeln!(out, "{a}").and_then(|_| out.flush()).map_err(|e| e.to_string())? }
    }
    Ok(())
}
type Tool = (&'static str, &'static str, &'static str, bool);
/// Name, what for, what goes in, and whether it changes anything here
const TOOLS: [Tool; 6] = [
    ("functions", "What is here: name, what it does, its inputs and what it needs. Without `find` all; with it those whose name or description contains it.", r#"{"type":"object","properties":{"find":{"type":"string"}},"additionalProperties":false}"#, false),
    ("show", "Everything about one function: contract, machine code, and what is known at each place a jump goes to.", r#"{"type":"object","properties":{"name":{"type":"string"}},"required":["name"],"additionalProperties":false}"#, false),
    ("call", "Runs a function. Arguments in the order of the contract: numbers (from 2^53 on as texts), memory as a list of numbers, as a text (its bytes) or {\"zero\":N} for N elements that are 0. Fractions can also be \"NaN\", \"Infinity\" and \"-Infinity\". A number that does not fit its type is refused. Memory that is written comes back as aN.", r#"{"type":"object","properties":{"name":{"type":"string"},"arguments":{"type":"array"}},"required":["name","arguments"],"additionalProperties":false}"#, false),
    ("adopt", "Takes functions out of an object file (object, base64), or one function that is given as its machine code alone (code, hexadecimal), as Emperor keeps it. contracts: {\"functions\":[{\"name\":\"sum\",\"in\":[[\"a\",\"read u32[n]\"],[\"n\",\"size\"]],\"out\":\"u64\",\"needs\":[\"n >= 1\"],\"gives\":[\"result >= 0\"],\"facts\":[{\"at\":24,\"fact\":\"r1 <= n\"}]}]}. Memory is read, write or shared; its size is a sum of inputs times numbers. Compile C with -O2 -ffunction-sections -fno-jump-tables -fcf-protection=none -fno-stack-protector -ffreestanding, and with gcc -fno-ipa-ra -fno-ipa-stack-alignment.", r#"{"type":"object","properties":{"object":{"type":"string","description":"an ELF object file, base64"},"code":{"type":"string","description":"instead of object: the machine code of one function, hexadecimal"},"contracts":{"type":"object"}},"required":["contracts"],"additionalProperties":false}"#, true),
    ("drop", "Takes a function that was adopted here out again. What was here at the start stays.", r#"{"type":"object","properties":{"name":{"type":"string"}},"required":["name"],"additionalProperties":false}"#, true),
    ("graph", "What calls what. Every function has a place, a size (bytes of code, bytes of stack, known facts) and a life: the time counts what happened here. at: only what was there then.", r#"{"type":"object","properties":{"at":{"type":"integer"}},"additionalProperties":false}"#, false),
];
impl Server {
    fn take(&mut self, m: &Module, name: &str) -> Result<(), String> {
        let before = self.module.names.len();
        adopt::bring(&mut self.module, m, name).ok_or(format!("there is no function {name}"))?;
        for i in before..self.module.names.len() {
            self.clock += 1;
            let names: Vec<(String, u32)> = self.graph.names.iter().cloned().zip(0..).filter(|x| self.graph.life[x.1 as usize][1] == OPEN).collect();
            let m = &self.module;
            let shared = m.functions[i].contract.inputs.iter().any(|k| matches!(k, Kind::Memory { mode: Mode::Shared, .. }));
            self.graph.add(m, i, self.clock, shared as u32, |n| names.iter().find(|x| x.0 == n).map(|x| x.1));
        }
        Ok(())
    }
    fn answer(&mut self, line: &str) -> Option<String> {
        let say = |id: &str, body: String| Some(format!("{{\"jsonrpc\":\"2.0\",\"id\":{id},{body}}}"));
        let fail = |code: i32, why: &str| format!("\"error\":{{\"code\":{code},\"message\":{}}}", quote(why));
        let Some(j) = Json::read(line) else { return say("null", fail(-32700, "this is not JSON")) };
        let id = j.get("id")?.to_string();
        let Some(method) = j.get("method").and_then(Json::text) else { return say(&id, fail(-32600, "a request has a method")) };
        let none = Json::Object(vec![]);
        let p = j.get("params").unwrap_or(&none);
        let info = format!("{{\"name\":\"canary\",\"version\":\"{}\"}}", env!("CARGO_PKG_VERSION"));
        if let Some(v) = p.get("_meta").and_then(|m| m.get("io.modelcontextprotocol/protocolVersion")).and_then(Json::text) { if v != "2026-07-28" { return say(&id, fail(-32022, "this server speaks 2026-07-28 and, after initialize, the versions before it")) } }
        say(&id, match method {
            "ping" => "\"result\":{}".into(),
            "initialize" => { let v = p.get("protocolVersion").and_then(Json::text).filter(|v| ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"].contains(v)).unwrap_or("2025-11-25"); format!("\"result\":{{\"protocolVersion\":\"{v}\",\"capabilities\":{{\"tools\":{{}}}},\"serverInfo\":{info},\"instructions\":{}}}", quote(ABOUT)) }
            "server/discover" => format!("\"result\":{{\"resultType\":\"complete\",\"supportedVersions\":[\"2026-07-28\"],\"capabilities\":{{\"tools\":{{}}}},\"ttlMs\":0,\"cacheScope\":\"private\",\"_meta\":{{\"io.modelcontextprotocol/serverInfo\":{info}}},\"instructions\":{}}}", quote(ABOUT)),
            "tools/list" => format!("\"result\":{{\"resultType\":\"complete\",\"ttlMs\":0,\"cacheScope\":\"private\",\"tools\":[{}]}}", TOOLS.iter().map(|t| format!("{{\"name\":\"{}\",\"description\":{},\"inputSchema\":{},\"annotations\":{{\"readOnlyHint\":{},\"openWorldHint\":false}}}}", t.0, quote(t.1), t.2, !t.3)).collect::<Vec<_>>().join(",")),
            "tools/call" => {
                let Some(t) = p.get("name").and_then(Json::text).and_then(|n| TOOLS.iter().find(|t| t.0 == n)) else { return say(&id, fail(-32602, "there is no such tool")) };
                let a = p.get("arguments").unwrap_or(&none);
                let (text, bad) = match self.tool(t.0, a) { Ok(t) => (t, false), Err(e) => (format!("{{\"error\":{}}}", quote(&e)), true) };
                // A message is one line. Line breaks stand only between values here, never in a text.
                let object = if text.starts_with('{') { format!(",\"structuredContent\":{}", text.replace('\n', " ")) } else { String::new() };
                format!("\"result\":{{\"resultType\":\"complete\",\"content\":[{{\"type\":\"text\",\"text\":{}}}]{object},\"isError\":{bad}}}", quote(&text))
            }
            _ => fail(-32601, "there is no such method"),
        })
    }
    fn tool(&mut self, tool: &str, a: &Json) -> Result<String, String> {
        let schema = Json::read(TOOLS.iter().find(|t| t.0 == tool).unwrap().2).unwrap();
        let Json::Object(given) = a else { return Err("arguments are an object".into()) };
        let known = schema.get("properties").unwrap();
        for (k, _) in given { if known.get(k).is_none() { return Err(format!("{tool} has no argument {k}")) } }
        let text = |k: &str| a.get(k).and_then(Json::text).ok_or(format!("{k} is missing or not a text"));
        match tool {
            "functions" => {
                let find = a.get("find").and_then(Json::text).unwrap_or("").to_lowercase();
                let list: Vec<String> = self.module.names.iter().filter_map(|n| {
                    let Some(c) = self.about.iter().rev().find(|c| c.name == *n) else { return if n.to_lowercase().contains(&find) { Some(format!("{{\"name\":{}}}", quote(n))) } else { None } };
                    if !n.to_lowercase().contains(&find) && !c.about.to_lowercase().contains(&find) { return None }
                    let q = |l: &[String]| l.iter().map(|s| quote(s)).collect::<Vec<_>>().join(",");
                    Some(format!("{{\"name\":{},\"about\":{},\"in\":[{}],\"out\":{},\"needs\":[{}],\"gives\":[{}]}}", quote(n), quote(&c.about), c.types.iter().zip(&c.names).map(|(t, n)| format!("[{},{}]", quote(n), quote(t))).collect::<Vec<_>>().join(","), quote(&c.out), q(&c.needs), q(&c.gives)))
                }).collect();
                Ok(format!("{{\"functions\":[\n{}\n]}}", list.join(",\n")))
            }
            "show" => crate::show(&self.module, Some(text("name")?)),
            "call" => {
                let n = text("name")?;
                let (out, open) = crate::call(&self.module, n, &a.get("arguments").ok_or("arguments are missing")?.to_string(), crate::said(&self.about, &self.module, n)?).map_err(|e| e.1)?;
                Ok(match open { Some(o) => format!("{}{}\"note\":{}}}", &out[..out.len() - 1], if out == "{}" { "" } else { "," }, quote(&o)), None => out })
            }
            "adopt" => {
                let c = Contracts::read(&a.get("contracts").ok_or("contracts are missing")?.to_string())?;
                if c.list.is_empty() { return Err("the contracts name no function".into()) }
                let object = match (a.get("object"), a.get("code")) {
                    (Some(_), None) => base64(text("object")?).ok_or("object is not base64")?,
                    (None, Some(_)) => {
                        let [n] = &c.list[..] else { return Err("machine code alone is one function, with one contract".into()) };
                        object::bare(native::HERE, &n.name, &n.contract, hexadecimal(text("code")?).ok_or("code is not hexadecimal")?)?
                    }
                    _ => return Err("either object or code is needed".into()),
                };
                if let Some(n) = c.list.iter().find(|n| self.module.names.contains(&n.name)) { return Err(format!("{} is here already; drop it first or choose another name", n.name)) }
                if c.given.iter().any(|g| *g) { return Err("a function cannot be given from outside here".into()) }
                if c.list.first().and_then(|n| elf::take(&object, &n.name).ok()).is_some_and(|t| t.machine != native::HERE) { return Err("this object file is for another kind of processor".into()) }
                let r = adopt::adopt(&[object], &c, native::HERE, std::slice::from_ref(&self.module), 1_000_000, &|_, _| {})?;
                r.module.check().map_err(|e| format!("{e:?}"))?;
                for n in &c.list { if r.module.names.contains(&n.name) { self.take(&r.module, &n.name)?; self.about.push(n.clone()) } }
                Ok(format!("{{\"reports\":[{}]}}", r.reports.iter().map(|x| crate::report_json(x, &r.module)).collect::<Vec<_>>().join(",")))
            }
            "drop" => {
                let n = text("name")?;
                let i = self.module.names.iter().position(|x| x == n).ok_or(format!("there is no function {n}"))?;
                if i < self.fixed { return Err(format!("{n} was here at the start and stays")) }
                if let Some(k) = self.module.functions.iter().position(|f| f.body.as_ref().is_some_and(|b| b.calls.iter().any(|c| c.1 == i))) { return Err(format!("{} calls it", self.module.names[k])) }
                self.module.names.remove(i); self.module.functions.remove(i); self.module.proofs.remove(i);
                for f in &mut self.module.functions { if let Some(b) = &mut f.body { for c in &mut b.calls { if c.1 > i { c.1 -= 1 } } } }
                self.clock += 1;
                if let Some(k) = (0..self.graph.names.len()).rev().find(|k| self.graph.names[*k] == n) { self.graph.life[k][1] = self.clock }
                Ok(format!("{{\"dropped\":{},\"time\":{}}}", quote(n), self.clock))
            }
            _ => { self.graph.show(a.get("at").and_then(Json::whole)) }
        }
    }
}
fn hexadecimal(t: &str) -> Option<Vec<u8>> {
    let t: Vec<u8> = t.bytes().filter(|c| !c.is_ascii_whitespace()).collect();
    if t.is_empty() || t.len() % 2 != 0 { return None }
    t.chunks(2).map(|p| Some((p[0] as char).to_digit(16)? as u8 * 16 + (p[1] as char).to_digit(16)? as u8)).collect()
}
fn base64(t: &str) -> Option<Vec<u8>> {
    let mut out = vec![];
    let (mut v, mut k) = (0u32, 0);
    for c in t.bytes() {
        let d = match c { b'A'..=b'Z' => c - b'A', b'a'..=b'z' => c - b'a' + 26, b'0'..=b'9' => c - b'0' + 52, b'+' => 62, b'/' => 63, b'=' | b'\n' | b'\r' => continue, _ => return None };
        v = v << 6 | d as u32;
        k += 6;
        if k >= 8 { k -= 8; out.push((v >> k) as u8) }
    }
    Some(out)
}
