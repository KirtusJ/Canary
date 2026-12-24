//! Object files of compilers and assemblers: takes functions out of them, and puts checked ones into new ones.
use std::collections::BTreeMap;

pub struct Taken { /** 1: x86-64, 2: ARM64 */ pub machine: u8, pub code: Vec<u8>, pub data: Vec<u8>, /** Places of calls and the names called */ pub calls: Vec<(usize, String)> }
fn n(b: &[u8], at: usize, k: usize) -> Option<u64> { Some(b.get(at..at + k)?.iter().rev().fold(0, |v, x| v << 8 | *x as u64)) }
struct Section<'a> { name: String, kind: u64, flags: u64, body: &'a [u8], link: usize, info: usize, align: u64 }
fn text(b: &[u8], at: usize) -> Option<String> { let e = b.get(at..)?.iter().position(|c| *c == 0)?; String::from_utf8(b[at..at + e].to_vec()).ok() }

/// The function of this name from an ELF object for x86-64 or ARM64.
pub fn take(file: &[u8], name: &str) -> Result<Taken, String> { take_(file, name).unwrap_or_else(|| Err(format!("this is not an object file that can be read{}", kind(file)))) }
/// What it seems to be instead
fn kind(b: &[u8]) -> &'static str {
    match b {
        [0x7f, b'E', b'L', b'F', 1, ..] => ": it is for 32 bits",
        [0x7f, b'E', b'L', b'F', _, 1, ..] if n(b, 16, 2) != Some(1) => ": it is a finished program or library. `gcc -c` makes an object file",
        [0x7f, b'E', b'L', b'F', ..] => ": it is ELF, but damaged or not for x86-64 or ARM64",
        [0xcf, 0xfa, 0xed, 0xfe, ..] => ": it is for macOS. ELF is needed; `clang --target=aarch64-linux-gnu -c` makes it",
        [0x64, 0x86, ..] | [0x64, 0xaa, ..] => ": it is for Windows. ELF is needed; `clang --target=x86_64-linux-gnu -c` makes it",
        _ if b.starts_with(b"!<arch>") => ": it is an archive. `ar x` takes the object files out",
        _ => ". ELF for x86-64 or ARM64 is needed, as `gcc -c` makes it on Linux. The machine code of one function alone is called NAME.bin",
    }
}
fn take_(b: &[u8], name: &str) -> Option<Result<Taken, String>> {
    if b.get(..6)? != b"\x7fELF\x02\x01" || n(b, 16, 2)? != 1 { return None }
    let machine = n(b, 18, 2)?;
    if !matches!(machine, 62 | 183) { return None }
    let (at, count, names) = (n(b, 40, 8)? as usize, n(b, 60, 2)? as usize, n(b, 62, 2)? as usize);
    let head = |i: usize, o: usize, k: usize| n(b, at + 64 * i + o, k);
    let strings = head(names, 24, 8)? as usize;
    let mut s = vec![];
    for i in 0..count {
        let kind = head(i, 4, 4)?;
        let (o, z) = (head(i, 24, 8)? as usize, head(i, 32, 8)? as usize);
        s.push(Section { name: text(b, strings + head(i, 0, 4)? as usize)?, kind, flags: head(i, 8, 8)?, body: if kind == 8 { &[] } else { b.get(o..o.checked_add(z)?)? }, link: head(i, 40, 4)? as usize, info: head(i, 44, 4)? as usize, align: head(i, 48, 8)? });
    }
    let table = s.iter().find(|s| s.kind == 2)?;
    let words = s.get(table.link)?.body;
    // name, value, size, section, kind
    let symbols: Vec<(String, usize, usize, usize, u8)> = (0..table.body.len() / 24).map(|i| { let t = &table.body[24 * i..]; Some((text(words, n(t, 0, 4)? as usize)?, n(t, 8, 8)? as usize, n(t, 16, 8)? as usize, n(t, 6, 2)? as usize, t[4] & 15)) }).collect::<Option<_>>()?;
    let Some(f) = symbols.iter().find(|y| y.0 == name && y.4 == 2 && y.3 > 0) else { return Some(Err(format!("there is no function {name} in the object file{}", symbols.iter().find(|y| y.4 == 2 && y.3 > 0 && y.0.starts_with("_Z") && y.0.contains(name)).map_or(String::new(), |y| format!(". There is {}, a name of C++: declare it extern \"C\"", y.0))))) };
    let mut code = s.get(f.3)?.body.get(f.1..f.1 + f.2)?.to_vec();
    let mut data: Vec<u8> = vec![];
    let mut placed: BTreeMap<usize, usize> = BTreeMap::new();
    let mut calls = vec![];
    let start = code.len().div_ceil(64) * 64;
    for r in s.iter().filter(|r| r.kind == 4 && r.info == f.3) {
        for e in r.body.chunks_exact(24) {
            let (o, k, add) = (n(e, 0, 8)? as usize, n(e, 8, 8)?, n(e, 16, 8)? as i64);
            if o < f.1 || o >= f.1 + f.2 { continue }
            let o = o - f.1;
            let kind = k as u32;
            let mut y = symbols.get((k >> 32) as usize)?;
            let mut add = add;
            // A place in a section of code: the function that starts there
            if y.4 == 3 && s.get(y.3)?.flags & 4 != 0 {
                let skip = if machine == 62 { 4 } else { 0 };
                if let Some(f) = symbols.iter().find(|q| q.3 == y.3 && q.4 == 2 && q.1 as i64 == y.1 as i64 + add + skip) { y = f; add = -skip }
            }
            // Another function, or this one
            if y.3 == 0 || y.4 == 2 {
                let call = match (machine, kind) { (62, 2 | 4) if o > 0 && matches!(code[o - 1], 0xe8 | 0xe9) && (o < 2 || code[o - 1] == 0xe8 || code[o - 2] != 0x0f) && add == -4 => o - 1, (183, 282 | 283) => o, _ => return Some(Err(format!("{name} uses {} in a way that is not a call", y.0))) };
                calls.push((call, y.0.clone()));
                continue;
            }
            let t = s.get(y.3)?;
            if t.flags & 1 != 0 || t.kind == 8 { return Some(Err(format!("{name} uses memory of its own that can change ({}). A function gets its memory from its contract", t.name))) }
            if t.flags & 4 != 0 { return Some(Err(format!("{name} takes the address of code"))) }
            if s.iter().any(|q| q.kind == 4 && q.info == y.3 && !q.body.is_empty()) { return Some(Err(format!("{name} uses a table of addresses ({}). Compile with -fno-jump-tables", t.name))) }
            if t.align > 64 { return Some(Err("data is aligned to more than 64 bytes".into())) }
            let base = *placed.entry(y.3).or_insert_with(|| { while data.len() as u64 % t.align.max(1) != 0 { data.push(0) } let p = data.len(); data.extend(t.body); p });
            let to = (start + base + y.1) as i64 + add;
            match (machine, kind) {
                (62, 2 | 4) => { let d = (to - o as i64) as i32; code.get_mut(o..o + 4)?.copy_from_slice(&d.to_le_bytes()) }
                // ADRP finds a page. Here the pages are counted from the start of the data, and ADR finds them wherever the code is.
                (183, 273 | 274 | 275) => {
                    let to = if kind == 275 { start as i64 + (to - start as i64 & !4095) } else { to };
                    let (w, d) = (n(&code, o, 4)? as u32, (to - o as i64) as u32);
                    let w = if kind == 273 { w & !(0x7ffff << 5) | (d >> 2 & 0x7ffff) << 5 } else { 0x1000_0000 | w & 31 | (d & 3) << 29 | (d >> 2 & 0x7ffff) << 5 };
                    code[o..o + 4].copy_from_slice(&w.to_le_bytes())
                }
                (183, 277 | 278 | 284 | 285 | 286 | 299) => {
                    let (scale, low) = (match kind { 284 => 1, 285 => 2, 286 => 3, 299 => 4, _ => 0 }, (to - start as i64 & 4095) as u32);
                    if low & ((1 << scale) - 1) != 0 { return Some(Err(format!("{name} reads data that is not aligned"))) }
                    let w = n(&code, o, 4)? as u32 & !(0xfff << 10) | low >> scale << 10;
                    code[o..o + 4].copy_from_slice(&w.to_le_bytes())
                }
                _ => return Some(Err(format!("{name} refers to data in a way that is not known ({kind})"))),
            }
        }
    }
    calls.sort();
    Some(Ok(Taken { machine: if machine == 62 { 1 } else { 2 }, code, data, calls }))
}
