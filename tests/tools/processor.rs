//! The processor as judge of the reader: runs single instructions and compares what they did with what the reader says.
//! usage: processor NUMBER [SEED]        x86-64 Linux with AVX2
//! Memory is placed so that one byte more, before or behind, would be a fault. If the reader says "reads", it is read-only.
use canary::{check::*, x86::decode};
use std::{arch::global_asm, collections::BTreeMap, ffi::c_void};
extern "C" {
    fn mmap(a: *mut c_void, n: usize, p: i32, f: i32, d: i32, o: i64) -> *mut c_void;
    fn mprotect(a: *mut c_void, n: usize, p: i32) -> i32;
    fn sigaction(s: i32, a: *const Action, o: *mut c_void) -> i32;
    fn sigaltstack(a: *const Alt, o: *mut c_void) -> i32;
    fn enter(code: *const u8);
    fn leave_();
    fn jumped();
    static mut JUMPED: u64;
    static mut IN: [u64; 17];
    static mut OUT: [u64; 17];
}
#[repr(C)] struct Action { handler: usize, mask: [u64; 16], flags: i32, restorer: usize }
#[repr(C)] struct Alt { sp: *mut c_void, flags: i32, size: usize }
global_asm!(r#"
.bss
.balign 16
.global IN
IN: .skip 136
.global OUT
OUT: .skip 136
HOST: .skip 64
.global JUMPED
JUMPED: .skip 8
.text
.global enter
enter:
  push rbx; push rbp; push r12; push r13; push r14; push r15
  mov [rip+HOST], rsp
  push qword ptr [rip+IN+128]; popfq
  mov [rip+HOST+8], rdi
  mov rax,[rip+IN]; mov rcx,[rip+IN+8]; mov rdx,[rip+IN+16]; mov rbx,[rip+IN+24]
  mov rsp,[rip+IN+32]; mov rbp,[rip+IN+40]; mov rsi,[rip+IN+48]; mov rdi,[rip+IN+56]
  mov r8,[rip+IN+64]; mov r9,[rip+IN+72]; mov r10,[rip+IN+80]; mov r11,[rip+IN+88]
  mov r12,[rip+IN+96]; mov r13,[rip+IN+104]; mov r14,[rip+IN+112]; mov r15,[rip+IN+120]
  jmp qword ptr [rip+HOST+8]
.global jumped
jumped:
  mov qword ptr [rip+JUMPED], 1
.global leave_
leave_:
  mov [rip+OUT],rax; mov [rip+OUT+8],rcx; mov [rip+OUT+16],rdx; mov [rip+OUT+24],rbx
  mov [rip+OUT+32],rsp; mov [rip+OUT+40],rbp; mov [rip+OUT+48],rsi; mov [rip+OUT+56],rdi
  mov [rip+OUT+64],r8; mov [rip+OUT+72],r9; mov [rip+OUT+80],r10; mov [rip+OUT+88],r11
  mov [rip+OUT+96],r12; mov [rip+OUT+104],r13; mov [rip+OUT+112],r14; mov [rip+OUT+120],r15
  mov rsp,[rip+HOST]
  pushfq; pop qword ptr [rip+OUT+128]
  cld
  pop r15; pop r14; pop r13; pop r12; pop rbp; pop rbx
  ret
"#, options());
static mut FAULT: i32 = 0;
static mut INSIDE: bool = false;
static mut WHAT: String = String::new();
extern "C" fn on_fault(s: i32, _: *mut c_void, ctx: *mut u64) { unsafe { if !INSIDE { eprintln!("the test itself failed {}", *&raw const WHAT); std::process::abort() } FAULT = s; *ctx.add(5 + 16) = leave_ as *const () as u64; } }
struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 { self.0 ^= self.0 << 13; self.0 ^= self.0 >> 7; self.0 ^= self.0 << 17; self.0.wrapping_mul(0x2545F4914F6CDD1D) }
    fn below(&mut self, n: u64) -> u64 { (self.next() >> 20) % n }
    fn value(&mut self) -> u64 { let v = self.next(); match self.below(8) { 0 => v & 0xff, 1 => v & 0xffff, 2 => v & 0xffff_ffff, 3 => self.below(4), 4 => (v as i64 >> 56) as u64, 5 => 1 << self.below(64), 6 => (1u64 << self.below(64)).wrapping_sub(1), _ => v } }
}
#[derive(Clone, Copy, PartialEq, Debug)]
enum Val { Known(u64), Most(u64) }
use Val::*;
fn mask(w: u32) -> u64 { if w >= 64 { u64::MAX } else { (1 << w) - 1 } }
struct Model<'a> { r: [Val; 34], flags: Option<(Val, Val, u32, bool)>, mem: &'a dyn Fn(u64, u32) -> u64 }
impl Model<'_> {
    fn lin(&self, e: &Lin) -> Val {
        let mut v = (e.c as u64).wrapping_add(if e.here { 0x10_0000_0800 } else { 0 });
        for (r, k) in e.t { if k != 0 { match self.r[r as usize] { Known(x) => v = v.wrapping_add(x.wrapping_mul(k as u64)), Most(m) => return if k == 1 && e.t.iter().all(|t| t.1 == 0 || t.0 == r) && e.c == 0 { Most(m) } else { Most(u64::MAX) } } } }
        Known(v)
    }
    fn cut(v: Val, w: u32) -> Val { match v { Known(v) => Known(v & mask(w)), Most(m) => Most(m.min(mask(w))) } }
    fn run(&mut self, ops: &[Op]) {
        for op in ops {
            match *op {
                Op::Set(r, e, w) => self.r[r as usize] = Self::cut(self.lin(&e), w),
                Op::Any(r, m) => self.r[r as usize] = Most(m),
                Op::Split(r, e, w, k, p) => self.r[r as usize] = match Self::cut(self.lin(&e), w) {
                    Known(v) => Known(match p { Part::Shift => v >> k, Part::Low => v & mask(k), Part::Align => v & !mask(k), Part::Signed => ((v << (64 - w)) as i64 >> (64 - w) >> k) as u64 & mask(w) }),
                    Most(m) => Most(match p { Part::Shift => m >> k, Part::Low => m.min(mask(k)), Part::Align => m, Part::Signed => mask(w) }),
                },
                Op::Sign(r, e, w, to) => self.r[r as usize] = match self.lin(&e) { Known(v) => Known(((v << (64 - w)) as i64 >> (64 - w)) as u64 & mask(to)), _ => Most(mask(to)) },
                Op::Bits(r, a, b, w, j) => self.r[r as usize] = match (Self::cut(self.lin(&a), w), Self::cut(self.lin(&b), w)) {
                    // The same register twice stands for instructions that only make a number smaller.
                    (Known(x), Known(y)) if a != b => Known(match j { Join::And => x & y, Join::Or => x | y, Join::Xor => x ^ y }),
                    (Known(a) | Most(a), Known(b) | Most(b)) => Most(match j { Join::And => a.min(b), _ => a.saturating_add(b).min(mask(w)) }),
                },
                Op::Times(r, a, b, w) => self.r[r as usize] = match (self.lin(&a), self.lin(&b)) { (Known(a), Known(b)) => Known(a.wrapping_mul(b) & mask(w)), _ => Most(mask(w)) },
                Op::Find(r, e, w, d) => self.r[r as usize] = match Self::cut(self.lin(&e), w) { Known(0) => Most(if d { w as u64 } else { u64::MAX }), Known(v) => Most(63 - v.leading_zeros() as u64), _ => Most(mask(w)) },
                Op::Load(r, a, n, s) => self.r[r as usize] = match self.lin(&a) { Known(a) => { let v = (self.mem)(a, n); let k = 64 - 8 * n; Known(if s == 0 { v } else { ((v << k) as i64 >> k) as u64 & mask(s) }) } _ => Most(u64::MAX) },
                Op::Flags(a, b, w, f) => self.flags = Some((Self::cut(self.lin(&a), w), Self::cut(self.lin(&b), w), w, f)),
                Op::NoFlags => self.flags = None,
                Op::Pick(r, c, a, b, w) => self.r[r as usize] = match self.holds(c) { Some(t) => Self::cut(self.lin(if t { &a } else { &b }), w), None => Most(mask(w)) },
                Op::Divide(q, r, a, b, w) => { let (x, y) = (Self::cut(self.lin(&a), w), Self::cut(self.lin(&b), w)); if let (Known(x), Known(y)) = (x, y) { self.r[q as usize] = Known(x / y); self.r[r as usize] = Known(x % y) } else { self.r[q as usize] = Most(u64::MAX); self.r[r as usize] = Most(u64::MAX) } }
                _ => {}
            }
        }
    }
    fn holds(&self, c: Cond) -> Option<bool> {
        let (Known(x), Known(y), w, full) = self.flags? else { return None };
        let s = |v: u64| (v << (64 - w)) as i64;
        use Cond::*;
        if !full && !matches!(c, Eq | Ne) { return None }
        Some(match c { Eq => x == y, Ne => x != y, Below => x < y, BelowEq => x <= y, Above => x > y, AboveEq => x >= y, Less => s(x) < s(y), LessEq => s(x) <= s(y), Greater => s(x) > s(y), GreaterEq => s(x) >= s(y), Minus if y == 0 => s(x) < 0, Plus if y == 0 => s(x) >= 0, _ => return None })
    }
}
fn sample(r: &mut Rng) -> Vec<u8> {
    let mut b = vec![];
    match r.below(10) {
        0..=5 => {
            for (p, q) in [(0x66, 15), (0xf2, 8), (0xf3, 12), (0xf0, 4)] { if r.below(100) < q { b.push(p) } }
            if r.below(2) == 0 { b.push(0x40 + r.below(16) as u8) }
            if r.below(2) == 0 { b.push(0x0f); if r.below(3) == 0 { b.push(if r.below(2) == 0 { 0x38 } else { 0x3a }) } }
        }
        6 | 7 => b.extend([0xc5, r.next() as u8 | if r.below(2) == 0 { 0x78 } else { 0 }]),
        _ => b.extend([0xc4, (r.below(8) as u8) << 5 | 1 + r.below(3) as u8, r.next() as u8 | if r.below(2) == 0 { 0x78 } else { 0 }]),
    }
    for _ in 0..12 { b.push(if r.below(3) == 0 { [0, 1, 4, 0x80, 0xff][r.below(5) as usize] } else { r.next() as u8 }) }
    b
}
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let n: usize = a[1].parse().unwrap();
    let mut r = Rng(a.get(2).map_or(1, |s| s.parse().unwrap()) * 0x9E3779B97F4A7C15 | 1);
    unsafe {
        let alt = Box::leak(vec![0u8; 1 << 16].into_boxed_slice());
        sigaltstack(&Alt { sp: alt.as_mut_ptr().cast(), flags: 0, size: 1 << 16 }, std::ptr::null_mut());
        for s in [4, 5, 7, 8, 11] { sigaction(s, &Action { handler: on_fault as *const () as usize, mask: [0; 16], flags: 0x4 | 0x0800_0000 | 0x4000_0000, restorer: 0 }, std::ptr::null_mut()); }
        let code = mmap(0x10_0000_0000usize as *mut c_void, 8192, 7, 0x22 | 0x10, -1, 0) as *mut u8;
        let area = mmap(0x20_0000_0000usize as *mut c_void, 4096 * 12, 0, 0x22 | 0x10, -1, 0) as *mut u8;
        let page = |i: usize| area.add(4096 * i);
        let stack = page(9);
        mprotect(stack.cast(), 4096, 3);
        let mut count = BTreeMap::<&str, usize>::new();
        let mut shown = 0;
        let mut kinds = std::collections::BTreeSet::new();
        let mut done = 0;
        while done < n {
            let mut b = sample(&mut r);
            let mut ops = vec![];
            let Some(len) = decode(&b, 0, &mut ops) else { *count.entry("not read").or_default() += 1; continue };
            // Jumps go somewhere near, where a different way out waits. The code stands in the middle of its page.
            let goal = |ops: &[Op]| ops.iter().find_map(|o| match *o { Op::Jump(_, to) | Op::Go(to) => Some(to), _ => None });
            if let Some(to) = goal(&ops) {
                if to.abs() > 1000 { let d = r.below(400) as i32 - 200; b[len - 4..len].copy_from_slice(&d.to_le_bytes()); ops.clear(); if decode(&b, 0, &mut ops) != Some(len) { continue } }
                let to = goal(&ops).unwrap();
                if to > -16 && to < len as i64 + 16 { continue }
            }
            if ops.iter().any(|o| matches!(o, Op::Call(_) | Op::Return)) || ops.iter().any(|o| matches!(o, Op::Needs(f) if f & !3 != 0)) { continue }
            // The addresses, before the instruction changes registers. Stack instructions have their own place.
            let mem: Vec<(Lin, u32, bool, u32)> = ops.iter().filter_map(|o| match *o { Op::Load(_, a, s, _) => Some((a, s, false, 1)), Op::Store(a, s, _) => Some((a, s, true, 1)), Op::Atomic(a, s) => Some((a, s, true, s)), Op::Touch { at, size, write, align } => Some((at, size, write, align)), Op::Span(a, _, u, w) => Some((a, u, w, 1)), _ => None }).collect();
            if mem.iter().any(|m| m.0.here) { *count.entry("counted from itself, not run").or_default() += 1; continue }
            done += 1;
            let mut regs: [u64; 16] = std::array::from_fn(|_| r.value());
            if ops.iter().any(|o| matches!(o, Op::Zero(..))) { regs[2] = 0; }
            regs[4] = stack as u64 + 2048 + 8 * r.below(8);
            let span = ops.iter().any(|o| matches!(o, Op::Span(..)));
            if span { regs[1] = r.below(20) }
            let stack_op = mem.iter().all(|m| m.0.t[0].0 == 4 && m.0.t[1].1 == 0) && !mem.is_empty() || matches!(ops.first(), Some(Op::Set(4, ..)));
            let write = mem.iter().any(|m| m.2);
            let mut fits = true;
            let size = if span { regs[1] as u32 * mem[0].1 } else { mem.first().map_or(0, |m| m.1) };
            let low = r.below(2) == 0;
            // Pages 1 and 5 hold data, all around them is forbidden.
            let home = page(1) as u64 + if low { 0 } else { 4096 - size as u64 };
            if !stack_op {
                let mut places = vec![];
                for (k, m) in mem.iter().enumerate() { if !places.iter().any(|p: &(Lin, u64)| p.0 == m.0) { let h = if k == 0 { home } else { page(5) as u64 + 4096 - size as u64 }; if places.is_empty() || span { places.push((m.0, h)) } else { fits = false } } }
                for (e, h) in places {
                    let (x, k) = e.t[0];
                    let (y, l) = e.t[1];
                    let want = h.wrapping_sub(e.c as u64);
                    if k == 0 && l == 0 { fits = false; continue }
                    if l != 0 && k != 0 && x == y { if want % (1 + l as u64) == 0 { regs[x as usize] = want / (1 + l as u64) } else { fits = false } }
                    else if k != 0 && x != 4 { if l == 0 || y != x { regs[x as usize] = want.wrapping_sub(regs[y as usize].wrapping_mul(l as u64)) } }
                    else if l != 0 { let rest = want.wrapping_sub(if k != 0 { regs[x as usize] } else { 0 }); if rest % l as u64 == 0 { regs[y as usize] = rest / l as u64 } else { fits = false } }
                }
                // Did it work out for all of them?
                let at = |e: &Lin| e.t.iter().fold(e.c as u64, |v, t| v.wrapping_add(regs[t.0 as usize].wrapping_mul(t.1 as u64)));
                fits &= mem.iter().all(|m| { let a = at(&m.0); (a >= page(1) as u64 && a + size as u64 <= page(2) as u64) || (a >= page(5) as u64 && a + size as u64 <= page(6) as u64) });
                fits &= mem.iter().all(|m| at(&m.0) % m.3 as u64 == 0 || m.3 <= 1);
            } else {
                mprotect(stack.cast(), 4096, 3);
                for i in 0..512 { *(stack as *mut u64).add(i) = r.value() }
                let sp = regs[4] as i64 - stack as i64;
                fits = mem.iter().all(|m| (0..4000).contains(&(sp + m.0.c)) && (sp + m.0.c) % m.3 as i64 == 0);
            }
            if ops.iter().any(|o| matches!(o, Op::Zero(..))) && regs[2] != 0 { fits = false }
            if !fits { *count.entry("no such address, not run").or_default() += 1; continue }
            if matches!(ops[..], [Op::Set(4, Lin { t: [(5, 1), _], c: 0, .. }, 64), Op::Load(5, ..), _]) { regs[5] = stack as u64 + 1024 }
            for p in [1, 5] { mprotect(page(p).cast(), 4096, 3); for i in 0..512 { *(page(p) as *mut u64).add(i) = r.value() } }
            let before = |a: u64, s: u32| { let mut v = 0; for i in 0..s as u64 { v |= (*((a + i) as *const u8) as u64) << (8 * i) } v };
            // The flags on entry are those of a comparison, computed here and not taken from the reader.
            let (x, y) = (r.value(), if r.below(3) == 0 { regs[0] } else { r.value() });
            let (y, x) = if r.below(4) == 0 { (x, x) } else { (y, x) };
            let d = x.wrapping_sub(y);
            let entry = (x < y) as u64 | ((d == 0) as u64) << 6 | (d >> 63) << 7 | ((x ^ y) & (x ^ d)) >> 63 << 11 | ((d as u8).count_ones() as u64 & 1 ^ 1) << 2 | (x & 15 < y & 15) as u64 * 16;
            let mut m = Model { r: std::array::from_fn(|i| if i < 16 { Known(regs[i]) } else { Most(u64::MAX) }), flags: Some((Known(x), Known(y), 64, true)), mem: &before };
            if let Some(Op::Divide(_, _, _, y, w)) = ops.iter().find(|o| matches!(o, Op::Divide(..))) {
                // The divisor may come from memory; skip zeros.
                let mut t = Model { r: m.r, flags: m.flags, mem: &before };
                t.run(&ops[..ops.iter().position(|o| matches!(o, Op::Divide(..))).unwrap()]);
                if !matches!(Model::cut(t.lin(y), *w), Known(v) if v != 0) { continue }
            }
            WHAT = format!("{ops:?} {regs:x?}");
            m.run(&ops);
            if !write { for p in [1, 5] { mprotect(page(p).cast(), 4096, 1); } }
            let code = code.add(2048);
            std::ptr::copy_nonoverlapping(b.as_ptr(), code, len);
            // jmp [rip+0]; address
            let mut j = vec![0xff, 0x25, 0, 0, 0, 0];
            j.extend((leave_ as *const () as u64).to_le_bytes());
            std::ptr::copy_nonoverlapping(j.as_ptr(), code.add(len), j.len());
            // What the reader says about where it goes on, with the flags before the jump
            let jump = ops.iter().find_map(|o| match *o { Op::Jump(c, to) => Some((m.holds(c), to)), Op::Go(to) => Some((Some(true), to)), _ => None });
            if let Some((_, to)) = jump { j[6..].copy_from_slice(&(jumped as *const () as u64).to_le_bytes()); std::ptr::copy_nonoverlapping(j.as_ptr(), code.offset(to as isize), j.len()); }
            JUMPED = 0;
            IN[..16].copy_from_slice(&regs);
            IN[16] = 0x202 | entry;
            FAULT = 0;
            INSIDE = true;
            enter(code);
            INSIDE = false;
            *count.entry("run").or_default() += 1;
            let mut wrong = String::new();
            if let Some((Some(t), _)) = jump { *count.entry("jumps").or_default() += 1; if (JUMPED == 1) != t { wrong = format!("jumped: {}", JUMPED == 1) } }
            if FAULT != 0 { wrong = format!("signal {FAULT}") }
            else {
                for i in 0..16 {
                    let v = OUT[i];
                    match m.r[i] { Known(k) if k != v => wrong += &format!(" r{i} is {v:x}, not {k:x}"), Most(k) if v > k => wrong += &format!(" r{i} is {v:x}, more than {k:x}"), _ => {} }
                }
                let f = OUT[16];
                let (cf, zf, sf, of) = (f & 1 != 0, f >> 6 & 1 != 0, f >> 7 & 1 != 0, f >> 11 & 1 != 0);
                use Cond::*;
                for (c, t) in [(Eq, zf), (Ne, !zf), (Below, cf), (AboveEq, !cf), (BelowEq, cf || zf), (Above, !cf && !zf), (Minus, sf), (Plus, !sf), (Less, sf != of), (GreaterEq, sf == of), (LessEq, zf || sf != of), (Greater, !zf && sf == of)] {
                    if m.holds(c).is_some_and(|x| x != t) { wrong += &format!(" {c:?} is {t}") }
                }
                let touched = ops.iter().any(|o| matches!(o, Op::Flags(..) | Op::NoFlags));
                if !touched && (f ^ IN[16]) & 0x8d5 != 0 { wrong += " flags changed" }
            }
            if wrong.is_empty() { kinds.insert(b[..len.min(4)].to_vec()); } else {
                *count.entry("WRONG").or_default() += 1;
                shown += 1;
                if shown <= 40 { println!("{} {wrong}\n    {ops:?}", b[..len].iter().map(|b| format!("{b:02x}")).collect::<String>()) }
            }
        }
        println!("{count:?}, {} different beginnings", kinds.len());
    }
}
