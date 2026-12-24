#!/usr/bin/env python3
"""Do the tests notice a mistake in the part that has to be right? Breaks one rule at a time in a copy, builds it, and runs the
tests until one fails.
usage: mutants.py OBJECT.o [WORK FOLDER] [RUNNER...]     OBJECT.o: tests/corpus/corpus.c compiled for x86-64
RUNNER: how to run single ARM64 instructions, for example: qemu-aarch64 runner (see tests/tools/runner.c)"""
import os, shutil, subprocess, sys, time
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
obj, work, runner = os.path.abspath(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else '/tmp/mutants', sys.argv[3:]
C, X, A, M = 'src/check.rs', 'src/x86.rs', 'src/arm.rs', 'src/module.rs'
LIST = [
 # The rules
 (C, 'if k < 0 { return None }', 'if false { return None }', 'a reason may take facts a negative number of times'),
 (C, 's.is_number() && s.c > -r.times', 's.is_number()', 'the rest of a reason is not looked at'),
 (C, 's.is_number() && s.c > -r.times', 's.is_number() && s.c >= -r.times', 'the rest of a reason may be one too small'),
 (C, 's.is_number() && s.c > -r.times', 's.c > -r.times', 'names may be left over in a reason'),
 (C, 'if !self.knows(fact) || !holds(&self.s.facts, fact, r) { return false }', '', 'conclusions on the way are believed'),
 (C, 'if self.follows(&goal, &p) { Ok(()) } else { self.no(Why::WrongReason) }', '{ let _ = self.follows(&goal, &p); Ok(()) }', 'reasons are asked for, but not checked'),
 (C, 'self.show(&offset)?;\n        self.show(&rest)?;\n        if align > 1', 'self.show(&rest)?;\n        if align > 1', 'an address may be below its memory'),
 (C, 'self.show(&offset)?;\n        self.show(&rest)?;\n        if align > 1', 'self.show(&offset)?;\n        if align > 1', 'an address may be above its memory'),
 (C, 'r.bytes.sub(&offset).and_then(|x| x.shift(-(size as i128)))', 'r.bytes.sub(&offset).and_then(|x| x.shift(-1))', 'only the first byte has to be inside'),
 (C, 'self.show(&offset)?;\n                self.show(&rest)?;\n            }', 'self.show(&offset)?;\n            }', 'repeated moves may be too long'),
 (C, '(_, _, true) | (Mode::Read, true, _) => return self.no(Why::Permission),', '(_, _, true) => return self.no(Why::Permission),', 'what may be read may be written'),
 (C, 'if align < size || size > 8 { return self.no(Why::Aligned) }', '{}', 'shared memory in any way'),
 (C, 'else { (1 << 64) - 1 });', 'else { (1 << w) - 1 });', 'a bit search with a source of 0 gives a number below 2^w'),
 (C, 'if !self.sum(v)?.same_word(self.frame.start.regs[r as usize].as_ref().unwrap_or(&Sum::default())) { return self.no(Why::Kept) }', 'let _ = v;', 'registers of the caller are not given back'),
 (C, 'if self.stack()? != 0 { return self.no(Why::Stack) }\n        for &r', 'for &r', 'the stack pointer is not given back'),
 (C, 'to > if write { 0 } else { self.m.pushed as i128 }', 'to > self.m.pushed as i128', 'the address to return to may be written'),
 (C, 'from < (sp - self.m.red) as i128 || ', '', 'memory below the stack pointer may be used'),
 (C, 'if sp > 0 || -sp > self.body.stack || ', 'if sp > 0 || ', 'more stack than is said'),
 (C, 'self.s.slots.retain(|s| s.at >= sp - self.m.red);', '', 'what stands below the stack pointer is remembered'),
 (C, 'if let Ok(at) = self.reach(&a, size, true, n, false)? {\n                    self.forget(at, size as i64);', 'if let Ok(at) = self.reach(&a, size, true, n, false)? {', 'old values in the stack are not forgotten'),
 (C, 'if f >= self.which { return self.no(Why::CallOrder) }', '', 'functions may call later ones and themselves'),
 (C, 'if self.called != b.calls.len() { return self.no(Why::CallUnknown) }', '', 'the list of calls may name other places'),
 (C, 'for n in &c.needs { let g = self.sum(own(n, &names))?; self.show(&g)? }', '', 'what a called function needs is not checked'),
 (C, 'if deep - sp + pushed > self.body.stack { return self.no(Why::Stack) }', '', 'the stack of called functions is not counted'),
 (C, 'for g in &self.contract.gives.clone() { let g = self.sum(g.replace(|n| names.get(n as usize).cloned()))?; self.show(&g)? }', '', 'promises about the result are not checked'),
 (C, 'for (r, v) in &l.regs {\n            let have', 'for (r, v) in l.regs.iter().take(0) {\n            let have', 'registers at a landing are believed'),
 (C, 'for f in &l.facts { let g = self.sum(at(f))?; self.show(&g)?; shown.push(g) }', 'for f in &l.facts { let g = self.sum(at(f))?; shown.push(g) }', 'facts at a landing are believed'),
 (C, 'self.same(&have, &v)?;\n        }\n        let known', '}\n        let known', 'values in the stack at a landing are believed'),
 (C, 'if !falls || l.rank.is_empty() { return self.no(Why::NotEnding) }', '', 'any promise to end is believed'),
 (C, 'Op::Needs(f) => { self.features |= f; if self.features & !self.body.features != 0 { return self.no(Why::Feature) } }', 'Op::Needs(_) => {}', 'features of the processor are not asked for'),
 # Repairs after the first reviews
 (C, 'if (self.m.decode)(&self.body.code, self.at, &mut alloc::vec![]) != Some(self.m.call) { return self.no(Why::CallUnknown) }', '', 'repaired: a short jump may stand where a loader writes a distance'),
 (C, 'if self.at + n > next { return self.no(Why::Landings) }', '', 'repaired: an instruction may reach across a landing'),
 (C, 'self.features |= b.features;', '', 'repaired: what a called function needs is not said'),
 (C, 'None => { if self.body.ends { return self.no(Why::NotEnding) } 4096 }', 'None => 4096', 'repaired: a given function is taken to end'),
 (C, 'if floats > 8 { return None }', '', 'repaired: any number of fractions'),
 (C, 'Kind::Fraction(4 | 8) => {', 'Kind::Fraction(_) => {', 'repaired: fractions of any width'),
 (C, 'if !c.gives.is_empty() && !matches!(c.output, Some(Kind::Number(..))) { return None }', '', 'repaired: a promise about a result that is no number'),
 (C, 'self.show(&a)?; w as i128 - 1 }\n                    _ => FULL,', 'self.show(&a)?; w as i128 - 1 }\n                    _ => w as i128,', 'repaired: lzcnt of 0 is taken to be known everywhere'),
 (M, 'if v.is_none() { self.0.at = usize::MAX }', '', 'repaired: an answer that cannot be read counts as none'),
 (C, 'if !b.code[covered..b.landings[i].at].iter().all(|b| *b == self.m.fill) { return self.no(Why::Padding) }', '', 'code nobody looked at may stay'),
 (C, 'if !(from <= to && to <= 0) || from < -b.stack ||', 'if !(from <= to && to <= 0) ||', 'lent memory of the stack below what is said'),
 (C, 'if known.is_some() { known }', 'if false { known }', 'EQUAL: a product of a division is not recognised'),
 (C, 'Join::Xor => vec![x.add(&y).and_then(|s| s.sub(&v))]', 'Join::Xor => vec![x.sub(&v)]', 'exclusive or does not make larger'),
 (C, 'if c.among(bits) != Some(false) { return Ok(Vec::new()) }', '', 'a second comparison always tells about the first'),
 (C, 'let less = self.sum(d.shift(-1))?.tight();', 'let less = d.clone().tight();', 'a number that stays the same counts as falling'),
 (C, 'if let Some(r) = self.m.link { self.s.regs[r as usize] = None }', '', 'ARM64: a call leaves x30 as it was'),
 (C, '|| sp & (self.m.level - 1) != 0', '', 'ARM64: the stack pointer is any number'),
 # The reader for x86-64
 (X, '[Unknown, Unknown, Below, AboveEq,', '[Unknown, Unknown, AboveEq, Below,', 'jb and jae the wrong way round'),
 (X, 'Less, GreaterEq, LessEq, Greater]', 'Less, GreaterEq, Less, Greater]', 'jle is read as jl'),
 (X, '0 => { let s = plus(d, 1, v); out.push(Op::Flags(s, zero, w, false));', '0 => { let s = plus(d, 1, v); out.push(Op::Flags(s, zero, w, true));', 'after an addition the flags are taken for a comparison'),
 (X, 'out.push(Op::Flags(d, v, w, true)); write(&c, m, plus(d, -1, v), w, rex, out)? }', 'write(&c, m, plus(d, -1, v), w, rex, out)? }', 'a subtraction leaves the flags'),
 (X, 'e.t[1] = (index, 1 << (s >> 6))', 'e.t[1] = (index, 1 << (s >> 6 & 1))', 'indices times 4 and 8 are read as 1 and 2'),
 (X, 'Place::Mem(e) => out.push(Op::Store(fix(e, c.at), w / 8, if high { None } else { Some(reg(g)) })),', 'Place::Mem(e) => out.push(Op::Store(fix(e, c.at), w / 8, if high { None } else { Some(reg(0)) })),', 'always the first register is stored'),
 (X, 'Row(1, 0, 0x10, 0x10, V, UN)', 'Row(1, 0, 0x10, 0x10, D, UN)', 'movups reads four bytes'),
 (X, 'Row(1, 0, 0x5a, 0x5a, H, UN)', 'Row(1, 0, 0x5a, 0x5a, Q4, UN)', 'cvtps2pd reads less than it does'),
 (X, '(5, Some(k)) if k < w => out.push(Op::Split(T, d, w, k, Part::Shift))', '(5, Some(k)) if k < w => out.push(Op::Split(T, d, w, k + 1, Part::Shift))', 'shr moves one bit further'),
 (X, 'o < 0xa8 { out.push(Op::Span(reg(6), reg(1), n as u32, false));', 'o < 0xa8 {', 'rep movs reads without being looked at'),
 # The reader for ARM64
 (A, '[Eq, Ne, AboveEq, Below,', '[Eq, Ne, Below, AboveEq,', 'ARM64: b.cs and b.cc the wrong way round'),
 (A, 'let d = signed(f(15, 7), 7) * one as i64;', 'let d = signed(f(15, 7), 7) * 8;', 'ARM64: pairs of vectors are at the wrong place'),
 (A, '2 if s + 1 == r =>', '2 if s + 1 == w - r =>', 'ARM64: my own slip with shifts, once more'),
 (A, 'fn vector(v: u32, out: &mut Vec<Op>) -> Option<()> { if let Some(r) = held(v & 31) { out.push(Op::Any(r, ALL)) } Some(()) }', 'fn vector(_: u32, _: &mut Vec<Op>) -> Option<()> { Some(()) }', "ARM64: the caller's vectors may be changed"),
 (A, 'Op::Also(cond, a, y, w, all, f(0, 4) as u8)', 'Op::Also(cond, a, y, w, all, 0)', 'ARM64: ccmp without its four bits'),
 (A, 'when(!load || rt != t2)?;', '', 'ARM64: a pair into one register'),
 # The file
 (M, 'if k == 0 || t.last().is_some_and(|l| l.0 >= x) { return None }', '', 'two ways to write the same sum'),
 (M, 'if r.at == n { Some(m) } else { None }', 'Some(m)', 'something may stand behind the last function'),
 (M, 'if file[n..] != sha256(&file[..n]) || ', 'if ', 'the fingerprint is not compared'),
]
shutil.rmtree(work, ignore_errors=True)
shutil.copytree(here, work, ignore=shutil.ignore_patterns('target', '.git'))
env = dict(os.environ, CARGO_TARGET_DIR=work + '/target')
def run(cmd, limit):
    try: return subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired: return None
ex = work + '/target/release/examples/'
TESTS = [('attack', [ex + 'attack'], 60), ('file', ['cargo', 'test', '--release', '-q'], 400), ('processor', [ex + 'processor', '200000', '7'], 200)]
if shutil.which('llvm-mc'): TESTS.append(('the comparison with LLVM', [sys.executable, 'tests/tools/readers_arm.py', '100000', '7'], 200))
if runner: TESTS.append(('arm', [ex + 'arm', '100000', '7'] + runner, 200))
TESTS.append(('hunt', [ex + 'hunt', obj, 'tests/corpus/corpus.json', '1500', '7'], 900))
def judge():
    b = run(['cargo', 'build', '--release', '--examples', '-q'], 900)
    if b is None or b.returncode: return 'does not build: ' + (b.stderr[:300] if b else '')
    for name, cmd, limit in TESTS:
        r = run(cmd, limit)
        if r is None: return f'noticed by {name} (did not end)'
        if r.returncode: return f'noticed by {name}'
    return 'NOT NOTICED'
only = os.environ.get('ONLY')
print('unchanged:', judge() if not only else 'not run', flush=True)
missed = 0
only = os.environ.get('ONLY')
for file, old, new, what in LIST:
    if only and only not in what: continue
    text = open(f'{here}/{file}').read()
    if old not in text: print(f'{file}: cannot be found any more: {what}'); missed += 1; continue
    open(f'{work}/{file}', 'w').write(text.replace(old, new, 1))
    t = time.time()
    r = judge()
    open(f'{work}/{file}', 'w').write(text)
    equal = what.startswith('EQUAL')
    missed += (r == 'NOT NOTICED') != equal
    print(f'{r}: {what} ({time.time() - t:.0f} s)', flush=True)
print(f'{len(LIST)} changes, {missed} not as expected')
sys.exit(missed > 0)
