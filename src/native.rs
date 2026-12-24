//! Runs checked functions. Every array stands against a page nobody may touch, so a mistake of the checker would be noticed.
//! The only part of Canary with `unsafe`: it needs memory that can run, and it jumps there.
use canary::{check::*, module::Module, sum::Sum};
use std::ffi::c_void;

#[cfg(unix)]
mod sys {
    use std::ffi::c_void;
    extern "C" { fn mmap(a: *mut c_void, n: usize, p: i32, f: i32, d: i32, o: i64) -> *mut c_void; fn mprotect(a: *mut c_void, n: usize, p: i32) -> i32; fn munmap(a: *mut c_void, n: usize) -> i32; }
    #[cfg(target_os = "linux")] const ANON: i32 = 0x22;
    #[cfg(not(target_os = "linux"))] const ANON: i32 = 0x1002;
    pub unsafe fn reserve(n: usize) -> *mut u8 { let p = mmap(std::ptr::null_mut(), n, 0, ANON, -1, 0); if p as isize == -1 { std::ptr::null_mut() } else { p as *mut u8 } }
    pub unsafe fn allow(p: *mut u8, n: usize, how: u8) -> bool { mprotect(p as *mut c_void, n, [0, 1, 3, 5][how as usize]) == 0 }
    pub unsafe fn release(p: *mut u8, n: usize) { munmap(p as *mut c_void, n); }
}
#[cfg(windows)]
mod sys {
    use std::ffi::c_void;
    #[link(name = "kernel32")] extern "system" { fn VirtualAlloc(a: *mut c_void, n: usize, t: u32, p: u32) -> *mut c_void; fn VirtualProtect(a: *mut c_void, n: usize, p: u32, o: *mut u32) -> i32; fn VirtualFree(a: *mut c_void, n: usize, t: u32) -> i32; }
    pub unsafe fn reserve(n: usize) -> *mut u8 { VirtualAlloc(std::ptr::null_mut(), n, 0x3000, 1) as *mut u8 }
    pub unsafe fn allow(p: *mut u8, n: usize, how: u8) -> bool { let mut o = 0; VirtualProtect(p as *mut c_void, n, [1, 2, 4, 0x20][how as usize], &mut o) != 0 }
    pub unsafe fn release(p: *mut u8, _: usize) { VirtualFree(p as *mut c_void, 0, 0x8000); }
}
const PAGE: usize = if cfg!(target_arch = "aarch64") { 65536 } else { 4096 };
fn pages(n: usize) -> usize { n.div_ceil(PAGE) * PAGE }

/// Memory between two pages nobody may touch. The end, or the start, is as close to one as the alignment allows.
pub struct Fenced { all: *mut u8, whole: usize, pub at: *mut u8, pub len: usize, inner: usize }
impl Fenced {
    pub fn new(len: usize, align: usize, at_end: bool) -> Fenced {
        let inner = pages(len.max(1));
        unsafe {
            let all = sys::reserve(inner + 2 * PAGE);
            assert!(!all.is_null() && sys::allow(all.add(PAGE), inner, 2), "no memory");
            let at = all.add(PAGE + if at_end { (inner - len) / align * align } else { 0 });
            Fenced { all, whole: inner + 2 * PAGE, at, len, inner }
        }
    }
    pub fn bytes(&mut self) -> &mut [u8] { unsafe { std::slice::from_raw_parts_mut(self.at, self.len) } }
    pub fn read_only(&mut self) { unsafe { sys::allow(self.all.add(PAGE), self.inner, 1); } }
    pub fn writable(&mut self) { unsafe { sys::allow(self.all.add(PAGE), self.inner, 2); } }
}
impl Drop for Fenced { fn drop(&mut self) { unsafe { sys::release(self.all, self.whole) } } }

