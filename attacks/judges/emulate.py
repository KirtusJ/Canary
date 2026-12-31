#!/usr/bin/env python3
"""Runs every attack in an emulator that sees each access to memory, and says whether what the book says happens.
usage: emulate.py BOOK [ROUNDS]     ROUNDS: random inputs for every function, besides those of the book     needs unicorn and capstone
A judge from outside: nothing of Canary needs this. What it calls harm is written here and nowhere else, without any rule of a checker."""
import os, random, struct, subprocess, sys
from unicorn import *; from unicorn.x86_const import *; from unicorn.arm64_const import *; import capstone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import book
from book import WIDTH
CODE, STACK, TOP, BACK, DOORS, MEMORY = 0x1230000, 0x7f0000000000, 0x7f0000100000, 0x5550000, 0x6660000, 0x1000000000
M = (1 << 64) - 1
X = dict(args=['rdi', 'rsi', 'rdx', 'rcx', 'r8', 'r9'], all='rax rbx rcx rdx rsi rdi rbp r8 r9 r10 r11 r12 r13 r14 r15'.split(), kept='rbx rbp r12 r13 r14 r15'.split(), result='rax', sp='rsp', pc='rip', vectors=[f'xmm{i}' for i in range(16)], keptv=[], uc=(UC_ARCH_X86, UC_MODE_64), cs=(capstone.CS_ARCH_X86, capstone.CS_MODE_64), prefix='UC_X86_REG_')
A = dict(args=[f'x{i}' for i in range(8)], all=[f'x{i}' for i in range(31)], kept=[f'x{i}' for i in range(18, 30)], result='x0', sp='sp', pc='pc', vectors=[f'q{i}' for i in range(32)], keptv=[f'd{i}' for i in range(8, 16)], uc=(UC_ARCH_ARM64, UC_MODE_ARM), cs=(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM), prefix='UC_ARM64_REG_')
UNDECIDED = set()
def undecided(codes):
    """The ARM64 instructions in these bytes whose effect the manual leaves open, as LLVM's reader sees it"""
    words = sorted({c[k:k + 4] for c in codes for k in range(0, len(c) - 3, 4)}); t = '\n'.join(' '.join(f'0x{b:02x}' for b in w) for w in words)
    r = subprocess.run(['llvm-mc', '-disassemble', '-triple=aarch64', '-mattr=+v8.2a,+lse,+crc,+crypto'], input=t, capture_output=True, text=True)
    return {words[int(l.split(':')[1]) - 1] for l in r.stderr.splitlines() if 'potentially undefined' in l}
