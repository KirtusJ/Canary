#!/usr/bin/env python3
"""The attacks on a real processor: does it do what the emulator said? The good ones have to give the right answer, the bad ones to do what the book calls harm.
usage: real.py ask BOOK QUESTIONS [ROUNDS]          writes what to ask. ROUNDS: random inputs for every function, besides those of the book
       real.py judge BOOK QUESTIONS ANSWERS [ROUNDS]
In between, on ARM64: gate/arm64/gate < QUESTIONS > ANSWERS. On x86-64: gcc -O1 runner.c -o runner && ./runner < QUESTIONS > ANSWERS
A processor sees less than the emulator. It stops at the end of a page and not at the end of an array, and it does not mind what is written below the
stack pointer. So for each bad function this says whether the processor showed the harm, or let it pass. Attacks with doors are left out, and those where
somebody else writes at the same time. Needs what emulate.py needs."""
import os, random, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import book, emulate
from book import WIDTH
CODE, END, USED, M = 0x1000000000, 0xfffc, 4096, (1 << 64) - 1
X, A = dict(args=[5, 4, 3, 2, 8, 9], kept=[1, 6, 12, 13, 14, 15], sp=7, names='rax rbx rcx rdx rsi rdi rbp rsp r8 r9 r10 r11 r12 r13 r14 r15'.split()), dict(args=list(range(8)), kept=list(range(18, 30)), sp=31, names=[f'x{i}' for i in range(31)] + ['sp'])
def piece(k): return 0x2000090000 + (k << 20)                        # its end
class Question:
    """One call: what stands in the registers and in memory. None if it does not fit"""
    def __init__(s, x86, places, env, place, seed, front):
        r = random.Random(seed); s.head = head = places[-1][2]; s.env = env; m = X if x86 else A; s.m, s.x86 = m, x86; s.fits = False
        s.r = [r.getrandbits(64) for _ in range(34)]; v = [r.getrandbits(128) for _ in range(32)]; s.areas = []; ints = floats = 0; s.mem = [bytearray(r.randbytes(USED)) for _ in range(4)]
        for i in head.inputs:
            if i.type in ('f32', 'f64') and not i.mode: b = struct.pack('<f' if i.type == 'f32' else '<d', env[i.name]); v[floats] = int.from_bytes(b, 'little') | v[floats] >> 8 * len(b) << 8 * len(b); floats += 1; continue
            if i.doors or ints >= len(m['args']): return
            w = WIDTH[i.type]
            if i.mode:
                b = b''.join((x & (1 << 8 * w) - 1).to_bytes(w, 'little') for x in env[i.name][0]); k = len(s.areas)
                if k == 3 or len(b) > USED - 64 or len(env[i.name]) > 1: return
                at = USED - (len(b) if i.name not in place else len(b) + 63 & -64) + place.get(i.name, 0)
                if at + len(b) > USED: at -= 64
                if front: at = place.get(i.name, 0)
                s.mem[k][at:at + len(b)] = b; s.areas.append((k, at, len(b), i)); value = piece(k) - (65536 if front else USED) + at
            else: value = env[i.name] & (1 << 8 * w) - 1 | s.r[m['args'][ints]] >> 8 * w << 8 * w if w < 8 else env[i.name] & M
            s.r[m['args'][ints]] = value; ints += 1
        for n, x in env.items():
            if n in m['names']: s.r[m['names'].index(n)] = x & M
        s.entry = piece(3) - 1024 - 8 * x86; s.r[m['sp']] = s.entry; s.r[32] = places[-1][0]
        if x86: s.mem[3][USED - 1032:USED - 1024] = struct.pack('<Q', CODE + END); s.r[33] = 0x202 | r.choice([0, 1, 0x40, 0x80, 0x800, 0x8d5])
        else: s.r[30] = CODE + END; s.r[33] = r.getrandbits(4) << 28
        s.v = b''.join(x.to_bytes(16, 'little') for x in v); s.f = struct.pack('<II8x', 0x1f80 if x86 else 0, 0); s.fits = True
        s.may = 8 | sum((i.mode != 'read') << k for k, _, _, i in s.areas) | front * 0x70
    def bytes(s): return struct.pack('<34Q', *s.r) + s.v + s.f + b''.join(s.mem)