/// Accepted functions in memory that can run and cannot be written.
pub struct Loaded { memory: Fenced, pub at: Vec<Option<usize>>, print: [u8; 32], size: usize }
/// What this processor has, in the bits the reader of instructions uses.
pub fn features() -> u32 {
    #[cfg(target_arch = "x86_64")]
    {
        let v2 = is_x86_feature_detected!("sse4.2") && is_x86_feature_detected!("ssse3") && is_x86_feature_detected!("popcnt");
        let v3 = v2 && is_x86_feature_detected!("avx2") && is_x86_feature_detected!("bmi1") && is_x86_feature_detected!("bmi2") && is_x86_feature_detected!("fma") && is_x86_feature_detected!("lzcnt") && is_x86_feature_detected!("movbe");
        v2 as u32 | (v3 as u32) << 1 | ((is_x86_feature_detected!("aes") && is_x86_feature_detected!("pclmulqdq")) as u32) << 2 | (is_x86_feature_detected!("sha") as u32) << 3
    }
    #[cfg(target_arch = "aarch64")]
    { use canary::arm::*; (if std::arch::is_aarch64_feature_detected!("lse") { LSE } else { 0 }) | (if std::arch::is_aarch64_feature_detected!("crc") { CRC } else { 0 }) | (if std::arch::is_aarch64_feature_detected!("aes") && std::arch::is_aarch64_feature_detected!("pmull") { AES } else { 0 }) | (if std::arch::is_aarch64_feature_detected!("sha2") { SHA } else { 0 }) }
}
pub const HERE: u8 = if cfg!(target_arch = "aarch64") { 2 } else { 1 };

impl Loaded {
    /// Checks the module and puts it into memory. `given`: addresses for the functions the module does not contain.
    pub fn new(m: &Module, given: &dyn Fn(&str) -> Option<usize>) -> Result<Loaded, String> {
        if m.machine != HERE { return Err("this module is for another kind of processor".into()) }
        // Windows writes below the stack pointer at any time, so nothing there belongs to the function: leave out the red zone.
        let checked = if cfg!(windows) { m.check_bare() } else { m.check() };
        checked.map_err(|(f, r)| format!("{}: {:?} at {:#x}", m.names.get(f).cloned().unwrap_or_default(), r.why, r.at))?;
        let mut image: Vec<u8> = vec![];
        let fill = canary::module::machine(m.machine).unwrap().fill;
        let mut at = vec![None; m.functions.len()];
        let mut stubs = vec![None; m.functions.len()];
        for (i, f) in m.functions.iter().enumerate() {
            let start = image.len().div_ceil(64) * 64;
            image.resize(start, fill);
            match &f.body {
                Some(b) => {
                    if b.features & !features() != 0 { return Err(format!("{} needs a newer processor", m.names[i])) }
                    image.extend(&b.code);
                    image.resize(start + b.data_at(), fill);
                    image.extend(&b.data);
                    at[i] = Some(start);
                }
                None => {
                    // A jump to the given address, which stands behind it.
                    let a = given(&m.names[i]).ok_or(format!("the function {} is not given", m.names[i]))?;
                    #[cfg(target_arch = "x86_64")] image.extend([0xff, 0x25, 2, 0, 0, 0, 0xcc, 0xcc]);
                    #[cfg(target_arch = "aarch64")] image.extend([0x5800_0050u32, 0xd61f_0200].iter().flat_map(|w| w.to_le_bytes()));
                    image.extend((a as u64).to_le_bytes());
                    stubs[i] = Some(start);
                }
            }
        }
        // Further than this a call on ARM64 does not reach.
        if image.len() > 1 << 26 { return Err("the module is larger than 64 MB".into()) }
        for (i, f) in m.functions.iter().enumerate() {
            let Some(b) = &f.body else { continue };
            for &(place, g) in &b.calls {
                let from = at[i].unwrap() + place;
                let to = at[g].or(stubs[g]).unwrap();
                distance(m.machine, &mut image[from..], to as i64 - from as i64);
            }
        }
        let mut memory = Fenced::new(image.len(), 64, false);
        memory.bytes().copy_from_slice(&image);
        unsafe {
            assert!(sys::allow(memory.at, pages(image.len()), 3));
            #[cfg(target_arch = "aarch64")] clear_cache(memory.at, image.len());
        }
        let base = memory.at as usize;
        let print = canary::module::sha256(&image);
        Ok(Loaded { memory, at: at.into_iter().map(|a| a.map(|a| base + a)).collect(), print, size: image.len() })
    }
    /// Is the code in memory still what was checked? Costs a SHA-256 of it.
    pub fn intact(&self) -> bool { canary::module::sha256(unsafe { std::slice::from_raw_parts(self.memory.at, self.size) }) == self.print }
}
/// The one place where bytes differ from the file: the distance of a call to another function. `b` starts with the call.
pub fn distance(machine: u8, b: &mut [u8], distance: i64) {
    if machine == 1 { b[1..5].copy_from_slice(&(distance as i32 - 5).to_le_bytes()) }
    else { let w = u32::from_le_bytes([b[0], b[1], b[2], b[3]]) & 0xfc00_0000 | (distance as i32 >> 2) as u32 & 0x03ff_ffff; b[..4].copy_from_slice(&w.to_le_bytes()) }
}
#[cfg(target_arch = "aarch64")]
unsafe fn clear_cache(p: *mut u8, n: usize) { extern "C" { fn __clear_cache(a: *mut c_void, b: *mut c_void); } __clear_cache(p as *mut c_void, p.add(n) as *mut c_void) }

