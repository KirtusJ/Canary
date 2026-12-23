//! Modules written by an enemy: each one would do harm if it were accepted. All of them have to be refused.
//! usage: attack        Prints what was accepted, and fails if anything was.
use canary::{check::*, module::*, sum::Sum};
fn s(t: &[(u32, i128)], c: i128) -> Sum { Sum { c, t: t.to_vec() } }
fn body(code: &[u8]) -> Body { Body { code: code.to_vec(), stack: 0, ..Default::default() } }
fn module(machine: u8, list: Vec<(Contract, Option<Body>, Vec<u8>)>) -> Module {
    let mut m = Module { machine, ..Default::default() };
    for (i, (contract, body, p)) in list.into_iter().enumerate() { m.names.push(format!("f{i}")); m.functions.push(Function { contract, body }); m.proofs.push(p) }
    m
}
fn number() -> Contract { Contract { inputs: vec![], free: 0, output: Some(Kind::Number(32, false)), needs: vec![], gives: vec![] } }
fn array(mode: Mode) -> Contract { Contract { inputs: vec![Kind::Memory { element: 1, bytes: s(&[(1, 1)], 0), mode }, Kind::Number(64, false)], free: 0, output: None, needs: vec![], gives: vec![] } }
fn main() {
    // mov eax, 1; ret
    let one = [0xb8, 1, 0, 0, 0, 0xc3];
    let good = || (number(), Some(body(&one)), vec![]);
    let mut list: Vec<(&str, Module)> = vec![];
    let calls = |c: Vec<(usize, usize)>| { let mut b = body(&one); b.calls = c; b };
    list.push(("a list of calls that names a place where there is none: the loader would change the number", module(1, vec![good(), (number(), Some(calls(vec![(0, 0)])), vec![])])));
    list.push(("the same behind the end of the code", module(1, vec![good(), (number(), Some(calls(vec![(6, 0)])), vec![])])));
    list.push(("a call of a function that comes later", module(1, vec![(number(), Some(Body { calls: vec![(0, 1)], stack: 8, ..body(&[0xe9, 0, 0, 0, 0]) }), vec![]), good()])));
    list.push(("a call of itself", module(1, vec![(number(), Some(Body { calls: vec![(0, 0)], stack: 8, ..body(&[0xe9, 0, 0, 0, 0]) }), vec![])])));
    list.push(("memory of the stack that is more than the function says it needs", module(1, vec![(number(), Some(Body { locals: (-72, -8), ..body(&one) }), vec![])])));
    list.push(("a processor feature that is not named: popcnt eax, edi", module(1, vec![(number(), Some(body(&[0xf3, 0x0f, 0xb8, 0xc7, 0xc3])), vec![])])));
    list.push(("write to memory that may only be read, with a reason for the address", { let mut w = Writer::default(); w.b.push(1); w.size(0); w.sum(&s(&[], 0)); module(1, vec![(array(Mode::Read), Some(body(&[0xc6, 0x07, 0, 0xc3])), w.b)]) }));
    list.push(("a load without room for it: the array can be empty", { let mut w = Writer::default(); w.b.push(1); w.size(0); w.sum(&s(&[], 0)); w.b.push(1); w.proof(&Proof { first: vec![], last: Reason { times: 1, facts: vec![(4, 1)] } }); module(1, vec![(array(Mode::Read), Some(body(&[0x8a, 0x07, 0xc3])), w.b)]) }));
    list.push(("the same with a negative number of times", { let mut w = Writer::default(); w.b.push(1); w.size(0); w.sum(&s(&[], 0)); w.b.push(1); w.proof(&Proof { first: vec![(s(&[(9, 1)], -1), Reason { times: 0, facts: vec![] })], last: Reason { times: 1, facts: vec![(6, 1)] } }); module(1, vec![(array(Mode::Read), Some(body(&[0x8a, 0x07, 0xc3])), w.b)]) }));
    list.push(("return with a changed register that belongs to the caller: mov ebx, 1", module(1, vec![(number(), Some(body(&[0xbb, 1, 0, 0, 0, 0xc3])), vec![])])));
    list.push(("return with a moved stack pointer: push rax", module(1, vec![(number(), Some(Body { stack: 8, ..body(&[0x50, 0xc3]) }), vec![])])));
    list.push(("the address to return to is overwritten: mov [rsp], rax", module(1, vec![(number(), Some(body(&[0x48, 0x89, 0x04, 0x24, 0xc3])), vec![])])));
    list.push(("more stack than is said: push rax; pop rax", module(1, vec![(number(), Some(body(&[0x50, 0x58, 0xc3])), vec![])])));
    list.push(("runs into the end", module(1, vec![(number(), Some(body(&[0xb8, 1, 0, 0, 0])), vec![])])));
    list.push(("code between two ways that nobody looked at", module(1, vec![(number(), Some(body(&[0xc3, 0x0f, 0x05, 0xc3])), vec![])])));
    list.push(("a promise to end that is not kept: jmp to itself", module(1, vec![(number(), Some(Body { ends: true, landings: vec![Landing { at: 0, regs: vec![(4, s(&[(0, 1)], 0))], ..Default::default() }], ..body(&[0xeb, 0xfe]) }), vec![1, 0, 1, 0])])));
    list.push(("the same with a number that never falls", module(1, vec![(number(), Some(Body { ends: true, landings: vec![Landing { at: 0, regs: vec![(4, s(&[(0, 1)], 0))], rank: vec![s(&[], 5)], ..Default::default() }], ..body(&[0xeb, 0xfe]) }), vec![1, 0, 1, 0])])));
    list.push(("a landing with a lie: eax is 7", module(1, vec![(number(), Some(Body { landings: vec![Landing { at: 2, regs: vec![(0, s(&[], 7)), (4, s(&[(0, 1)], 0))], ..Default::default() }], ..body(&[0x31, 0xc0, 0xc3]) }), vec![1, 0])])));
    list.push(("a system call", module(1, vec![(number(), Some(body(&[0x0f, 0x05, 0xc3])), vec![])])));
    list.push(("ARM64: a stack pointer that is not a multiple of 16", module(2, vec![(number(), Some(Body { stack: 16, ..body(&[0xff, 0x23, 0x00, 0xd1, 0xff, 0x23, 0x00, 0x91, 0xc0, 0x03, 0x5f, 0xd6]) }), vec![])])));
    list.push(("ARM64: return after a call without the address to return to", module(2, vec![(number(), Some(body(&[0xc0, 0x03, 0x5f, 0xd6])), vec![]), (number(), Some(Body { calls: vec![(0, 0)], ..body(&[0, 0, 0, 0x94, 0xc0, 0x03, 0x5f, 0xd6]) }), vec![1, 0])])));
    list.push(("ARM64: the register of the system, x18", module(2, vec![(number(), Some(body(&[0x32, 0x00, 0x80, 0x52, 0xc0, 0x03, 0x5f, 0xd6])), vec![])])));
    list.push(("ARM64: a list of calls that names a place where there is none", module(2, vec![(number(), Some(body(&[0xc0, 0x03, 0x5f, 0xd6])), vec![]), (number(), Some(Body { calls: vec![(0, 0)], ..body(&[0x20, 0x00, 0x80, 0x52, 0xc0, 0x03, 0x5f, 0xd6]) }), vec![])])));
    // What is refused has to be refused for its own reason, so the harmless twin of each kind has to pass.
    let twins = [("mov eax, 1", module(1, vec![good()])), ("push and pop with enough stack", module(1, vec![(number(), Some(Body { stack: 8, ..body(&[0x50, 0x58, 0xc3]) }), vec![])])), ("popcnt with its feature", module(1, vec![(number(), Some(Body { features: 1, ..body(&[0xf3, 0x0f, 0xb8, 0xc7, 0xc3]) }), vec![])])), ("a jump to a function before", module(1, vec![good(), (number(), Some(Body { calls: vec![(0, 0)], ..body(&[0xe9, 0, 0, 0, 0]) }), vec![1, 0])])), ("ARM64: 16 bytes of stack", module(2, vec![(number(), Some(Body { stack: 16, ..body(&[0xff, 0x43, 0x00, 0xd1, 0xff, 0x43, 0x00, 0x91, 0xc0, 0x03, 0x5f, 0xd6]) }), vec![])]))];
    let mut bad = 0;
    for (what, m) in &twins { if let Err((_, r)) = m.check() { bad += 1; println!("REFUSED though harmless: {what}: {r:?}") } }
    for (what, m) in &list {
        match m.check() { Ok(()) => { bad += 1; println!("ACCEPTED: {what}") } Err((f, r)) => println!("refused in f{f} at {:#x}, {:?}: {what}", r.at, r.why) }
        // The file has to survive being written and read.
        if Module::read(&m.write()).as_ref() != Some(m) { bad += 1; println!("written and read, it is another: {what}") }
    }
    // The file: there is one way to write a module, and every other byte is refused.
    let file = twins[2].1.write();
    let close = |mut b: Vec<u8>| { let h = sha256(&b); b.extend(h); b };
    for i in 0..file.len() { for bit in 0..8 { let mut f = file.clone(); f[i] ^= 1 << bit; if Module::read(&f).is_some() { bad += 1; println!("ACCEPTED: a file with bit {bit} of byte {i} turned over") } } }
    let mut longer = file[..file.len() - 32].to_vec();
    longer.push(0);
    if Module::read(&close(longer)).is_some() { bad += 1; println!("ACCEPTED: a file with something behind the last function") }
    // With a new fingerprint a changed file may be a module again, but then it is written exactly like that.
    for (k, m) in list.iter().chain([&("", module(1, vec![(array(Mode::Read), Some(body(&one)), vec![1, 2, 3])]))]).enumerate() {
        let inner = { let f = m.1.write(); f[..f.len() - 32].to_vec() };
        for i in 0..inner.len() { for v in 0..=255 { let mut f = inner.clone(); f[i] = v; let f = close(f); if let Some(m) = Module::read(&f) { if m.write() != f { bad += 1; println!("module {k}, byte {i} = {v}: read, but written differently") } let _ = m.check(); } } }
    }
    println!("{} hostile modules, {} harmless ones, {bad} wrong", list.len(), twins.len());
    std::process::exit((bad > 0) as i32)
}