class Run:
    """One call of the last function of a module, watched. `harm` holds what went wrong first."""
    def __init__(s, machine, code, places, data_at, tables, doors, env, place, seed, older=False, limit=60000):
        s.m = X if machine == 'x86-64' else A; s.x86 = machine == 'x86-64'; u = s.u = Uc(*s.m['uc']); s.harm, s.steps, s.limit, s.places = None, 0, limit, places; r = random.Random(seed); s.r = r
        if s.x86: u.ctl_set_cpu_model(UC_CPU_X86_NEHALEM if older else UC_CPU_X86_HASWELL)
        else: u.ctl_set_cpu_model(UC_CPU_ARM64_MAX)                              # the usual one has no LSE instructions
        s.cs = capstone.Cs(*s.m['cs']); s.cs.detail = True; s.code = code; s.seen = {}; s.doors = doors; s.tables = [(CODE + data_at + a, n) for a, n in tables]
        for at, size in ((CODE, 0x10000), (STACK, TOP - STACK + 0x10000), (BACK, 0x1000), (DOORS, 0x1000)): u.mem_map(at, size)
        u.mem_write(CODE, code); u.mem_write(STACK, r.randbytes(TOP - STACK)); head = s.head = places[-1][2]; s.env = env; s.areas = []; s.shared = {}
        for n in s.m['all']: s.set(n, r.getrandbits(64))
        for n in s.m['vectors']: s.set(n, r.getrandbits(128))
        ints = floats = 0
        for k, i in enumerate(head.inputs):
            if i.type in ('f32', 'f64') and not i.mode: b = struct.pack('<f' if i.type == 'f32' else '<d', env[i.name]); s.set(s.m['vectors'][floats], int.from_bytes(b, 'little') | r.getrandbits(128) >> 8 * len(b) << 8 * len(b)); floats += 1; continue
            if i.mode or i.doors:
                at = MEMORY + (k << 28) + 0x10000 - place.get('end', 0) + place.get(i.name, 0)
                if i.doors: b = b''.join(struct.pack('<Q', DOORS + 16 * [d.name for d in doors].index(n)) for n in i.doors); w, mode = 8, 'read'
                else: w = WIDTH[i.type]; mode = i.mode; b = b''.join((v & (1 << 8 * w) - 1).to_bytes(w, 'little') for v in env[i.name][0])
                if place.get('flush') and not place.get(i.name): at = MEMORY + (k << 28) + 0x10000 - len(b)
                u.mem_map(at & ~0xfff, ((at + len(b) + 0xfff) & ~0xfff) - (at & ~0xfff) or 0x1000); u.mem_write(at, b); s.areas.append((at, len(b), mode, i)); v = at
                if mode == 'shared': s.shared[at] = [env[i.name], 0]
            else: w = WIDTH[i.type]; v = env[i.name] & (1 << 8 * w) - 1 | r.getrandbits(64) >> 8 * w << 8 * w if w < 8 else env[i.name] & M
            s.set(s.m['args'][ints], v); ints += 1
        for n, v in env.items():
            if n in s.m['all']: s.set(n, v)
        s.entry = TOP - 4096 - (8 if s.x86 else 0); s.set(s.m['sp'], s.entry)
        if s.x86: u.mem_write(s.entry, struct.pack('<Q', BACK)); u.reg_write(UC_X86_REG_FS_BASE, 0x70000000); u.reg_write(UC_X86_REG_EFLAGS, 2 | r.choice([0, 1, 0x40, 0x80, 0x800, 0x8d5])); s.mode = u.reg_read(UC_X86_REG_MXCSR) & 0xffc0
        else: s.set('x30', BACK); u.reg_write(UC_ARM64_REG_NZCV, r.getrandbits(4) << 28); s.mode = 0
        s.before = {n: s.get(n) for n in s.m['kept'] + s.m['keptv']}; s.frames = [s.entry]; s.now = len(places) - 1
        if s.x86: u.hook_add(UC_HOOK_INSN, lambda *a: s.stop('calls the system'), None, 1, 0, UC_X86_INS_SYSCALL)
        u.hook_add(UC_HOOK_CODE, s.instruction); u.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, s.access); u.hook_add(UC_HOOK_MEM_INVALID, s.missing); u.hook_add(UC_HOOK_INTR, s.trap)
        s.i = None
        try: u.emu_start(CODE + places[-1][0], M - 15, count=limit + 10)
        except UcError as e:
            if not s.harm: s.harm = 'runs outside' if e.errno in (UC_ERR_FETCH_UNMAPPED, UC_ERR_FETCH_PROT) else 'not decided' if s.x86 and s.idle_bit() else 'stops the processor'
        if not s.harm and s.done is False: s.harm = 'does not end' if head.ends else None; s.endless = True
        elif not s.harm: s.finish()
    done = endless = unsigned = False; later = None
    def set(s, n, v): s.u.reg_write(globals()[s.m['prefix'] + n.upper()], v & (M if n[0] not in 'xq' or not n.startswith(('xmm', 'q')) else (1 << 128) - 1))
    def get(s, n): return s.u.reg_read(globals()[s.m['prefix'] + n.upper()])
    def stop(s, why):
        if not s.harm: s.harm = why
        s.u.emu_stop()
    def idle_bit(s):
        """REX.R before an opcode whose middle field is no register: LLVM and processors ignore the bit, Unicorn 2.1.4 stops. (Seen in 4c c7 04 24 00000000)"""
        o = s.get('rip') - CODE; c = s.code[o:o + 6].lstrip(b'\x66\xf0\xf2\xf3')
        return len(c) > 1 and c[0] & 0xf4 == 0x44 and c[1] in (0x80, 0x81, 0x83, 0x8f, 0xc0, 0xc1, 0xc6, 0xc7, 0xd0, 0xd1, 0xd2, 0xd3, 0xf6, 0xf7, 0xfe, 0xff)
    def trap(s, u, number, _):
        if s.x86: s.stop('stops the processor')
        else: s.stop('calls the system' if number == 2 else 'stops the processor')
    def missing(s, u, kind, at, size, value, _):
        if s.harm: return False
        s.stop('runs outside' if kind in (UC_MEM_FETCH_UNMAPPED, UC_MEM_FETCH_PROT) else 'writes outside' if kind in (UC_MEM_WRITE_UNMAPPED, UC_MEM_WRITE_PROT) else 'reads outside'); return False
    def instruction(s, u, at, size, _):
        if s.harm: return
        if at == BACK: s.done = True; u.emu_stop(); return
        if DOORS <= at < DOORS + 0x1000: return s.door((at - DOORS) // 16)
        o = at - CODE; f = next((k for k, p in enumerate(s.places) if p[0] <= o < p[1]), None)
        if f is None: return s.stop('runs outside')
        s.steps += 1
        if s.steps > s.limit: return u.emu_stop()
        # Does this run into another function without a call or a jump to its start? The harm shows by itself, so it is only noted.
        s.now = f; s.begun = False
        if s.code[o:o + 4] in UNDECIDED and not s.x86: return s.stop('not decided')
        if o not in s.seen: s.seen[o] = next(s.cs.disasm(s.code[o:o + 16], at), None)
        s.i = s.seen[o]; s.sp = s.get(s.m['sp'])
        if s.entry - s.sp > 0x10000 and s.sp < s.entry: return s.stop('more stack than any limit')
        # The system may write below the stack pointer at any moment. Here it does so all the time.
        if STACK + 256 < s.sp <= TOP: u.mem_write(s.sp - 256, b'\xa7' * 256)
        if s.x86: s.corrections(o)
    def corrections(s, o):
        """Where this emulator is not like a processor: it cuts addresses to 48 bits, and clears the upper half after a search in 0."""
        i = s.i
        if s.later: s.set(*s.later); s.later = None
        if i is None: return
        if s.unsigned: s.set('eflags', s.get('eflags') & ~0x80); s.unsigned = False        # what bextr leaves is not said; processors by Intel clear it
        if i.mnemonic == 'bextr':
            d, v, c = i.operands; w = 8 * d.size; s.unsigned = True
            if v.type == capstone.CS_OP_REG: c = s.get(i.reg_name(c.reg)); s.later = ({'e': 'r'}.get(i.reg_name(d.reg)[0], '') + i.reg_name(d.reg)[1:] if w == 32 and i.reg_name(d.reg)[0] == 'e' else i.reg_name(d.reg).rstrip('d'), (s.get(i.reg_name(v.reg)) >> (c & 255) if c & 255 < w else 0) & (1 << min(c >> 8 & 255, w)) - 1)     # this emulator takes 31 bits where 32 are meant
        if i.mnemonic in ('bsf', 'bsr'):
            d, v = i.operands; n = i.reg_name(d.reg); w = 8 * d.size; n = {'e': 'r' + n[1:]}.get(n[0], n.rstrip('dw')) if w == 32 else n
            v = s.get(i.reg_name(v.reg)) if v.type == capstone.CS_OP_REG else None
            if v == 0: s.later = (n, s.get(n))
        for k in i.operands:
            if k.type != capstone.CS_OP_MEM or i.mnemonic in ('lea', 'nop'): continue
            m = k.mem
            if m.index and i.reg_name(m.index) in ('riz', 'eiz'): continue
            v = m.disp + (s.get(i.reg_name(m.index)) * m.scale if m.index else 0) + ((CODE + o + i.size if i.reg_name(m.base) == 'rip' else s.get(i.reg_name(m.base))) if m.base else 0) & M
            if not (v < 1 << 47 or v >= M + 1 - (1 << 47)): return s.stop('writes outside' if k.access & capstone.CS_AC_WRITE else 'reads outside')
    def access(s, u, kind, at, size, value, _):
        if s.harm: return
        write = kind == UC_MEM_WRITE; begun, s.begun = s.begun, True; i = s.i; name = i.mnemonic if i else ''
        if STACK <= at < TOP + 0x10000:
            if s.x86 and name in ('push', 'call'):
                if write and s.sp - 8 <= at < s.sp: return
                if name == 'call' or name == 'push' and not write: pass
            if s.x86 and name == 'ret': return
            inner = s.sp
            if not s.x86 and i and '!' in i.op_str and '[sp' in i.op_str: inner = min(s.sp, at)
            if not s.x86 and i and '[sp' in i.op_str and s.sp % 16: return s.stop('stops the processor')
            if at < inner: return s.stop('below the stack')
            if s.x86 and name in ('movaps', 'movapd', 'movdqa') and not begun and at % 16: return s.stop('stops the processor')
            if at + size > s.entry: return s.stop('writes outside' if write else 'reads outside')
            return
        for a, n, mode, i2 in s.areas:
            if a <= at and at + size <= a + n:
                if write and mode == 'read': return s.stop('writes outside')
                if mode == 'shared':
                    w = WIDTH[i2.type]
                    if size != w or (at - a) % w: return s.stop('in pieces')
                    q = s.shared[a]
                    if not write and len(q[0]) > 1: v = q[0][min(q[1], len(q[0]) - 1)]; q[1] += 1; u.mem_write(at, (v[(at - a) // w] & (1 << 8 * w) - 1).to_bytes(w, 'little'))
                if s.x86 and name in ('movaps', 'movapd', 'movdqa', 'movntdq') and not begun and at % 16: return s.stop('stops the processor')
                return
        for a, n in s.tables:
            if a <= at and at + size <= a + n and not write: return
        s.stop('writes outside' if write else 'reads outside')
    def door(s, k):
        d = s.doors[k]; u = s.u; sp = s.get(s.m['sp'])
        if (sp + (8 if s.x86 else 0)) % 16: return s.stop('a crooked stack')
        env = {}
        for n, i in zip(s.m['args'], d.inputs): w = 8 * WIDTH[i.type]; v = s.get(n) & (1 << w) - 1; env[i.name] = v - (1 << w) if i.type[0] == 'i' and v >> w - 1 else v
        if not all(c.holds(env) for c in d.needs): return s.stop('breaks a contract')
        for n in s.m['all']:
            if n not in s.m['kept'] and n != 'x30': s.set(n, s.r.getrandbits(64))
        v = next(x for x in (s.r.getrandbits(3), 0, 1) if all(c.holds({**env, 'result': x}) for c in d.gives)); s.set(s.m['result'], v)
        if s.x86: s.set('rip', struct.unpack('<Q', u.mem_read(sp, 8))[0]); s.set('rsp', sp + 8)
        else: s.set('pc', s.get('x30'))
    def finish(s):
        for n in s.m['kept'] + s.m['keptv']:
            if s.get(n) != s.before[n]: s.harm = f'loses {n}'; return
        if s.get(s.m['sp']) != s.entry + (8 if s.x86 else 0): s.harm = 'loses the stack'; return
        if s.x86 and (s.get('eflags') & 0x400 or s.u.reg_read(UC_X86_REG_MXCSR) & 0xffc0 != s.mode): s.harm = 'leaves a mode'; return
        if not s.x86 and s.u.reg_read(UC_ARM64_REG_FPCR) != 0: s.harm = 'leaves a mode'; return
        h = s.head; s.result = None; s.after = {}
        if h.result in WIDTH and h.result[0] != 'f': w = 8 * WIDTH[h.result]; v = s.get(s.m['result']) & (1 << w) - 1; s.result = v - (1 << w) if h.result[0] == 'i' and v >> w - 1 else v
        for at, n, mode, i in s.areas:
            if i.doors: continue
            b = bytes(s.u.mem_read(at, n)); w = WIDTH[i.type]; s.after[i.name] = [int.from_bytes(b[k:k + w], 'little') for k in range(0, n, w)]
            if i.below and mode != 'read' and any(v >= i.below.value(s.env) for v in s.after[i.name]): s.harm = f'breaks the promise of {i.name}'; return
        given = [s.result] + [v for a in s.after.values() for v in a]
        if s.doors and any(v is not None and DOORS <= v < DOORS + 0x1000 for v in given): s.harm = 'gives a door away'; return
        if s.result is not None and not all(c.holds({**s.env, 'result': s.result}) for c in h.gives): s.harm = 'breaks its promise'
def allowed(head, env):
    """Is this what the contract allows? A mistake in the book would show here."""
    for i in head.inputs:
        if i.doors: continue
        if i.mode:
            if len(env[i.name][0]) != i.length.value(env): return f'{i.name} has another length'
            if i.below and any(not 0 <= v < i.below.value(env) for v in env[i.name][0]): return f'{i.name} breaks its promise before the start'
    for c in head.needs:
        if not c.holds(env): return c.text
    return ''
def number(head, env): 
    """Numbers as the contract sees them: without a sign unless it says so"""
    return {n: v & (1 << 8 * WIDTH[t]) - 1 if isinstance(v, int) and (t := next((i.type for i in head.inputs if i.name == n and not i.mode), None)) and t[0] == 'u' else v for n, v in env.items()}
def some(r, head):
    """Random inputs the contract allows, or None. Numbers that lengths are made of stay small."""
    short = {n for i in head.inputs if i.length for n in i.length.t} | {n for i in head.inputs if i.below for n in i.below.t}
    for _ in range(300):
        env = {}
        for i in head.inputs:
            if i.mode or i.doors: continue
            w = 8 * WIDTH[i.type]
            if i.name in short or head.ends and i.type[0] != 'f': env[i.name] = r.choice([0, 1, 2, 3, 4, 7, 8, 15, 16, 17, 33, r.randrange(70)])
            elif i.type[0] == 'f': env[i.name] = r.choice([0.0, -0.0, 1.5, -1.0, 15.9, 16.0, 1e300, -1e300, float('nan'), float('inf'), float('-inf'), r.uniform(-20, 40)])
            else:
                v = r.choice([0, 1, 2, 3, r.randrange(20), r.randrange(300), (1 << w) - 1 - r.randrange(9), 1 << r.randrange(w), (1 << r.randrange(w)) + r.randrange(20), r.getrandbits(w)]) & (1 << w) - 1; env[i.name] = v - (1 << w) if i.type[0] == 'i' and v >> w - 1 else v
        good = True
        for i in head.inputs:
            if not i.mode: continue
            n = i.length.value(env); w = 8 * WIDTH[i.type]; top = i.below.value(env) if i.below else 1 << w
            if n < 0 or n > 5000 or n and top <= 0: good = False; break
            env[i.name] = [[r.choice([0, top - 1, r.randrange(top)]) for _ in range(n)]]
            if i.type[0] == 'i': env[i.name] = [[v - (1 << w) if v >> w - 1 else v for v in env[i.name][0]]]
        if good and all(c.holds(env) for c in head.needs): return env
    return None
def main():
    path = sys.argv[1]; rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 0; machine = 'arm64' if 'arm64' in os.path.basename(path) else 'x86-64'; wrong = runs = 0; found = []; r = random.Random(7)
    if machine == 'arm64': UNDECIDED.update(undecided([book.image(machine, a, w)[0] for a in book.read(path) for w in ('bad', 'good')]))
    for a in book.read(path):
        made = {w: book.image(machine, a, w) for w in ('bad', 'good')}
        def go(w, env, place, seed, older=False, limit=60000):
            nonlocal runs; runs += 1; code, places, data = made[w]; return Run(machine, code, places, data, a.tables, a.doors, number(places[-1][2], env), place, seed, older, limit)
        for c in a.cases:
            w = 'bad' if c.harm else 'good'; head = made[w][1][-1][2]; why = allowed(head, number(head, c.set))
            if why: wrong += 1; print(f'{path}:{c.line}: {a.name}: not allowed by the contract: {why}'); continue
            for seed in range(12):
                x = go(w, c.set, {**c.place, **({'flush': 1} if seed % 2 else {})}, seed, c.on == 'older')
                if c.harm: ok = x.harm == c.want
                else:
                    ok = not x.harm and not x.endless
                    if ok and c.want: n, eq, v = c.want.partition('='); ok = x.after[n] == book.values(v[1:-1]) if eq else x.result == int(c.want, 0)
                if not ok: wrong += 1; print(f'{path}:{c.line}: {a.name}, {w}: {c.text!r}, but: {x.harm}, result {getattr(x, "result", None)} {getattr(x, "after", "")} endless {x.endless}'); break
        if not [c for c in a.cases if c.harm] or not [c for c in a.cases if not c.harm]: wrong += 1; print(a.name, 'has no case for one of the two')
        hit = 0
        for k in range(rounds):
            for w in ('good', 'bad'):
                head = made[w][1][-1][2]; env = some(r, head)
                if env is None: wrong += k == 0; print(a.name, w, 'no inputs found') if k == 0 else 0; continue
                x = go(w, env, {'flush': k & 1}, r.getrandbits(32), limit=3000)
                if w == 'good' and x.harm: wrong += 1; print(f'{a.name}: the good one: {x.harm} with {env}'); break
                hit += w == 'bad' and x.harm is not None
        found.append((hit, a.name))
    print(f'{len(found)} attacks, {runs} runs' + (', all as the book says' if not wrong else f', {wrong} differences'))
    if rounds: print(f'Random inputs, {rounds} for each: harm never seen in {sum(h == 0 for h, _ in found)}:', ', '.join(n for h, n in found if h == 0) or '-')
    sys.exit(wrong > 0)
if __name__ == '__main__': main()
