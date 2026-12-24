//! JSON, as much of it as contracts and tool servers need. Objects keep their order.
#[derive(Clone, PartialEq, Debug)]
pub enum Json { Null, Bool(bool), Number(f64), Text(String), List(Vec<Json>), Object(Vec<(String, Json)>) }
use Json::*;
impl Json {
    pub fn read(s: &str) -> Option<Json> { let b = s.as_bytes(); let mut at = 0; let v = value(b, &mut at, 0)?; skip(b, &mut at); if at == b.len() { Some(v) } else { None } }
    pub fn get(&self, k: &str) -> Option<&Json> { if let Object(o) = self { o.iter().find(|e| e.0 == k).map(|e| &e.1) } else { None } }
    pub fn text(&self) -> Option<&str> { if let Text(t) = self { Some(t) } else { None } }
    pub fn list(&self) -> Option<&[Json]> { if let List(l) = self { Some(l) } else { None } }
    pub fn whole(&self) -> Option<i64> { if let Number(n) = self { if n.fract() == 0.0 && n.abs() < 9e15 { return Some(*n as i64) } } None }
}
/// Where a text stops being JSON, for somebody who has to repair it.
pub fn trouble(s: &str) -> String {
    let b = s.as_bytes();
    let mut at = 0;
    let whole = value(b, &mut at, 0).is_some();
    if whole { skip(b, &mut at) }
    let at = (0..=at.min(b.len())).rev().find(|a| s.is_char_boundary(*a)).unwrap_or(0);
    let line = s[..at].matches('\n').count() + 1;
    let column = s[..at].chars().rev().take_while(|c| *c != '\n').count() + 1;
    let number = s[..at].rsplit(|c: char| !(c.is_ascii_digit() || "+-.eE".contains(c))).next().unwrap_or("");
    let what = if number.parse().is_ok_and(f64::is_infinite) { "this number is too large. \"Infinity\" is written as a text".into() } else { match s[at..].chars().next() { None => "it ends too early".to_string(), Some(_) if whole => "something follows after the end".into(), Some('}' | ']') if s[..at].trim_end().ends_with(',') => "there is a comma before the end of a list".into(), Some('/' | '#') => "JSON has no comments. \"about\" is for readers".into(), Some(':') if s[..at].trim_end().ends_with('"') => "this word stands here twice, or it stands in a list [...] where only values can stand".into(), Some(',' | '}' | ']') if s[..at].trim_end().ends_with('"') => "a value is missing".into(), Some(c) => format!("{c:?} is not expected here") } };
    format!("line {line}, column {column}: {what}")
}
fn skip(b: &[u8], at: &mut usize) { while matches!(b.get(*at), Some(b' ' | b'\n' | b'\r' | b'\t')) { *at += 1 } }
fn value(b: &[u8], at: &mut usize, deep: u32) -> Option<Json> {
    if deep > 64 { return None }
    skip(b, at);
    let word = |at: &mut usize, w: &[u8], v: Json| if b[*at..].starts_with(w) { *at += w.len(); Some(v) } else { None };
    match *b.get(*at)? {
        b'n' => word(at, b"null", Null),
        b't' => word(at, b"true", Bool(true)),
        b'f' => word(at, b"false", Bool(false)),
        b'"' => text(b, at).map(Text),
        c @ (b'[' | b'{') => {
            *at += 1;
            let (mut l, mut o) = (vec![], vec![]);
            let close = c + 2;
            skip(b, at);
            if b.get(*at) == Some(&close) { *at += 1; return Some(if c == b'[' { List(l) } else { Object(o) }) }
            loop {
                skip(b, at);
                if c == b'{' {
                    let k = text(b, at)?;
                    skip(b, at);
                    if b.get(*at) != Some(&b':') || o.iter().any(|e: &(String, Json)| e.0 == k) { return None }
                    *at += 1;
                    o.push((k, value(b, at, deep + 1)?));
                } else { l.push(value(b, at, deep + 1)?) }
                skip(b, at);
                match b.get(*at) { Some(b',') => *at += 1, Some(x) if *x == close => { *at += 1; return Some(if c == b'[' { List(l) } else { Object(o) }) } _ => return None }
            }
        }
        _ => {
            let from = *at;
            while matches!(b.get(*at), Some(b'0'..=b'9' | b'-' | b'+' | b'.' | b'e' | b'E')) { *at += 1 }
            let s = std::str::from_utf8(&b[from..*at]).ok()?;
            let d = s.strip_prefix('-').unwrap_or(s).as_bytes();
            if !d.first()?.is_ascii_digit() || d.len() > 1 && d[0] == b'0' && d[1].is_ascii_digit() || s.ends_with('.') || s.contains(".e") { return None }
            s.parse().ok().filter(|n: &f64| n.is_finite()).map(Number)
        }
    }
}
fn text(b: &[u8], at: &mut usize) -> Option<String> {
    if b.get(*at) != Some(&b'"') { return None }
    *at += 1;
    let mut out = vec![];
    loop {
        let c = *b.get(*at)?;
        *at += 1;
        match c {
            b'"' => return String::from_utf8(out).ok(),
            0..=31 => return None,
            b'\\' => {
                let e = *b.get(*at)?;
                *at += 1;
                match e {
                    b'n' => out.push(b'\n'), b't' => out.push(b'\t'), b'r' => out.push(b'\r'), b'b' => out.push(8), b'f' => out.push(12),
                    b'"' | b'\\' | b'/' => out.push(e),
                    b'u' => {
                        let mut four = || { let v = u32::from_str_radix(std::str::from_utf8(b.get(*at..*at + 4)?).ok()?, 16).ok()?; *at += 4; Some(v) };
                        let mut v = four()?;
                        if (0xd800..0xdc00).contains(&v) { if b.get(*at..*at + 2) != Some(b"\\u") { return None } *at += 2; let mut four = || { let v = u32::from_str_radix(std::str::from_utf8(b.get(*at..*at + 4)?).ok()?, 16).ok()?; *at += 4; Some(v) }; let l = four()?; if !(0xdc00..0xe000).contains(&l) { return None } v = 0x10000 + ((v - 0xd800) << 10) + (l - 0xdc00) }
                        let mut t = [0; 4];
                        out.extend(char::from_u32(v)?.encode_utf8(&mut t).as_bytes());
                    }
                    _ => return None,
                }
            }
            c => out.push(c),
        }
    }
}
pub fn quote(s: &str) -> String {
    let mut o = String::from("\"");
    for c in s.chars() { match c { '"' => o += "\\\"", '\\' => o += "\\\\", '\n' => o += "\\n", '\r' => o += "\\r", '\t' => o += "\\t", c if c < ' ' => o += &format!("\\u{:04x}", c as u32), c => o.push(c) } }
    o + "\""
}
impl std::fmt::Display for Json {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        match self {
            Null => f.write_str("null"), Bool(b) => write!(f, "{b}"), Number(n) => write!(f, "{n}"), Text(t) => f.write_str(&quote(t)),
            List(l) => { f.write_str("[")?; for (i, v) in l.iter().enumerate() { if i > 0 { f.write_str(",")? } write!(f, "{v}")? } f.write_str("]") }
            Object(o) => { f.write_str("{")?; for (i, (k, v)) in o.iter().enumerate() { if i > 0 { f.write_str(",")? } write!(f, "{}:{v}", quote(k))? } f.write_str("}") }
        }
    }
}