/// An argument: a number, a fraction, or memory with its contents.
#[derive(Clone, Debug, PartialEq)]
pub enum Value { Number(u64), F32(f32), F64(f64), Memory(Vec<u8>) }
#[derive(Debug, PartialEq)]
pub enum Fault { /** The arguments do not keep the contract */ Contract(String), /** Something the checker had excluded */ Alarm(String), /** It took longer than allowed */ Time }
thread_local! { /** Microseconds a call may take on Linux; 0: any time */ pub static LIMIT: std::cell::Cell<i64> = const { std::cell::Cell::new(0) }; }
pub struct Ran { pub number: u64, pub fraction: f64, pub memory: Vec<Vec<u8>> }

/// Calls a function with its arrays fenced in, and looks afterwards whether it kept its promises.
pub fn call(l: &Loaded, m: &Module, which: usize, args: &[Value], free: &[u64], at_end: bool) -> Result<Ran, Fault> {
    let f = &m.functions[which];
    let c = &f.contract;
    let bad = |s: &str| Fault::Contract(s.to_string());
    if args.len() != c.inputs.len() || free.len() != c.free as usize { return Err(bad("the number of arguments")) }
    let mut names: Vec<i128> = vec![];
    for (a, k) in args.iter().zip(&c.inputs) {
        names.push(match (a, k) {
            (Value::Number(v), Kind::Number(w, s)) => { let k = 64 - w; if *s { ((v << k) as i64 >> k) as i128 } else { (v << k >> k) as i128 } }
            (Value::F32(_), Kind::Fraction(4)) | (Value::F64(_), Kind::Fraction(8)) | (Value::Memory(_), Kind::Memory { .. }) => 0,
            _ => return Err(bad("the kind of an argument")),
        });
    }
    names.extend(free.iter().map(|f| *f as i128));
    // Coefficients reach 2^100 and arguments 2^64, so a sum of them can pass 2^127. Exact or nothing: a wrap could turn a
    // length or a precondition that does not hold into one that seems to, and the function would run outside its contract.
    let value = |s: &Sum, n: &[i128]| -> Option<i128> { let mut v = s.c; for t in &s.t { v = v.checked_add(t.1.checked_mul(*n.get(t.0 as usize)?)?)? } Some(v) };
    if c.needs.iter().any(|n| value(n, &names).is_none_or(|v| v < 0)) { return Err(bad("what the contract needs does not hold")) }
    let mut memory: Vec<Fenced> = vec![];
    let (mut whole, mut parts) = ([0u64; 8], [0u64; 8]);
    let (mut i, mut j) = (0, 0);
    for (a, k) in args.iter().zip(&c.inputs) {
        match (a, k) {
            (Value::Number(v), _) => { whole[i] = *v; i += 1 }
            (Value::F32(v), _) => { parts[j] = v.to_bits() as u64; j += 1 }
            (Value::F64(v), _) => { parts[j] = v.to_bits(); j += 1 }
            (Value::Memory(b), Kind::Memory { element, bytes, mode }) => {
                if value(bytes, &names) != Some(b.len() as i128) { return Err(bad(&format!("memory of {} bytes where the contract says {:?}", b.len(), value(bytes, &names)))) }
                let mut x = Fenced::new(b.len(), *element as usize, at_end);
                x.bytes().copy_from_slice(b);
                if *mode == Mode::Read { x.read_only() }
                whole[i] = x.at as u64;
                i += 1;
                memory.push(x);
            }
            _ => unreachable!(),
        }
    }
    let body = f.body.as_ref().ok_or(bad("this function is not in the module"))?;
    // A stack of exactly the promised depth, with a pattern below it.
    let deep = body.stack as usize + 256;
    let mut stack = Fenced::new(deep + 512, 16, true);
    let top = (stack.at as usize + deep + 256) & !15;
    stack.bytes().fill(0xa5);
    let mut r = Registers { stack: top as u64, whole, parts, code: l.at[which].unwrap() as u64, out: 0, fraction: 0, kept: 0, sp: 0 };
    let fault = guarded(&mut r);
    if let Some(s) = fault { return Err(if s.starts_with("signal 14 ") { Fault::Time } else { Fault::Alarm(s) }) }
    if r.kept != 1 { return Err(Fault::Alarm("a register that must be kept was changed, or the stack pointer".into())) }
    let used = stack.bytes().iter().position(|b| *b != 0xa5).map_or(0, |p| (top - 16).saturating_sub(stack.at as usize + p));
    if used > body.stack as usize + 8 { return Err(Fault::Alarm(format!("{used} bytes of stack used, {} promised", body.stack))) }
    if let Some(Kind::Same(i)) = c.output {
        // The place of an input among the ordinary registers: fractions do not count.
        let k = c.inputs[..i as usize].iter().filter(|k| !matches!(k, Kind::Fraction(_))).count();
        if r.out != whole[k] { return Err(Fault::Alarm("another address came back than was given".into())) }
    }
    if let Some(Kind::Number(w, s)) = c.output {
        let k = 64 - w;
        names.push(if s { ((r.out << k) as i64 >> k) as i128 } else { (r.out << k >> k) as i128 });
        if c.gives.iter().any(|g| value(g, &names).is_none_or(|v| v < 0)) { return Err(Fault::Alarm("the result is not what the contract gives".into())) }
        r.out = if s { ((r.out << k) as i64 >> k) as u64 } else { r.out << k >> k };
    }
    let fraction = match c.output { Some(Kind::Fraction(4)) => f32::from_bits(r.fraction as u32) as f64, _ => f64::from_bits(r.fraction) };
    Ok(Ran { number: r.out, fraction, memory: memory.iter_mut().map(|m| { m.writable(); m.bytes().to_vec() }).collect() })
}
#[repr(C)]
struct Registers { stack: u64, whole: [u64; 8], parts: [u64; 8], code: u64, out: u64, fraction: u64, kept: u64, sp: u64 }

