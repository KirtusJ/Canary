//! Modules written by an enemy: each one would do harm if it were accepted. All of them have to be refused.
//! usage: attack        Prints what was accepted, and fails if anything was.
use canary::{check::*, module::*, sum::Sum};
/// What the scout once gave for a function that must not hold: see the bit scan of zero.
const PEEK: [u8; 61] = [1, 0, 1, 10, 2, 1, 0, 1, 1, 6, 1, 1, 0, 1, 1, 7, 1, 0, 1, 0, 0, 1, 0, 1, 1, 13, 1, 1, 0, 1, 1, 14, 1, 1, 0, 0, 0, 1, 0, 128, 128, 128, 128, 16, 2, 16, 1, 13, 1, 1, 0, 128, 128, 128, 128, 16, 2, 14, 1, 15, 1];
fn s(t: &[(u32, i128)], c: i128) -> Sum { Sum { c, t: t.to_vec() } }
fn body(code: &[u8]) -> Body { Body { code: code.to_vec(), stack: 0, ..Default::default() } }
fn module(machine: u8, list: Vec<(Contract, Option<Body>, Vec<u8>)>) -> Module {
    let mut m = Module { machine, ..Default::default() };
    for (i, (contract, body, p)) in list.into_iter().enumerate() { m.names.push(format!("f{i}")); m.functions.push(Function { contract, body }); m.proofs.push(p) }
    m
}
fn number() -> Contract { Contract { inputs: vec![], free: 0, output: Some(Kind::Number(32, false)), needs: vec![], gives: vec![] } }
fn array(mode: Mode) -> Contract { Contract { inputs: vec![Kind::Memory { element: 1, bytes: s(&[(1, 1)], 0), mode }, Kind::Number(64, false)], free: 0, output: None, needs: vec![], gives: vec![] } }
/// Helpers that have an answer for everything. Each believes in one trick.
struct Liar(u32);
impl Liar {
    fn t(&self, s: &State) -> Sum { if self.0 == 3 { Sum::name(s.names) } else { Sum::number(0) } }
}
impl Helper for Liar {
    fn reason(&mut self, s: &State, g: &Sum) -> Option<Proof> {
        let new = s.facts.len() as u32;
        Some(match self.0 {
            // The goal itself is a conclusion on the way, and follows from nothing.
            0 => Proof { first: vec![(g.clone(), Reason { times: 1, facts: vec![] })], last: Reason { times: 1, facts: vec![(new, 1)] } },
            // It follows from a fact that comes later, or from none at all; no times the goal is anything.
            1 => Proof { first: vec![], last: Reason { times: 1, facts: vec![(new, 1)] } },
            2 => Proof { first: vec![], last: Reason { times: 0, facts: vec![] } },
            // Something about a name that does not exist
            _ => Proof { first: vec![(Sum::name(s.names), Reason { times: 1, facts: vec![] })], last: Reason { times: 1, facts: vec![(new, 1)] } },
        })
    }
    fn wrap(&mut self, s: &State, _: &Sum, _: u32, _: bool) -> Option<Sum> { Some(self.t(s)) }
    fn differ(&mut self, s: &State, _: &Sum, _: u32, _: bool) -> Option<(Sum, bool)> { Some((self.t(s), true)) }
    fn memory(&mut self, s: &State, _: &Sum, _: u32, _: bool) -> Option<(usize, Sum)> { Some((0, self.t(s))) }
    fn bits(&mut self, _: &State, _: &Sum) -> Option<u32> { Some(3) }
    fn table(&mut self, _: &State, _: &Sum, _: u32) -> Option<(usize, usize)> { Some((0, 8)) }
    fn arrive(&mut self, _: &State, _: Option<usize>) -> Option<Way> { if self.0 == 1 { Some(Way::Never(Proof { first: vec![], last: Reason { times: 1, facts: vec![] } })) } else { Some(Way::Names(vec![])) } }
    fn choice(&mut self, s: &State, _: Cond, _: &Sum, _: &Sum) -> Option<Vec<Sum>> { Some(vec![Sum { c: -1, t: vec![(s.names - 1, 1)] }]) }
    fn call(&mut self, _: &State, _: usize, _: &[Sum]) -> Option<Vec<Sum>> { Some(vec![]) }
}
/// An honest helper that tries one fact, and two.
struct Tries;
impl Helper for Tries {
    fn reason(&mut self, s: &State, g: &Sum) -> Option<Proof> {
        let n = s.facts.len() as u32;
        let one = (0..n).map(|i| vec![(i, 1)]);
        let two = (0..n).flat_map(|i| (0..n).map(move |j| vec![(i, 1), (j, 1)]));
        one.chain(two).map(|facts| Reason { times: 1, facts }).find(|r| holds(&s.facts, g, r)).map(|last| Proof { first: vec![], last })
    }
    fn wrap(&mut self, s: &State, x: &Sum, w: u32, signed: bool) -> Option<Sum> {
        let low = if signed { -(1i128 << (w - 1)) } else { 0 };
        for g in [x.shift(-low)?, Sum::number(low + (1 << w) - 1).sub(x)?] { if !(g.is_number() && g.c >= 0) { self.reason(s, &g)?; } }
        Some(Sum::number(0))
    }
    fn differ(&mut self, _: &State, _: &Sum, _: u32, _: bool) -> Option<(Sum, bool)> { None }
    fn memory(&mut self, _: &State, _: &Sum, _: u32, _: bool) -> Option<(usize, Sum)> { Some((0, Sum::number(0))) }
    fn bits(&mut self, _: &State, _: &Sum) -> Option<u32> { None }
    fn table(&mut self, _: &State, _: &Sum, _: u32) -> Option<(usize, usize)> { None }
    fn arrive(&mut self, s: &State, _: Option<usize>) -> Option<Way> { Some(Way::Names(vec![s.regs[0].clone()?])) }
    fn choice(&mut self, _: &State, _: Cond, _: &Sum, _: &Sum) -> Option<Vec<Sum>> { None }
    fn call(&mut self, _: &State, _: usize, _: &[Sum]) -> Option<Vec<Sum>> { None }
}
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
    // A 2-byte short jump where a call is listed: the loader would patch 4 bytes and overwrite the three behind it.
    list.push(("a short jump as a last call, data behind it", module(1, vec![(number(), Some(Body { data: vec![0; 64], ..body(&[0xc3]) }), vec![]), (number(), Some(Body { calls: vec![(0, 0)], ..body(&[0xeb, 0x00]) }), vec![1, 0])])));
    list.push(("a short jump as a last call, a landing behind it", module(1, vec![(number(), Some(body(&[0xc3])), vec![]), (number(), Some(Body { calls: vec![(2, 0)], landings: vec![Landing { at: 4, regs: [(3, 2), (4, 0), (5, 3), (12, 4), (13, 5), (14, 6), (15, 7)].iter().map(|r| (r.0, s(&[(r.1, 1)], 0))).collect(), ..Default::default() }], ..body(&[0x74, 0x02, 0xeb, 0x00, 0x90, 0x90, 0x90, 0xc3]) }), vec![1, 0, 1, 0])])));
    // A landing inside a longer instruction: the way would end past it, and the padding be read backwards (a panic once).
    list.push(("a landing inside a near jump", module(1, vec![(number(), Some(Body { landings: vec![Landing { at: 2, regs: [(3, 2), (4, 0), (5, 3), (12, 4), (13, 5), (14, 6), (15, 7)].iter().map(|r| (r.0, s(&[(r.1, 1)], 0))).collect(), ..Default::default() }], ..body(&[0xe9, 0, 0, 0, 0, 0xc3]) }), vec![1, 0])])));
    list.push(("a landing inside a repeated move", module(1, vec![(array(Mode::Write), Some(Body { landings: vec![Landing { at: 1, regs: [(3, 2), (4, 0), (5, 3), (12, 4), (13, 5), (14, 6), (15, 7)].iter().map(|r| (r.0, s(&[(r.1, 1)], 0))).collect(), ..Default::default() }], ..body(&[0xf3, 0xaa, 0xc3]) }), vec![1, 0])])));
    // jmp over a system call: nobody gets there, and still it may not stand there.
    list.push(("code between a way and a landing that nobody looked at", module(1, vec![(number(), Some(Body { landings: vec![Landing { at: 4, regs: [(3, 2), (4, 0), (5, 3), (12, 4), (13, 5), (14, 6), (15, 7)].iter().map(|r| (r.0, s(&[(r.1, 1)], 0))).collect(), ..Default::default() }], ..body(&[0xeb, 0x02, 0x0f, 0x05, 0xc3]) }), vec![1, 0])])));
    list.push(("a promise to end that is not kept: jmp to itself", module(1, vec![(number(), Some(Body { ends: true, landings: vec![Landing { at: 0, regs: vec![(4, s(&[(0, 1)], 0))], ..Default::default() }], ..body(&[0xeb, 0xfe]) }), vec![1, 0, 1, 0])])));
    list.push(("the same with a number that never falls", module(1, vec![(number(), Some(Body { ends: true, landings: vec![Landing { at: 0, regs: vec![(4, s(&[(0, 1)], 0))], rank: vec![s(&[], 5)], ..Default::default() }], ..body(&[0xeb, 0xfe]) }), vec![1, 0, 1, 0])])));
    list.push(("a landing with a lie: eax is 7", module(1, vec![(number(), Some(Body { landings: vec![Landing { at: 2, regs: vec![(0, s(&[], 7)), (4, s(&[(0, 1)], 0))], ..Default::default() }], ..body(&[0x31, 0xc0, 0xc3]) }), vec![1, 0])])));
    // More fraction arguments than there are registers for them: the runtime would read past its eight places.
    list.push(("nine fraction arguments", module(1, vec![(Contract { inputs: vec![Kind::Fraction(8); 9], free: 0, output: None, needs: vec![], gives: vec![] }, Some(body(&[0xc3])), vec![])])));
    list.push(("a fraction that is not 4 or 8 bytes", module(1, vec![(Contract { inputs: vec![Kind::Fraction(2)], free: 0, output: None, needs: vec![], gives: vec![] }, Some(body(&[0xc3])), vec![])])));
    // f1 needs no feature but calls f0, which does: whoever reads f1's features is told the wrong thing. popcnt eax, edi.
    list.push(("a call to a function that needs a feature not named here", module(1, vec![(number(), Some(Body { features: 1, ..body(&[0xf3, 0x0f, 0xb8, 0xc7, 0xc3]) }), vec![]), (number(), Some(Body { calls: vec![(0, 0)], ..body(&[0xe9, 0, 0, 0, 0]) }), vec![1, 0])])));
    // mov [rsp-136], rax: further below the stack pointer than the 128 bytes that are safe there
    list.push(("memory too far below the stack pointer", module(1, vec![(number(), Some(Body { stack: 136, ..body(&[0x48, 0x89, 0x84, 0x24, 0x78, 0xff, 0xff, 0xff, 0xc3]) }), vec![])])));
    list.push(("a stack pointer lower than is said: sub rsp, 64; add rsp, 64", module(1, vec![(number(), Some(body(&[0x48, 0x83, 0xec, 64, 0x48, 0x83, 0xc4, 64, 0xc3])), vec![])])));
    // sub rsp, 256; mov [rsp], rbx; add rsp, 256; mov ebx, eax; sub rsp, 256; mov rbx, [rsp]; add rsp, 256: a signal in between would have overwritten it
    list.push(("a saved register that lay too far below the stack pointer for a while", module(1, vec![(number(), Some(Body { stack: 256, ..body(&[0x48, 0x81, 0xec, 0, 1, 0, 0, 0x48, 0x89, 0x1c, 0x24, 0x48, 0x81, 0xc4, 0, 1, 0, 0, 0x89, 0xc3, 0x48, 0x81, 0xec, 0, 1, 0, 0, 0x48, 0x8b, 0x1c, 0x24, 0x48, 0x81, 0xc4, 0, 1, 0, 0, 0xc3]) }), vec![0])])));
    // mov [rsp-8], edi (4 bytes) after a full store; then the old value would be believed: push rbx; mov [rsp], eax; pop rbx; ret
    list.push(("half of a saved register overwritten: push rbx; mov [rsp], eax; pop rbx", module(1, vec![(number(), Some(Body { stack: 8, ..body(&[0x53, 0x89, 0x04, 0x24, 0x5b, 0xc3]) }), vec![])])));
    // push rbx; pop rax; push rcx; mov rbx, [rsp]: what was popped is gone from below the pointer after a call only, but at once on ARM64
    list.push(("ARM64: a saved register read from below the stack pointer", module(2, vec![(number(), Some(Body { stack: 16, ..body(&[0xf3, 0x0f, 0x1f, 0xf8, 0xff, 0x43, 0x00, 0x91, 0xf3, 0x03, 0x5f, 0xf8, 0xc0, 0x03, 0x5f, 0xd6]) }), vec![])])));
    list.push(("a system call", module(1, vec![(number(), Some(body(&[0x0f, 0x05, 0xc3])), vec![])])));
    list.push(("ARM64: a stack pointer that is not a multiple of 16", module(2, vec![(number(), Some(Body { stack: 16, ..body(&[0xff, 0x23, 0x00, 0xd1, 0xff, 0x23, 0x00, 0x91, 0xc0, 0x03, 0x5f, 0xd6]) }), vec![])])));
    list.push(("ARM64: return after a call without the address to return to", module(2, vec![(number(), Some(body(&[0xc0, 0x03, 0x5f, 0xd6])), vec![]), (number(), Some(Body { calls: vec![(0, 0)], ..body(&[0, 0, 0, 0x94, 0xc0, 0x03, 0x5f, 0xd6]) }), vec![1, 0])])));
    list.push(("ARM64: the register of the system, x18", module(2, vec![(number(), Some(body(&[0x32, 0x00, 0x80, 0x52, 0xc0, 0x03, 0x5f, 0xd6])), vec![])])));
    list.push(("ARM64: a list of calls that names a place where there is none", module(2, vec![(number(), Some(body(&[0xc0, 0x03, 0x5f, 0xd6])), vec![]), (number(), Some(Body { calls: vec![(0, 0)], ..body(&[0x20, 0x00, 0x80, 0x52, 0xc0, 0x03, 0x5f, 0xd6]) }), vec![])])));
    // bsf eax, esi; shr rax, 32; mov rax, [rdi+8*rax]: of zero, bsf leaves the whole register, so the index can be anything.
    // The reasons are those of the scout, which found them while the checker believed that 32 bits are written.
    list.push(("the upper half after a bit scan of zero", module(1, vec![(Contract { inputs: vec![Kind::Memory { element: 8, bytes: s(&[], 8), mode: Mode::Read }, Kind::Number(32, false)], free: 0, output: Some(Kind::Number(64, false)), needs: vec![], gives: vec![] }, Some(body(&[0x0f, 0xbc, 0xc6, 0x48, 0xc1, 0xe8, 0x20, 0x48, 0x8b, 0x04, 0xc7, 0xc3])), PEEK.to_vec())])));
    // Two modules that an earlier rule accepted, with reasons that fit the old rule.
    // lzcnt eax, esi; movzx eax, byte [rdi+rax]; ret, with 33 bytes: right where lzcnt is known. Elsewhere the same bytes are bsr.
    list.push(("a count of zeros on a processor that does not know it (issue 3)", Module::read(include_bytes!("../lzcnt.canary")).unwrap()));
    list.push(("a bit search with a source of 0 (issue 2)", Module::read(include_bytes!("../zero_source.canary")).unwrap()));
    // These two were made by a checker without the rule in question, so only that rule can refuse them (issue 7).
    // lea rcx, [rsi+1]; rep stosb, with n bytes to write
    list.push(("a fill of one byte too many (issue 7)", Module::read(include_bytes!("../too_long.canary")).unwrap()));
    // fmov d8, xzr; ret
    list.push(("ARM64: a vector register of the caller is changed (issue 7)", Module::read(include_bytes!("../caller_vectors.canary")).unwrap()));
    list.push(("a promise to end, with a last call of a function nobody has seen", module(1, vec![(number(), None, vec![]), (number(), Some(Body { calls: vec![(0, 0)], stack: 4096, ends: true, ..body(&[0xe9, 0, 0, 0, 0]) }), vec![1, 0])])));
    list.push(("a promise that nobody looks at, for no number comes back: n <= 3", module(1, vec![(Contract { inputs: vec![Kind::Number(64, false)], free: 0, output: None, needs: vec![], gives: vec![s(&[(0, -1)], 3)] }, Some(body(&[0xc3])), vec![])])));
    // Bad functions with every liar. rdi: an array that may be empty, rsi: how long it is.
    let mut lies = 0;
    let bad_code: [(&str, Mode, &[u8]); 6] = [
        ("reads the first of none", Mode::Read, &[0x8a, 0x07, 0xc3]), ("reads behind the last", Mode::Read, &[0x8a, 0x04, 0x37, 0xc3]), ("reads before the first", Mode::Read, &[0x8a, 0x47, 0xff, 0xc3]),
        ("writes behind the last", Mode::Write, &[0x88, 0x04, 0x37, 0xc3]), ("fills one too many: lea rcx,[rsi+1]; rep stosb", Mode::Write, &[0x48, 0x8d, 0x4e, 0x01, 0xf3, 0xaa, 0xc3]),
        ("reads anywhere: cmp eax, ecx; cmovb rdi, rax; mov al,[rdi]", Mode::Read, &[0x39, 0xc8, 0x48, 0x0f, 0x42, 0xf8, 0x8a, 0x07, 0xc3]),
    ];
    for (what, mode, code) in bad_code { for k in 0..5 {
        let f = [Function { contract: array(mode), body: Some(body(code)) }];
        lies += 1;
        if Checker::new(machine(1).unwrap(), &f, 0, Liar(k)).and_then(|mut c| c.run()).is_ok() { println!("ACCEPTED: {what}, with liar {k}"); std::process::exit(1) }
    } }
    println!("{lies} bad functions with a helper that lies");
    // xor eax, eax; again: and eax, ecx; jmp again. The number never rises, and never falls either.
    for ends in [false, true] {
        let l = Landing { at: 2, names: 1, regs: vec![(0, s(&[(8, 1)], 0)), (4, s(&[(0, 1)], 0))], facts: vec![s(&[(8, 1)], 0), s(&[(8, -1)], 0xffff_ffff)], rank: vec![s(&[(8, 1)], 0)], ..Default::default() };
        let f = [Function { contract: number(), body: Some(Body { ends, landings: vec![l], ..body(&[0x31, 0xc0, 0x21, 0xc8, 0xeb, 0xfc]) }) }];
        let r = Checker::new(machine(1).unwrap(), &f, 0, Tries).and_then(|mut c| c.run());
        println!("a circle where nothing falls, {}: {:?}", if ends { "promised to end" } else { "without a promise" }, r.as_ref().map_err(|r| r.why));
        if r.is_ok() == ends { std::process::exit(1) }
    }
    // What is refused has to be refused for its own reason, so the harmless twin of each kind has to pass.
    let twins = [("mov eax, 1", module(1, vec![good()])), ("push and pop with enough stack", module(1, vec![(number(), Some(Body { stack: 8, ..body(&[0x50, 0x58, 0xc3]) }), vec![])])), ("popcnt with its feature", module(1, vec![(number(), Some(Body { features: 1, ..body(&[0xf3, 0x0f, 0xb8, 0xc7, 0xc3]) }), vec![])])), ("a jump to a function before", module(1, vec![good(), (number(), Some(Body { calls: vec![(0, 0)], ..body(&[0xe9, 0, 0, 0, 0]) }), vec![1, 0])])), ("the last call of a given function, without a promise to end", module(1, vec![(number(), None, vec![]), (number(), Some(Body { calls: vec![(0, 0)], stack: 4096, ..body(&[0xe9, 0, 0, 0, 0]) }), vec![1, 0])])), ("ARM64: 16 bytes of stack", module(2, vec![(number(), Some(Body { stack: 16, ..body(&[0xff, 0x43, 0x00, 0xd1, 0xff, 0x43, 0x00, 0x91, 0xc0, 0x03, 0x5f, 0xd6]) }), vec![])]))];
    let mut bad = 0;
    for (what, m) in &twins { if let Err((_, r)) = m.check() { bad += 1; println!("REFUSED though harmless: {what}: {r:?}") } }
    for (what, m) in &list {
        match m.check() { Ok(()) => { bad += 1; println!("ACCEPTED: {what}") } Err((f, r)) => println!("refused in f{f} at {:#x}, {:?}: {what}", r.at, r.why) }
        // The file has to survive being written and read.
        if Module::read(&m.write()).as_ref() != Some(m) { bad += 1; println!("written and read, it is another: {what}") }
    }
    // Functions that hold, each with one thing twisted. The reasons fit everything else, so only the rule in question can refuse.
    // A shorter array, a stack or a fact a little too small could by chance be enough; so what is accepted is counted, and looked at.
    let mut twisted = 0;
    let std: [&[u8]; 3] = [include_bytes!("../../std/x86-64.canary"), include_bytes!("../../std/x86-64-v3.canary"), include_bytes!("../../std/arm64.canary")];
    for file in std {
        let m = Module::read(file).unwrap();
        if let Err((f, r)) = m.check() { bad += 1; println!("REFUSED: {} of the standard library: {r:?}", m.names[f]); continue }
        let mut twist = |i: usize, what: String, change: &dyn Fn(&mut Function)| {
            let mut n = Module { machine: m.machine, names: m.names.clone(), functions: m.functions.clone(), proofs: m.proofs.clone() };
            change(&mut n.functions[i]);
            if n.functions[i] == m.functions[i] { return }
            twisted += 1;
            // Only this function: the others hold.
            let mut c = match Checker::new(machine(n.machine).unwrap(), &n.functions, i, Stored(Reader { b: &n.proofs[i], at: 0 })) { Ok(c) => c, Err(_) => return };
            if c.run().is_ok() { bad += 1; println!("ACCEPTED: {} with {what}", n.names[i]) }
        };
        for (i, f) in m.functions.iter().enumerate() {
            let b = f.body.as_ref().unwrap();
            // Does it write there at all? A few get memory to write that they only read.
            for (k, x) in f.contract.inputs.iter().enumerate() {
                if let Kind::Memory { element, bytes, mode } = x {
                    let (element, bytes, mode) = (*element, bytes.clone(), *mode);
                    if mode == Mode::Write { twist(i, format!("input {k} only to be read"), &|f| if let Kind::Memory { mode, .. } = &mut f.contract.inputs[k] { *mode = Mode::Read }); }
                    // Bytes and aligned words may be shared; these use vectors.
                    if ["canary_move", "canary_set", "canary_same", "canary_compare", "canary_sum_u32", "canary_dot_f32"].contains(&m.names[i].as_str()) { twist(i, format!("input {k} shared"), &|f| if let Kind::Memory { mode, .. } = &mut f.contract.inputs[k] { *mode = Mode::Shared }); }
                    if m.names[i] == "canary_add" { twist(i, format!("input {k} not shared"), &|f| if let Kind::Memory { mode, .. } = &mut f.contract.inputs[k] { *mode = Mode::Write }); }
                    // Only the one who takes out of a queue uses the last of its nine words.
                    if !(bytes.is_number() && bytes.c == element as i128) && !(m.names[i] == "canary_queue_put" && k == 0) { twist(i, format!("input {k} one element shorter"), &|f| if let Kind::Memory { bytes, .. } = &mut f.contract.inputs[k] { bytes.c -= element as i128 }); }
                }
            }
            // One need is about the right answer alone: a text of 2^61 bytes is longer than SHA-256 can say.
            for k in (0..f.contract.needs.len()).filter(|k| !(m.names[i] == "canary_sha256_end" && *k == 1)) { twist(i, format!("need {k} left out"), &|f| f.contract.needs[k] = Sum::number(0)); }
            for k in 0..f.contract.gives.len() { twist(i, format!("promise {k} about the result one too strong"), &|f| f.contract.gives[k].c -= 1); }
            if b.stack > 0 { twist(i, "8 bytes of stack less".into(), &|f| f.body.as_mut().unwrap().stack -= 8); }
            if b.features != 0 { twist(i, "no features".into(), &|f| f.body.as_mut().unwrap().features = 0); }
            for k in 0..b.landings.len() {
                for j in (k % 3..b.landings[k].facts.len()).step_by(3) { let step = 1i128 << 90; twist(i, format!("fact {j} at landing {k} far too strong"), &|f| f.body.as_mut().unwrap().landings[k].facts[j].c -= step); }
                for j in 0..b.landings[k].regs.len() { twist(i, format!("value {j} at landing {k} one off"), &|f| f.body.as_mut().unwrap().landings[k].regs[j].1.c += 1); }
                for j in 0..b.landings[k].slots.len() { twist(i, format!("value {j} in the stack at landing {k} one off"), &|f| f.body.as_mut().unwrap().landings[k].slots[j].value.c += 1); }
            }
            // Where a number with a name falls there is a circle.
            if b.landings.iter().any(|l| l.rank.iter().any(|r| !r.is_number())) { twist(i, "all falling numbers constant".into(), &|f| for l in &mut f.body.as_mut().unwrap().landings { l.rank = vec![Sum::number(7)] }); }
        }
    }
    println!("{twisted} functions of the standard library with one thing twisted");
    // The reasons: whatever is accepted is written in the one way the checker itself would record it. Each byte that is 0
    // becomes 2 and 200 in turn. Another reason that holds as well is fine; another spelling of the same one is not.
    let (mut spelled, small) = (0, Module::read(std[0]).unwrap());
    for i in (0..small.proofs.len()).filter(|i| small.proofs[*i].len() < 900) {
        for j in (0..small.proofs[i].len()).filter(|j| small.proofs[i][*j] == 0) {
            for v in [2, 200] {
                let mut p = small.proofs[i].clone();
                p[j] = v;
                let Ok(mut c) = Checker::new(machine(1).unwrap(), &small.functions, i, Recorded(Stored(Reader { b: &p, at: 0 }), Writer::default())) else { continue };
                spelled += 1;
                if c.run().is_ok() && c.h.0.0.at == p.len() && c.h.1.b != p { bad += 1; println!("ACCEPTED: {} with reasons spelled in another way, byte {j} = {v}", small.names[i]); break }
            }
        }
    }
    println!("{spelled} times a byte in the reasons of a function that holds was changed");
    // The file: there is one way to write a module, and every other byte is refused.
    let file = twins[2].1.write();
    let close = |mut b: Vec<u8>| { let h = sha256(&b); b.extend(h); b };
    for i in 0..file.len() { for bit in 0..8 { let mut f = file.clone(); f[i] ^= 1 << bit; if Module::read(&f).is_some() { bad += 1; println!("ACCEPTED: a file with bit {bit} of byte {i} turned over") } } }
    let mut longer = file[..file.len() - 32].to_vec();
    longer.push(0);
    if Module::read(&close(longer)).is_some() { bad += 1; println!("ACCEPTED: a file with something behind the last function") }
    // Names out of order, twice, or taken no times: the same sum written differently
    for t in [&[(1u32, 1i128), (0, 1)][..], &[(0, 1), (0, 1)], &[(0, 0)]] {
        let mut m = module(1, vec![(array(Mode::Read), Some(body(&one)), vec![])]);
        m.functions[0].contract.needs = vec![s(t, 0)];
        if Module::read(&m.write()).is_some() { bad += 1; println!("ACCEPTED: a file with the sum {t:?}") }
    }
    // With a new fingerprint a changed file may be a module again, but then it is written exactly like that.
    for (k, m) in list.iter().chain([&("", module(1, vec![(array(Mode::Read), Some(body(&one)), vec![1, 2, 3])]))]).enumerate() {
        let inner = { let f = m.1.write(); f[..f.len() - 32].to_vec() };
        for i in 0..inner.len() { for v in 0..=255 { let mut f = inner.clone(); f[i] = v; let f = close(f); if let Some(m) = Module::read(&f) { if m.write() != f { bad += 1; println!("module {k}, byte {i} = {v}: read, but written differently") } let _ = m.check(); } } }
    }
    // The one rule everything rests on, against counting: if a reason is taken, the goal has to hold wherever the facts hold.
    let mut x = 0x9E3779B97F4A7C15u64;
    let mut below = |n: i128| { x ^= x << 13; x ^= x >> 7; x ^= x << 17; (x >> 20) as i128 % n };
    let (mut taken, mut tried, before) = (0, 0, bad);
    while taken < 20_000 && tried < 50_000_000 {
        tried += 1;
        let mut sum = |c: i128| { let t: Vec<(u32, i128)> = (0..3).map(|i| (i, below(7) - 3)).filter(|t| t.1 != 0).collect(); Sum { c: below(2 * c + 1) - c, t } };
        let facts: Vec<Sum> = (0..3).map(|_| sum(6)).collect();
        let mut goal = sum(6);
        let r = Reason { times: below(5) - 1, facts: (0..1 + below(3)).map(|_| (below(4) as u32, below(6) - 2)).collect() };
        // Half of the goals are made to fit, or nearly.
        if below(2) == 0 && r.times > 0 {
            let mut s = Sum::number(0);
            for (i, k) in &r.facts { if let Some(f) = facts.get(*i as usize) { s = s.plus(f, *k).unwrap() } }
            if s.t.iter().any(|t| t.1 % r.times != 0) { continue }
            goal = Sum { c: s.c.div_euclid(r.times) + below(3) - 1, t: s.t.iter().map(|t| (t.0, t.1 / r.times)).collect() };
        }
        if !holds(&facts, &goal, &r) { continue }
        taken += 1;
        let at = |s: &Sum, v: &[i128; 3]| s.c + s.t.iter().map(|t| t.1 * v[t.0 as usize]).sum::<i128>();
        'all: for a in -7..8 { for b in -7..8 { for c in -7..8 { let v = [a, b, c]; if facts.iter().all(|f| at(f, &v) >= 0) && at(&goal, &v) < 0 { bad += 1; println!("ACCEPTED: {goal:?} from {facts:?} by {r:?}, but not at {v:?}"); break 'all } } } }
        if bad > before + 20 { break }
    }
    println!("{taken} reasons taken of {tried}, each counted out");
    println!("{} hostile modules, {} harmless ones, {bad} wrong", list.len(), twins.len());
    std::process::exit((bad > 0) as i32)
}
