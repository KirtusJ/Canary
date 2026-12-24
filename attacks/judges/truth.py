#!/usr/bin/env python3
"""Is what the rules say true of a processor? Puts random numbers into registers and memory, says something true about them in a state of the rules, does a
few random instructions on both, and asks z3 whether everything the state says can be true of what came out: registers, ranges, facts, flags, choices, memory.
usage: truth.py x86-64|arm64 [ROUNDS] [SEED]     x86-64 runs on this processor (needs gcc), ARM64 in unicorn. Needs z3-solver.
       truth.py ... only=NAME                    only instructions of one meaning of page 6"""
import ctypes, os, random, struct, subprocess, sys, tempfile, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import z3, processors, walk; from rules import *
M64 = ALL; EDGES = [0x2000, 0x1f00, 0x4000, 0, 1, 2, 3, 7, 8, 15, 16, 31, 32, 63, 64, 127, 128, 255, 256, 0x7fff, 0x8000, 0xffff, 0x10000, 2**31 - 1, 2**31, 2**32 - 1, 2**32, 2**33, 2**62, 2**63 - 1, 2**63, 2**64 - 2, 2**64 - 1]
class Quick(walk.Search):
    def linear(s, st, g): return None
def number(r, top=M64):
    v = r.choice([r.choice(EDGES), r.choice(EDGES), r.getrandbits(r.randrange(1, 65)), M64 - r.randrange(40), r.randrange(100)]); return v if v <= top else r.randrange(top + 1)
class Native:
    """This x86-64 processor"""
    regs = [0, 1, 2, 3, 6, 7, 8, 9]; pointer = 10; machine = 1
    def __init__(s):
        d = tempfile.mkdtemp(); subprocess.check_call(['gcc', '-O1', '-shared', '-fPIC', '-w', os.path.dirname(os.path.abspath(__file__)) + '/native.c', '-o', d + '/n.so']); s.l = ctypes.CDLL(d + '/n.so'); s.l.page.restype = ctypes.c_uint64; s.l.start(); s.page = s.l.page()
    def run(s, code, regs, memory, at):
        b = (ctypes.c_uint64 * 49)(*[regs.get(i, 0) for i in range(16)], 0x202, *([0x3ff8000000000000] * 32)); ctypes.memmove(at, memory, len(memory)); f = s.l.run(b, code, len(code))
        return (f, [b[i] for i in range(16)], b[16], ctypes.string_at(at, len(memory)))
    def truth(s, fl):
        c, z, sf, o = fl & 1, fl >> 6 & 1, fl >> 7 & 1, fl >> 11 & 1
        return {'below': c, 'above or equal': 1 - c, 'equal': z, 'not equal': 1 - z, 'below or equal': c | z, 'above': 1 - (c | z), 'minus': sf, 'plus': 1 - sf, 'less': sf ^ o, 'greater or equal': 1 - (sf ^ o), 'less or equal': (sf ^ o) | z, 'greater': 1 - ((sf ^ o) | z)}
    skip = {'VEC', 'VECL', 'NOP', 'JCC', 'JMP', 'CALL', 'CALLX', 'RET', 'PUSH', 'POP', 'LEAVE', 'LOCKED', 'LOCKED1', 'XADD', 'CMPXCHG', 'EXTRACT', 'CVT', 'MASK1', 'MASK4', 'MASK8', 'MULX'}
    def some(s, r, only):
        """The bytes of some instruction, with too many behind it"""
        if not hasattr(s, 'all'): s.all = [(k, l) for k, ls in processors.table().items() for l in ls if l[6] not in s.skip]; s.kinds = sorted({l[6] for _, l in s.all})
        kind = only if only and r.random() < .7 else r.choice(s.kinds); (m, op), (p, k, conds, ops, width, needs, _) = r.choice([x for x in s.all if x[1][6] == kind])
        W = r.getrandbits(1); b = b''; vex = 'v' in conds; reg_, rm = r.choice(s.regs), r.choice(s.regs); low = op & 7; mem = r.random() < .25 and 'r' not in conds or 'm' in conds
        if k and k[0] == 'modrm' and k[1] is not None: reg_ = k[1]
        if 'low' in ops and op & 7 in (4, 5): return None
        base = s.pointer if mem else rm; modrm = bytes([(0x40 if mem else 0xc0) | (reg_ & 7) << 3 | base & 7]) + (bytes([r.choice([0, 1, 4, 8, 16, 24, 32, 48, 60])]) if mem else b''); has = any(o in ('reg', 'rm') for o in ops)
        imm = b''.join(r.choice([b'\0\0\0\0', b'\1\0\0\0', b'\xff\xff\xff\xff', b'\x7f\0\0\0', b'\x80\0\0\0', b'\0\0\0\x80', b'\xff\0\0\0', b'\x1f\0\0\0', b'\3\0\0\0', b'\xf8\xff\xff\xff', r.randbytes(4)]) for _ in range(2))
        if vex: v = r.choice(s.regs) if 'v3' in conds else 0; pp = {'-': 0, 'o': 0, '66': 1, 'f3': 2, 'f2': 3}[p]; b = bytes([0xc4, (reg_ < 8) << 7 | 1 << 6 | (base < 8) << 5 | m, W << 7 | (~v & 15) << 3 | pp, op])
        else:
            if p == 'o' and r.random() < .3 or p == '66': b += b'\x66'
            if p in ('f3', 'f2'): b += bytes.fromhex(p)
            rex = 0x40 | W << 3 | (reg_ > 7) << 2 | (base > 7 if has else 0)
            if 'norex' not in conds and (rex != 0x40 or r.random() < .7): b += bytes([rex])
            b += {0: b'', 1: b'\x0f', 2: b'\x0f\x38', 3: b'\x0f\x3a'}[m] + bytes([op])
        return b + (modrm if has else b'') + imm, kind
    def step(s, st, code): size, e, need = processors.X86(code).do(st, 0, len(code), [], 0); return size, e
