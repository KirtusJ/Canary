//! Puts checked functions into object files a linker takes: ELF for Linux and bare metal, COFF for Windows, and lines for an
//! assembler everywhere else. Each function has its own section, so a linker keeps only what is used.
use canary::module::Module;

fn pad(v: &mut Vec<u8>, n: usize) { while v.len() % n != 0 { v.push(0) } }
fn body(m: &Module, i: usize) -> Option<Vec<u8>> {
    let b = m.functions[i].body.as_ref()?;
    let mut v = b.code.clone();
    if !b.data.is_empty() { v.resize(b.data_at(), canary::module::machine(m.machine).unwrap().fill); v.extend(&b.data) }
    Some(v)
}
pub fn elf(m: &Module) -> Result<Vec<u8>, String> {
    // Sections are counted in sixteen bits, and the numbers from 0xff00 on mean something else. Each function has up to two.
    if m.functions.len() > 0x7f00 { return Err("too many functions for one object file".into()) }
    let machine: u16 = if m.machine == 1 { 62 } else { 183 };
    let mut names = vec![0u8];
    let mut text = |s: &str| { let at = names.len() as u32; names.extend(s.as_bytes()); names.push(0); at };
    // Section: name, kind, flags, offset, size, link, info, align, entry size
    let mut sections: Vec<[u64; 9]> = vec![[0; 9]];
    let mut file = vec![0u8; 64];
    let mut symbols: Vec<u8> = vec![0; 24];
    let mut at = vec![];
    let place = |file: &mut Vec<u8>, b: &[u8], align: usize| { pad(file, align); let p = file.len() as u64; file.extend(b); p };
    // A call inside the module goes to the section of the function called, not to its name: in a shared library, a function of
    // the same name in the program would take its place, and nobody has checked that one.
    let mut own = vec![0u64; m.functions.len()];
    for (i, f) in m.functions.iter().enumerate() { if f.body.is_some() { own[i] = symbols.len() as u64 / 24; symbols.extend([0, 0, 0, 0, 3, 0]); symbols.extend((own[i] as u16).to_le_bytes()); symbols.extend([0; 16]) } }
    let locals = symbols.len() as u64 / 24;
    for i in 0..m.functions.len() {
        let name = text(&m.names[i]);
        match body(m, i) {
            None => { at.push(0u16); symbols.extend(name.to_le_bytes()); symbols.extend([0x10, 0, 0, 0]); symbols.extend([0; 16]) }
            Some(b) => {
                let p = place(&mut file, &b, 64);
                at.push(sections.len() as u16);
                symbols.extend(name.to_le_bytes());
                symbols.extend([0x12, 0]);
                symbols.extend((sections.len() as u16).to_le_bytes());
                symbols.extend([0; 8]);
                symbols.extend((b.len() as u64).to_le_bytes());
                sections.push([text(&format!(".text.{}", m.names[i])) as u64, 1, 6, p, b.len() as u64, 0, 0, 64, 0]);
            }
        }
    }
    let count = sections.len();
    for (i, f) in m.functions.iter().enumerate() {
        let Some(b) = f.body.as_ref().filter(|b| !b.calls.is_empty()) else { continue };
        let mut r = vec![];
        for &(place, g) in &b.calls {
            // x86-64: PLT32 at the distance. ARM64: CALL26 and JUMP26 at the instruction
            let (o, kind, add) = if m.machine == 1 { (place + 1, 4u64, -4i64) } else { (place, if b.code[place + 3] >> 7 == 1 { 283 } else { 282 }, 0) };
            r.extend((o as u64).to_le_bytes());
            r.extend(((if own[g] > 0 { own[g] } else { locals + g as u64 }) << 32 | kind).to_le_bytes());
            r.extend(add.to_le_bytes());
        }
        let p = place(&mut file, &r, 8);
        sections.push([text(&format!(".rela.text.{}", m.names[i])) as u64, 4, 0x40, p, r.len() as u64, 0, at[i] as u64, 8, 24]);
    }
    let table = sections.len() as u64;
    for s in &mut sections[count..] { s[5] = table }
    let p = place(&mut file, &symbols, 8);
    sections.push([text(".symtab") as u64, 2, 0, p, symbols.len() as u64, table + 1, locals, 8, 24]);
    sections.push([text(".strtab") as u64, 3, 0, 0, 0, 0, 0, 1, 0]);
    sections.push([text(".note.GNU-stack") as u64, 1, 0, 0, 0, 0, 0, 1, 0]);
    let p = file.len() as u64;
    let last = sections.len() - 2;
    sections[last][3] = p;
    sections[last][4] = names.len() as u64;
    file.extend(&names);
    pad(&mut file, 8);
    let heads = file.len() as u64;
    for s in &sections {
        file.extend((s[0] as u32).to_le_bytes()); file.extend((s[1] as u32).to_le_bytes());
        for v in [s[2], 0, s[3], s[4]] { file.extend(v.to_le_bytes()) }
        file.extend((s[5] as u32).to_le_bytes()); file.extend((s[6] as u32).to_le_bytes());
        for v in [s[7], s[8]] { file.extend(v.to_le_bytes()) }
    }
    file[..16].copy_from_slice(b"\x7fELF\x02\x01\x01\0\0\0\0\0\0\0\0\0");
    file[16..18].copy_from_slice(&1u16.to_le_bytes());
    file[18..20].copy_from_slice(&machine.to_le_bytes());
    file[20..24].copy_from_slice(&1u32.to_le_bytes());
    file[40..48].copy_from_slice(&heads.to_le_bytes());
    for (o, v) in [(52, 64u16), (58, 64), (60, sections.len() as u16), (62, last as u16)] { file[o..o + 2].copy_from_slice(&v.to_le_bytes()) }
    Ok(file)
}
/// For Windows. The functions keep the calling convention of System V: `canary.h` and Rust's `extern "sysv64"` say so.
pub fn coff(m: &Module) -> Result<Vec<u8>, String> {
    if m.machine != 1 { return Err("COFF is written for x86-64 only".into()) }
    // Windows may write below the stack pointer at any time. So everything is checked once more, without those 128 bytes.
    m.check_bare().map_err(|(i, _)| format!("{} uses the 128 bytes below the stack pointer, which Windows may overwrite. Compile it with -mno-red-zone", m.names[i]))?;
    let mut strings = vec![0u8; 4];
    let mut name = |s: &str, section: bool| -> [u8; 8] {
        let mut n = [0; 8];
        if s.len() <= 8 { n[..s.len()].copy_from_slice(s.as_bytes()); return n }
        let at = strings.len();
        strings.extend(s.as_bytes()); strings.push(0);
        if section { let t = format!("/{at}"); n[..t.len()].copy_from_slice(t.as_bytes()) } else { n[4..].copy_from_slice(&(at as u32).to_le_bytes()) }
        n
    };
    let bodies: Vec<Option<Vec<u8>>> = (0..m.functions.len()).map(|i| body(m, i)).collect();
    let count = bodies.iter().flatten().count();
    // COFF counts sections and a section's relocations in sixteen bits each. More would be written short and come out wrong.
    if count > u16::MAX as usize { return Err("too many functions for one COFF object file".into()) }
    if let Some(i) = m.functions.iter().position(|f| f.body.as_ref().is_some_and(|b| b.calls.len() > u16::MAX as usize)) { return Err(format!("{} has too many calls for one COFF section", m.names[i])) }
    let (mut heads, mut raw, mut symbols) = (vec![], vec![], vec![]);
    let base = 20 + 40 * count;
    let mut k = 0u16;
    for (i, b) in bodies.iter().enumerate() {
        let mut section = 0;
        if let Some(b) = b {
            k += 1;
            section = k;
            pad(&mut raw, 16);
            while (base + raw.len()) % 16 != 0 { raw.push(0) }
            let at = base + raw.len();
            raw.extend(b);
            let calls = &m.functions[i].body.as_ref().unwrap().calls;
            let relocs = base + raw.len();
            for &(place, g) in calls { raw.extend((place as u32 + 1).to_le_bytes()); raw.extend((g as u32).to_le_bytes()); raw.extend(4u16.to_le_bytes()) }
            heads.extend(name(&format!(".text${}", m.names[i]), true));
            for v in [0u32, 0, b.len() as u32, at as u32, if calls.is_empty() { 0 } else { relocs as u32 }, 0] { heads.extend(v.to_le_bytes()) }
            heads.extend((calls.len() as u16).to_le_bytes());
            heads.extend([0, 0]);
            heads.extend(0x6070_0020u32.to_le_bytes()); // code, may run, may be read, aligned to 64
        }
        symbols.extend(name(&m.names[i], false));
        symbols.extend(0u32.to_le_bytes()); symbols.extend(section.to_le_bytes()); symbols.extend(0x20u16.to_le_bytes()); symbols.extend([2, 0]);
    }
    let mut f = vec![];
    f.extend(0x8664u16.to_le_bytes()); f.extend((count as u16).to_le_bytes()); f.extend(0u32.to_le_bytes());
    f.extend(((base + raw.len()) as u32).to_le_bytes()); f.extend((m.functions.len() as u32).to_le_bytes()); f.extend([0; 4]);
    f.extend(heads); f.extend(raw); f.extend(symbols);
    let n = strings.len() as u32;
    strings[..4].copy_from_slice(&n.to_le_bytes());
    f.extend(strings);
    Ok(f)
}
/// Bytes as text for any assembler, all in one section: `cc -c` takes it on machines whose object files are not written here.
pub fn lines(m: &Module, mac: bool) -> String {
    let mark = if mac { "_" } else { "" };
    let mut start = vec![0usize; m.functions.len()];
    let mut image: Vec<u8> = vec![];
    for (i, s) in start.iter_mut().enumerate() { if let Some(b) = body(m, i) { image.resize(image.len().div_ceil(64) * 64, canary::module::machine(m.machine).unwrap().fill); *s = image.len(); image.extend(b) } }
    let mut out = String::from(".text\n.p2align 6\n");
    let mut at = 0;
    for (i, f) in m.functions.iter().enumerate() {
        let Some(b) = &f.body else { continue };
        for &(place, g) in &b.calls { if m.functions[g].body.is_some() { let from = start[i] + place; crate::native::distance(m.machine, &mut image[from..], start[g] as i64 - from as i64) } else { return format!("# {} calls {}, which is not in the module\n", m.names[i], m.names[g]) } }
    }
    for (i, s) in start.iter().enumerate() {
        if m.functions[i].body.is_none() { continue }
        let end = start.iter().enumerate().filter(|e| *e.1 > *s && m.functions[e.0].body.is_some()).map(|e| *e.1).min().unwrap_or(image.len());
        for b in image[at..*s].chunks(32) { out += &format!(".byte {}\n", b.iter().map(|b| b.to_string()).collect::<Vec<_>>().join(",")) }
        out += &format!(".globl {mark}{0}\n{mark}{0}:\n", m.names[i]);
        for b in image[*s..end].chunks(32) { out += &format!(".byte {}\n", b.iter().map(|b| b.to_string()).collect::<Vec<_>>().join(",")) }
        at = end;
    }
    // Without this, ELF linkers think the program wants to run code on its stack.
    if !mac { out += ".section .note.GNU-stack,\"\",%progbits\n" }
    out
}
/// Machine code of one function and nothing else, as Emperor keeps it, made into an object file
pub fn bare(machine: u8, name: &str, contract: &canary::check::Contract, code: Vec<u8>) -> Result<Vec<u8>, String> {
    use canary::check::{Body, Function};
    elf(&Module { machine, names: vec![name.into()], functions: vec![Function { contract: contract.clone(), body: Some(Body { code, ..Default::default() }) }], proofs: vec![vec![]] })
}
/// Words an input cannot be called in C (up to C23) or in C++, and names that headers of systems and compilers use up.
const TAKEN: &str = " alignas alignof and and_eq asm auto bitand bitor bool break case catch char char8_t char16_t char32_t class co_await co_return co_yield compl concept const const_cast consteval constexpr constinit continue decltype default delete do double dynamic_cast else enum explicit export extern false far float for friend goto if inline int interface linux long mutable namespace near new noexcept not not_eq nullptr offsetof operator or or_eq private protected public register reinterpret_cast requires restrict return short signed sizeof small static static_assert static_cast struct switch template this thread_local throw true try typedef typeid typename typeof typeof_unqual union unix unsigned using virtual void volatile wchar_t while xor xor_eq NULL CANARY ";
const ONLY_CPP: &str = " and and_eq asm bitand bitor catch class compl concept const_cast consteval constinit co_await co_return co_yield decltype delete dynamic_cast explicit export friend mutable namespace new noexcept not not_eq operator or or_eq private protected public reinterpret_cast requires static_cast template this throw try typeid typename using virtual xor xor_eq ";
/// Names a function cannot have in C, beside the words of the language
const USED: &str = " main size_t ptrdiff_t max_align_t int8_t int16_t int32_t int64_t uint8_t uint16_t uint32_t uint64_t intptr_t uintptr_t ";
/// What C and C++ have to know.
pub fn header(list: &[crate::contract::Named], guard: &str) -> Result<String, String> {
    use canary::check::{Kind, Mode};
    let among = |l: &str, n: &str| l.contains(&format!(" {n} "));
    // A comment ends where it should, whatever is written in it.
    let quiet = |t: &str| t.replace("*/", "* /").replace("/*", "/ *");
    let c = |t: &str| match t { "u8" => "uint8_t", "u16" => "uint16_t", "u32" => "uint32_t", "u64" => "uint64_t", "i8" => "int8_t", "i16" => "int16_t", "i32" => "int32_t", "i64" => "int64_t", "size" => "size_t", "f32" => "float", "f64" => "double", _ => "void" }.to_string();
    let mut o = format!("/* Written by canary from the contracts. The comment above each function is what it needs; whoever calls it has to keep it. */\n#ifndef {guard}\n#define {guard}\n#include <stddef.h>\n#include <stdint.h>\n#if defined(_WIN32) && defined(__x86_64__)\n#define CANARY __attribute__((sysv_abi))\n#else\n#define CANARY\n#endif\n#ifdef __cplusplus\nextern \"C\" {{\n#endif\n");
    for n in list {
        if among(USED, &n.name) || among(TAKEN, &n.name) && !among(ONLY_CPP, &n.name) { return Err(format!("C cannot call a function {}: the name is used for something else there", n.name)) }
        if n.pieces.is_some() && list.iter().any(|m| m.name == format!("{}_part", n.name)) { return Err(format!("the header needs the name {0}_part for the parts of {0}, and there is a function of that name", n.name)) }
        let mut says = vec![];
        // Names of inputs are for readers only, so one that C or C++ cannot take gets a line behind it.
        let mut own: Vec<String> = n.names[..n.contract.inputs.len()].to_vec();
        for i in 0..own.len() {
            let mut x = own[i].clone();
            while among(TAKEN, &x) || x.ends_with("_t") || n.pieces.is_some() && (x == "to" || x == "from" || x == n.name) || x != own[i] && n.names.contains(&x) { x.push('_') }
            if x != own[i] { says.push(format!("{} is called {x} here", own[i])); own[i] = x }
        }
        let args: Vec<String> = n.contract.inputs.iter().zip(&own).zip(&n.types).map(|((k, name), t)| match k {
            Kind::Memory { mode, .. } => {
                let (_, rest) = t.split_once(' ').unwrap_or(("", t));
                let (e, count) = rest.trim_end_matches(']').split_once('[').unwrap_or((rest, ""));
                says.push(format!("{name}: {} of {count}", match mode { Mode::Read => "read", Mode::Write => "read and written", Mode::Shared => "shared between threads" }));
                format!("{}{} *{name}", if *mode == Mode::Read { "const " } else { "" }, c(e.trim()))
            }
            _ => format!("{} {name}", c(t)),
        }).collect();
        says.extend(n.needs.iter().map(|s| format!("needs {s}")));
        says.extend(n.gives.iter().map(|s| format!("gives {s}")));
        let out = match n.contract.output { None => "void".into(), Some(Kind::Same(_)) => "void *".into(), Some(_) => c(&n.out) };
        let c_only = among(ONLY_CPP, &n.name);
        if c_only { o += "#ifndef __cplusplus\n" }
        o += &format!("/* {}{}{} */\nCANARY {out} {}({});\n", quiet(&n.about), if n.about.is_empty() || says.is_empty() { "" } else { "\n   " }, quiet(&says.join("; ")), n.name, if args.is_empty() { "void".into() } else { args.join(", ") });
        // Pieces that do not overlap can run at the same time.
        if let Some((x, each)) = &n.pieces {
            let outer: Vec<&str> = args.iter().enumerate().filter(|a| a.0 != *x).map(|a| a.1.as_str()).collect();
            let inner: Vec<String> = own.iter().zip(&args).zip(each).enumerate().map(|(i, ((name, a), k))| if i == *x { "to - from".into() } else if *k > 0 { let t = a[..a.len() - name.len()].trim(); format!("({t})((const char *){name} + {k} * from)") } else { name.clone() }).collect();
            o += &format!("static inline {out} {}_part({}{}size_t from, size_t to) {{ {}{}({}); }}\n", n.name, outer.join(", "), if outer.is_empty() { "" } else { ", " }, if out == "void" { "" } else { "return " }, n.name, inner.join(", "));
        }
        if c_only { o += "#endif\n" }
    }
    Ok(o + "#ifdef __cplusplus\n}\n#endif\n#endif\n")
}