#[cfg(target_arch = "x86_64")]
std::arch::global_asm!(r#"
.text
.balign 16
canary_enter:
    push rbx; push rbp; push r12; push r13; push r14; push r15; push rdi
    mov [rdi+168], rsp
    mov rax, rdi
    movq xmm0,[rax+72]; movq xmm1,[rax+80]; movq xmm2,[rax+88]; movq xmm3,[rax+96]; movq xmm4,[rax+104]; movq xmm5,[rax+112]; movq xmm6,[rax+120]; movq xmm7,[rax+128]
    mov rsp,[rax]
    push rax
    push rax
    mov rdi,[rax+8]; mov rsi,[rax+16]; mov rdx,[rax+24]; mov rcx,[rax+32]; mov r8,[rax+40]; mov r9,[rax+48]
    mov r11,[rax+136]
    mov rbx,0x1111; mov rbp,0x2222; mov r12,0x3333; mov r13,0x4444; mov r14,0x5555; mov r15,0x6666
    mov r10,0xdead0bad0dead; mov rax,0xdead1bad1dead
    call r11
    pop r11
    mov [r11+144],rax
    movq [r11+152],xmm0
    xor ecx,ecx
    lea rdx,[rsp+8]
    cmp rdx,[r11]; jne 2f
    cmp rbx,0x1111; jne 2f
    cmp rbp,0x2222; jne 2f
    cmp r12,0x3333; jne 2f
    cmp r13,0x4444; jne 2f
    cmp r14,0x5555; jne 2f
    cmp r15,0x6666; jne 2f
    mov ecx,1
2:  mov [r11+160],rcx
    mov rsp,[r11+168]
    cld
    pop rdi; pop r15; pop r14; pop r13; pop r12; pop rbp; pop rbx
    ret
canary_leave:
    mov rsp,[rdi+168]
    cld
    pop rdi; pop r15; pop r14; pop r13; pop r12; pop rbp; pop rbx
    ret
"#);
#[cfg(target_arch = "aarch64")]
std::arch::global_asm!(r#"
.text
.balign 16
canary_enter:
    stp x29,x30,[sp,-176]!
    stp x19,x20,[sp,16]
    stp x21,x22,[sp,32]
    stp x23,x24,[sp,48]
    stp x25,x26,[sp,64]
    stp x27,x28,[sp,80]
    stp d8,d9,[sp,96]
    stp d10,d11,[sp,112]
    stp d12,d13,[sp,128]
    stp d14,d15,[sp,144]
    str x0,[sp,160]
    mov x9,sp
    str x9,[x0,168]
    mov x16,x0
    ldp d0,d1,[x16,72]
    ldp d2,d3,[x16,88]
    ldp d4,d5,[x16,104]
    ldp d6,d7,[x16,120]
    ldr x9,[x16]
    sub x9,x9,16
    mov sp,x9
    str x16,[sp]
    ldp x0,x1,[x16,8]
    ldp x2,x3,[x16,24]
    ldp x4,x5,[x16,40]
    ldp x6,x7,[x16,56]
    ldr x17,[x16,136]
    mov x19,0x1111
    mov x20,x19
    mov x21,x19
    mov x22,x19
    mov x23,x19
    mov x24,x19
    mov x25,x19
    mov x26,x19
    mov x27,x19
    mov x28,x19
    mov x29,x19
    fmov d8,x19
    fmov d9,x19
    fmov d10,x19
    fmov d11,x19
    fmov d12,x19
    fmov d13,x19
    fmov d14,x19
    fmov d15,x19
    blr x17
    ldr x16,[sp]
    str x0,[x16,144]
    str d0,[x16,152]
    mov x10,0
    mov x9,sp
    add x9,x9,16
    ldr x11,[x16]
    cmp x9,x11
    b.ne 2f
    mov x9,0x1111
    cmp x19,x9
    ccmp x20,x9,0,eq
    ccmp x21,x9,0,eq
    ccmp x22,x9,0,eq
    ccmp x23,x9,0,eq
    ccmp x24,x9,0,eq
    ccmp x25,x9,0,eq
    ccmp x26,x9,0,eq
    ccmp x27,x9,0,eq
    ccmp x28,x9,0,eq
    ccmp x29,x9,0,eq
    fmov x11,d8
    ccmp x11,x9,0,eq
    fmov x11,d9
    ccmp x11,x9,0,eq
    fmov x11,d10
    ccmp x11,x9,0,eq
    fmov x11,d11
    ccmp x11,x9,0,eq
    fmov x11,d12
    ccmp x11,x9,0,eq
    fmov x11,d13
    ccmp x11,x9,0,eq
    fmov x11,d14
    ccmp x11,x9,0,eq
    fmov x11,d15
    ccmp x11,x9,0,eq
    b.ne 2f
    mov x10,1
2:  str x10,[x16,160]
    mov x0,x16
canary_leave:
    ldr x9,[x0,168]
    mov sp,x9
    ldp x19,x20,[sp,16]
    ldp x21,x22,[sp,32]
    ldp x23,x24,[sp,48]
    ldp x25,x26,[sp,64]
    ldp x27,x28,[sp,80]
    ldp d8,d9,[sp,96]
    ldp d10,d11,[sp,112]
    ldp d12,d13,[sp,128]
    ldp d14,d15,[sp,144]
    ldp x29,x30,[sp],176
    ret
"#);
#[cfg(target_arch = "x86_64")]
extern "sysv64" { fn canary_enter(r: *mut Registers); fn canary_leave(); }
#[cfg(target_arch = "aarch64")]
extern "C" { fn canary_enter(r: *mut Registers); fn canary_leave(); }

/// Enters, and catches a fault if there is one. Faults are caught on Linux; elsewhere they end the program.
fn guarded(r: &mut Registers) -> Option<String> {
    #[cfg(target_os = "linux")]
    {
        use std::cell::Cell;
        thread_local! { static AT: Cell<*mut Registers> = const { Cell::new(std::ptr::null_mut()) }; static SIGNAL: Cell<(i32, u64)> = const { Cell::new((0, 0)) }; static READY: Cell<bool> = const { Cell::new(false) }; }
        #[repr(C)] struct Action { handler: usize, mask: [u64; 16], flags: i32, restorer: usize }
        #[repr(C)] struct Stack { sp: *mut c_void, flags: i32, size: usize }
        extern "C" { fn sigaction(s: i32, a: *const Action, o: *mut c_void) -> i32; fn sigaltstack(a: *const Stack, o: *mut c_void) -> i32; fn abort() -> !; fn setitimer(k: i32, a: *const [i64; 4], o: *mut c_void) -> i32; }
        // In the saved registers: general ones from word 5 on for x86-64, from word 23 on for ARM64.
        #[cfg(target_arch = "x86_64")] const PLACES: (usize, usize) = (5 + 8, 5 + 16);
        #[cfg(target_arch = "aarch64")] const PLACES: (usize, usize) = (23, 23 + 32);
        unsafe extern "C" fn caught(s: i32, info: *const u64, context: *mut u64) {
            let at = AT.get();
            if at.is_null() { if s == 14 { return } abort() }
            // The clock can ring before the way back is known. Then it is set again, to ring when the function runs.
            if (*at).sp == 0 { if s == 14 { setitimer(0, &[0, 0, 0, 50], std::ptr::null_mut()); return } abort() }
            SIGNAL.set((s, *info.add(2)));
            *context.add(PLACES.0) = at as u64;
            *context.add(PLACES.1) = canary_leave as *const () as u64;
        }
        unsafe {
            if !READY.get() {
                let b = Box::leak(vec![0u8; 1 << 17].into_boxed_slice());
                sigaltstack(&Stack { sp: b.as_mut_ptr().cast(), flags: 0, size: b.len() }, std::ptr::null_mut());
                for s in [4, 5, 7, 8, 11, 14] { sigaction(s, &Action { handler: caught as *const () as usize, mask: [0; 16], flags: 0x4 | 0x0800_0000 | 0x4000_0000, restorer: 0 }, std::ptr::null_mut()); }
                READY.set(true);
            }
            SIGNAL.set((0, 0));
            AT.set(r);
            if LIMIT.get() > 0 { setitimer(0, &[0, 0, LIMIT.get() / 1_000_000, LIMIT.get() % 1_000_000], std::ptr::null_mut()); }
            canary_enter(r);
            AT.set(std::ptr::null_mut());
            if LIMIT.get() > 0 { setitimer(0, &[0; 4], std::ptr::null_mut()); }
        }
        let (s, a) = SIGNAL.get();
        if s != 0 { return Some(format!("signal {s} at address {a:#x}")) }
        None
    }
    #[cfg(not(target_os = "linux"))]
    { unsafe { canary_enter(r) }; None }
}

#[cfg(test)]
mod tests {
    use super::*;
    use canary::check::{Contract, Kind, Mode};
    // A contract whose region is 2^99 * n bytes. For n = 2^29 that is 2^128, which wraps to 0 in a raw i128 sum; a 0-byte
    // buffer must not be taken for it, or the function would run with a region far larger than the memory behind it.
    #[test]
    fn length_may_not_wrap() {
        if HERE != 1 { return }
        let c = Contract { inputs: vec![Kind::Memory { element: 1, bytes: Sum { c: 0, t: alloc_vec(1, 1i128 << 99) }, mode: Mode::Write }, Kind::Number(64, false)], free: 0, output: None, needs: vec![], gives: vec![] };
        let m = Module { machine: 1, names: vec!["f".into()], functions: vec![canary::check::Function { contract: c, body: Some(canary::check::Body { code: vec![0xc3], ..Default::default() }) }], proofs: vec![vec![]] };
        assert!(m.check().is_ok());
        let l = Loaded::new(&m, &|_| None).unwrap();
        let r = call(&l, &m, 0, &[Value::Memory(vec![]), Value::Number(1 << 29)], &[], true);
        assert!(matches!(r, Err(Fault::Contract(_))), "a wrapped length was accepted instead of refused");
    }
    // The code is that of one module and the contract that of another, as if the checker had missed it: mov eax, 5; ret.
    #[test]
    fn another_address_is_noticed() {
        if HERE != 1 { return }
        let make = |output| Module { machine: 1, names: vec!["f".into()], functions: vec![canary::check::Function { contract: Contract { inputs: vec![Kind::Fraction(8), Kind::Memory { element: 1, bytes: Sum::number(1), mode: Mode::Write }], free: 0, output, needs: vec![], gives: vec![] }, body: Some(canary::check::Body { code: vec![0xb8, 5, 0, 0, 0, 0xc3], ..Default::default() }) }], proofs: vec![vec![]] };
        let l = Loaded::new(&make(None), &|_| None).unwrap();
        assert!(call(&l, &make(None), 0, &[Value::F64(1.0), Value::Memory(vec![0])], &[], true).is_ok());
        assert!(matches!(call(&l, &make(Some(Kind::Same(1))), 0, &[Value::F64(1.0), Value::Memory(vec![0])], &[], true), Err(Fault::Alarm(_))));
    }
    fn alloc_vec(name: u32, k: i128) -> Vec<(u32, i128)> { vec![(name, k)] }
}