class Unicorn:
    """An ARM64 processor in software"""
    regs = [0, 1, 2, 3, 4, 5, 6, 7, 9, 12]; pointer = 10; machine = 2
    def __init__(s):
        import unicorn, unicorn.arm64_const as c; s.u = u = unicorn.Uc(unicorn.UC_ARCH_ARM64, unicorn.UC_MODE_ARM); u.ctl_set_cpu_model(c.UC_CPU_ARM64_MAX); u.mem_map(0x10000, 0x1000); s.page = 0x200000; u.mem_map(s.page, 0x1000); s.c = c; s.ids = [getattr(c, f'UC_ARM64_REG_X{i}') for i in range(31)]
    def run(s, code, regs, memory, at):
        u = s.u; u.mem_write(0x10000, code + bytes.fromhex('000020d4')); u.ctl_remove_cache(0x10000, 0x10100); u.mem_write(at, memory)
        for i, r in enumerate(s.ids): u.reg_write(r, regs.get(i, 0))
        u.reg_write(s.c.UC_ARM64_REG_SP, 0x7f0000001000); u.reg_write(s.c.UC_ARM64_REG_NZCV, 0); f = 0
        try: u.emu_start(0x10000, 0x10000 + len(code))
        except Exception as e: f = e
        return f, [u.reg_read(r) for r in s.ids], u.reg_read(s.c.UC_ARM64_REG_NZCV) >> 28, bytes(u.mem_read(at, len(memory)))
    def truth(s, f):
        n, z, c, v = f >> 3 & 1, f >> 2 & 1, f >> 1 & 1, f & 1
        return {'equal': z, 'not equal': 1 - z, 'above or equal': c, 'below': 1 - c, 'minus': n, 'plus': 1 - n, 'above': c & (1 - z), 'below or equal': 1 - (c & (1 - z)), 'greater or equal': 1 - (n ^ v), 'less': n ^ v, 'greater': (1 - z) & (1 - (n ^ v)), 'less or equal': 1 - ((1 - z) & (1 - (n ^ v)))}
    skip = {'ADR', 'B', 'BL', 'BCOND', 'CBZ', 'TBZ', 'RET', 'BLR', 'NOP', 'LITERAL', 'LDXR', 'STXR', 'LSE', 'CAS', 'MULTIPLE', 'SINGLE', 'V', 'LDAR', 'STLR'}
    def some(s, r, only):
        if not hasattr(s, 'all'): s.all = [l for l in processors.patterns() if l[4] not in s.skip and not (l[4].startswith('SOME') and l[0] & l[1] & 0x0c000000 == 0x0c000000)]; s.kinds = sorted({l[4] for l in s.all})
        kind = only if only and r.random() < .7 else r.choice(s.kinds); mask, want, cond, needs, _ = r.choice([l for l in s.all if l[4] == kind]); x = r.getrandbits(32)
        x = x & ~31 | r.choice(s.regs + [31]); n = r.choice(s.regs + [31]); x = x & ~(31 << 5) | n << 5; x = x & ~(31 << 16) | r.choice(s.regs + [31]) << 16
        if kind in ('MADD', 'MADDL'): x = x & ~(31 << 10) | r.choice(s.regs + [31, 31, 31]) << 10
        if kind in ('ADD', 'LOGIC') and r.random() < .5: x &= ~(63 << 10)
        if kind in ('OFFSET', 'OFFSET9', 'INDEX', 'POST', 'PRE', 'PAIR'): x = x & ~(31 << 5) | s.pointer << 5; x &= ~(1 << 26); x = x & ~(0xff << 14) if kind != 'PAIR' and kind != 'INDEX' else x & ~(0xf << 17)
        if kind == 'PAIR': x = x & ~(31 << 10) | r.choice(s.regs + [31]) << 10
        x = x & ~mask | want
        return x.to_bytes(4, 'little'), kind
    def step(s, st, code): size, e, need = processors.Arm(code).do(st, 0, len(code), [], 0); return size, e