def seen(q, a):
    """What the processor shows of harm, or None, and the result"""
    m, h = q.m, q.head; r = struct.unpack_from('<34Q', a); v, f = a[272:784], struct.unpack_from('<I', a, 784 if q.x86 else 788)[0]; signal, _, at = struct.unpack_from('<IIQ', a, 800); mem = [a[832 + k * USED:832 + (k + 1) * USED] for k in range(4)]
    if signal != 5 or r[32] != END + q.x86:
        return {4: 'no such instruction', 5: 'runs outside', 7: 'an address that does not fit', 8: 'cannot divide', 11: 'memory', 27: 'does not end', 31: 'calls the system'}.get(signal, f'signal {signal}'), None
    for k in m['kept']:
        if r[k] != q.r[k]: return f'loses {m["names"][k]}', None
    if not q.x86 and any(v[16 * k:16 * k + 8] != q.v[16 * k:16 * k + 8] for k in range(8, 16)): return 'loses a vector', None
    if r[m['sp']] != q.entry + 8 * q.x86: return 'loses the stack', None
    if q.x86 and (r[33] & 0x400 or f & 0xffc0 != 0x1f80) or not q.x86 and f: return 'leaves a mode', None
    if mem[3][USED - 1024:] != bytes(q.mem[3][USED - 1024:]): return 'writes outside', None
    result = None; after = {}
    if h.result in WIDTH and h.result[0] != 'f': w = 8 * WIDTH[h.result]; x = r[m['args'][0] if not q.x86 else 0] & (1 << w) - 1; result = x - (1 << w) if h.result[0] == 'i' and x >> w - 1 else x
    for k, at, n, i in q.areas:
        b, old, w = mem[k], q.mem[k], WIDTH[i.type]
        if b[:at] != bytes(old[:at]) or b[at + n:] != bytes(old[at + n:]): return 'writes outside', None
        after[i.name] = x = [int.from_bytes(b[at + j:at + j + w], 'little') for j in range(0, n, w)]
        if i.below and i.mode != 'read' and any(y >= i.below.value(q.env) for y in x): return f'breaks the promise of {i.name}', None
    if result is not None and not all(c.holds({**q.env, 'result': result}) for c in h.gives): return 'breaks its promise', None
    return None, (result, after)
def questions(path, rounds):
    """For each function that fits: (attack, bad or good, the bytes of the part, [(question, what the emulator says, case)])"""
    x86 = 'arm64' not in os.path.basename(path); machine = 'x86-64' if x86 else 'arm64'; attacks = book.read(path)
    if not x86: emulate.UNDECIDED.update(emulate.undecided([book.image(machine, a, w)[0] for a in attacks for w in ('bad', 'good')]))
    for a in attacks:
        for which in ('bad', 'good'):
            code, places, data = book.image(machine, a, which); head = places[-1][2]; asked = []; r = random.Random(a.name + which)
            given = [(emulate.number(head, c.set), c.place, c) for c in a.cases if c.harm == (which == 'bad') and c.on != 'older']
            for _ in range(rounds):
                env = emulate.some(r, head)
                if env is not None: given.append((emulate.number(head, env), {}, None))
            if not a.doors:
                for n, (env, place, c) in enumerate(given):
                    for front in (0, 1):                                     # the arrays at the end of their pages, and at the beginning
                        q = Question(x86, places, env, place, n, front)
                        if q.fits and (q.areas or not front): q.place, q.n = place, n; asked.append((q, c))
            yield a, which, machine, (code, places, data), asked
def main():
    what, path, file = sys.argv[1:4]; rounds = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 0
    if what == 'ask':
        with open(file, 'wb') as out:
            for a, which, _, (code, _, _), asked in questions(path, rounds):
                code += bytes(-len(code) % 4)
                for may in sorted({q.may for q, _ in asked}):
                    part = [q for q, _ in asked if q.may == may]; out.write(struct.pack('<6I8x', len(code), len(part), 20, 4, USED, may) + code + b''.join(q.bytes() for q in part))
        return
    answers = open(sys.argv[4], 'rb'); assert answers.read(16)[:4] == b'CG01'; wrong = n = functions = out = 0; shown, passed = {}, {}
    for a, which, machine, (code, places, data), asked in questions(path, rounds):
        if not asked: out += which == 'bad'; continue
        functions += 1; found = {}
        for may in sorted({q.may for q, _ in asked}):
            for q, c in asked:
                if q.may != may: continue
                n += 1; got = answers.read(832 + 4 * USED); assert len(got) == 832 + 4 * USED, 'the answers end too early'; harm, value = seen(q, got)
                e, again = (emulate.Run(machine, code, places, data, a.tables, a.doors, q.env, {**q.place, 'flush': 1}, seed) for seed in (q.n, q.n + 1))
                if which == 'bad' and e.harm: found.setdefault(harm, e.harm); continue
                if harm == 'does not end' and e.endless: continue
                said, second = [(getattr(x, 'result', None), getattr(x, 'after', None)) for x in (e, again)]
                if said != second and not harm: continue                     # a result that nobody has set
                if harm or value != said: wrong += 1; print(f'{path}:{a.line}: {a.name}, {which}, {c.text if c else q.env}: the processor {harm or value}, the emulator {e.harm or said}')
                elif which == 'good' and c and c.want and '=' not in c.want and value[0] != int(c.want, 0): wrong += 1; print(f'{path}:{c.line}: {a.name}: {value[0]} and not {c.want}')
        if which == 'bad':
            real = [h for h in found if h]
            if real: shown[a.name] = ', '.join(real)
            else: passed[a.name] = next(iter(found.values()), 'no harm in these runs')
    assert not answers.read(1), 'more answers than questions'
    print(f'{functions} functions, {n} calls. The good ones, and the bad ones where they do no harm: {wrong} differences from the emulator\nThe processor showed the harm of {len(shown)} bad ones. It let {len(passed)} pass, which only somebody who watches each access can see:')
    for k, v in passed.items(): print(f'  {k}: {v}')
    print(f'{out} attacks left out'); sys.exit(wrong > 0)
if __name__ == '__main__': main()