def begin(cpu, r):
    """A state, and numbers of which it is true"""
    st = State(cpu.machine, Quick()); st.ans.numbers = []; st.block = (0, 0); val = []
    def new(v, lo, hi): val.append(v); return st.new(lo, hi)
    new(0x7f0000001000, 0, M64); size = 64; e = r.choice([1, 2, 4, 8]); at = cpu.page + r.choice([0, 1024 * 2]); P = new(at, 0, M64); B = None; memory = r.randbytes(size)
    if r.random() < .3: b = r.choice([1, 2, 100, 200, 256 ** e]); b = min(b, 256 ** e); B = Sum(b); memory = b''.join(r.choice([0, b - 1, r.randrange(b)]).to_bytes(e, 'little') for _ in range(size // e))
    st.areas = {1: dict(name=1, bytes=Sum(size), mode='write', element=e, align=e, below=B, kind='input')}; numbers = []
    for _ in range(r.randrange(1, 5)):
        v = number(r); k = r.randrange(5); lo, hi = (0, M64) if k == 0 else (v, v) if k == 1 else (max(0, v - r.randrange(5)), v + r.randrange(5)) if k == 2 else (0, max(v, 2**r.randrange(65) - 1)) if k == 3 else (0, v)
        if r.random() < .2: v = v - 2**63; lo, hi = -2**63, 2**63
        numbers.append(new(v, lo, hi))
    ev = lambda x: x.c + sum(a * val[n] for n, a in x.t)
    for _ in range(r.randrange(4)):
        a, b = r.choice(numbers), r.choice(numbers); x = a.plus(b, -1).add(r.choice([0, -1, 1])); x = x if ev(x) >= 0 else x.times(-1)
        if ev(x) >= 0 and x.t: st.note(x)
    real = {}
    for g in cpu.regs:
        k = r.randrange(8)
        if k < 2: m = number(r); real[g] = r.choice([0, m, r.randrange(m + 1)]); st.reg[g] = upto(m); continue
        x = Sum(r.choice([0, 0, 1, -1, 5, 255, number(r) % 2**32]))
        if k < 7:
            for _ in range(r.choice([1, 1, 2])): x = x.plus(r.choice(numbers), r.choice([1, 1, 1, 2, 4, 8, -1, 256]))
        w = r.choice([64, 64, 64, 32, 32, 16, 8]); clear = w < 64 and r.random() < .6; v = ev(x) % (1 << w); real[g] = v if clear or w == 64 else v | r.getrandbits(64) >> w << w; st.write(g, summed(x, w, clear))
    if cpu.machine == 1 and r.random() < .15: st.reg[2] = summed(Sum(0)); real[2] = 0
    st.reg[cpu.pointer] = summed(P); real[cpu.pointer] = at; return st, val, real, memory, at
def true(cpu, st, val, regs, flags, memory, at):
    """Can all that the state says be true? Gives '' or what is not."""
    s = z3.Solver(); s.set('timeout', 20000); v = [z3.IntVal(val[i]) if i < len(val) else z3.Int(f'v{i}') for i in range(len(st.low))]; ev = lambda x: z3.IntVal(x.c) + z3.Sum([a * v[n] for n, a in x.t] + [z3.IntVal(0)]); why = {}; count = [0]
    def say(c, what): b = z3.Bool(f'b{len(why)}'); why[str(b)] = what; s.assert_and_track(c, b)
    def mod(x, w, sign=False): count[0] += 1; m = z3.Int(f'm{count[0]}'); y = x - (1 << w) * m; lo = -(1 << w - 1) if sign else 0; s.add(y >= lo, y < lo + (1 << w)); return y
    for i, (a, b) in enumerate(zip(st.low, st.high)): say(z3.And(v[i] >= a, v[i] <= b), f'v{i} is from {a} to {b}')
    for x in st.facts: say(ev(x) >= 0, f'the fact {x!r} >= 0')
    for g in list(cpu.regs) + [cpu.pointer]:
        h = st.reg[g]; real = regs[g]
        if h[0] == 'upto': say(z3.BoolVal(real <= h[1]), f'register {g} is {real:#x}, said to be up to {h[1]:#x}')
        elif h[0] == 'sum':
            say(mod(ev(h[1]), h[2]) == real % (1 << h[2]), f'register {g} is {real:#x}, said to hold {h[1]!r} ({h[2]})')
            if h[3]: say(z3.BoolVal(real < 1 << h[2]), f'register {g} is {real:#x}, said to be clear above {h[2]} bits')
    f = st.flags
    if f and f[0] == 'result' and f[1] < 32: x = z3.IntVal(regs[f[1]]); y = z3.IntVal(0); w, grade = f[2], f[3]
    elif f and f[0] == 'result': k = st.reg[f[1]]; x = ev(k[1]) if k[0] == 'sum' and k[2] >= f[2] else None; y = z3.IntVal(0); w, grade = f[2], f[3]
    elif f: x, y, w, grade = ev(f[1]), ev(f[2]), f[3], f[4]
    else: x = None
    t = cpu.truth(flags)
    if x is not None:
        X, Y, A, B = mod(x, w), mod(y, w), mod(x, w, True), mod(y, w, True); rel = {'equal': X == Y, 'not equal': X != Y, 'minus': A < 0, 'plus': A >= 0, 'less': A < B, 'less or equal': A <= B, 'greater': A > B, 'greater or equal': A >= B, 'below': X < Y, 'below or equal': X <= Y, 'above': X > Y, 'above or equal': X >= Y}
        for c, q in rel.items():
            if grade == 'plain' and c not in ('equal', 'not equal', 'minus', 'plus') or grade == 'signed' and c in ('below', 'below or equal', 'above', 'above or equal') or c in ('minus', 'plus') and f[0] == 'compare' and f[2] != Sum(0): continue
            say(q == bool(t[c]), f'the flags say {c}: {t[c]}, and the state {f!r} something else')
        if f[0] == 'compare': 
            for c, n, a, b in st.choices:
                if c != 'unknown': say(ev(n) == (ev(a) if t[c] else ev(b)), f'a choice kept for {c}')
        if f[0] == 'compare':
            for way, (a, b) in f[5].items():
                for q, orig in ((a, f[1]), (b, f[2])): say(mod(ev(q), w) == mod(ev(orig), w), f'exact number ({way}) {q!r}')
                if way != 'e': lo = -(1 << w - 1) if way == 's' else 0; say(z3.And(ev(a) >= lo, ev(a) < lo + (1 << w), ev(b) >= lo, ev(b) < lo + (1 << w)), f'exact numbers ({way}) in their range')
    ar = st.areas[1]
    if ar['below'] is not None:
        e = ar['element']; big = max(int.from_bytes(memory[i:i + e], 'little') for i in range(0, len(memory), e)); say(ev(ar['below']) > big, f'the promise of the memory: an element is {big}')
    k = s.check()
    if k == z3.sat: return ''
    if k == z3.unknown: return '?'
    return '; '.join(sorted(why[str(c)] for c in s.unsat_core()))
def main():
    cpu = Native() if sys.argv[1] == 'x86-64' else Unicorn(); a = [x for x in sys.argv[2:] if '=' not in x]; only = next((x[5:] for x in sys.argv if x.startswith('only=')), None); rounds = int(a[0]) if a else 2000; seed = int(a[1]) if len(a) > 1 else 1
    done = collections.Counter(); refused = collections.Counter(); faults = collections.Counter(); bad = unknown = 0; shown = collections.Counter()
    for n in range(rounds):
        r = random.Random(f'{seed}/{n}'); st, val, real, memory, at = begin(cpu, r); code = b''; kinds = []
        plan = [None] * r.choice([1, 2, 3, 3, 4]) if only or r.random() < .85 else ['ALU', 'CMOV', 'ALU'] if cpu.machine == 1 else ['ADD', 'SELECT', 'ADD']
        for wish in plan:
            for _ in range(20):
                x = cpu.some(r, wish or only)
                if x is None: continue
                k = st.keep(); deep = len(st.ans.out)
                try: size, e = cpu.step(st, x[0])
                except Refused as q: st.back(k); refused[x[1]] += 1; continue
                if e: st.back(k); continue
                code += x[0][:size]; kinds.append(x[1]); break
            else: break
            f, regs, flags, mem = cpu.run(code, real, memory, at)
            if f:
                faults[kinds[-1]] += 1
                if f in (8, 11, 7) or f not in (4,): bad += 1; print(f'{n}: {code.hex()} {kinds}: the processor stopped, {f}')
                break
            for q in kinds[-1:]: done[q] += 1
            w = true(cpu, st, val, regs, flags, mem, at)
            if not w and r.random() < .6:                         # as a jump would: what is learned from the way it really takes
                k, m = st.keep(), len(st.ans.out); c = r.choice([c for c in st.OPPOSITE if c != 'unknown']); took = c if cpu.truth(flags)[c] else st.OPPOSITE[c]
                if st.ask(c): st.learn(took); done['(learned)'] += 1; w = true(cpu, st, val, regs, flags, mem, at); w = w and f'after learning {took}: ' + w
                st.back(k)
            if w == '?': unknown += 1
            elif w:
                bad += 1; shown[kinds[-1]] += 1
                if shown[kinds[-1]] <= 3: print(f'{n}: {code.hex()} {kinds}: {w}')
                break
    print(f'{sum(done.values())} states after {rounds} beginnings, {bad} of them untrue, {unknown} not decided'); print('done:', dict(sorted(done.items()))); print('never done:', sorted(set(cpu.kinds) - set(done)) if not only else '', 'stopped:', dict(faults)); sys.exit(bad > 0)
if __name__ == '__main__': main()
