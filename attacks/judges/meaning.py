#!/usr/bin/env python3
"""Whether rows mean what the page says. Random functions in rows go through `canary make`. What the machine code does on the
processor is compared with a model in here, which was written from tools/PAGE.md and knows nothing about the translator.
usage: meaning.py CANARY x86-64|arm64 SECONDS [SEED] [KEEP: a directory for texts that went wrong]"""
import math, os, random, struct, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
M64 = 2 ** 64 - 1
def bits(t): return int(t[1:])
def signed(t): return t[0] == 'i'
def wrap(v, t):
    v &= (1 << bits(t)) - 1
    return v - (1 << bits(t)) if signed(t) and v >> bits(t) - 1 else v
def low(t): return -(1 << bits(t) - 1) if signed(t) else 0
def high(t): return (1 << bits(t) - signed(t)) - 1
def same(u, t): return low(t) <= low(u) and high(u) <= high(t)
def stands(t, u): return bits(t) == bits(u) or u == 'u32'            # a name of type u in a row for t
def wide(t): return bits(t) == 64
NAMES = ['u64', 'u64', 'u64', 'i64', 'u32', 'i32']
CELLS = ['u8', 'u16', 'u32', 'u64', 'i8', 'i16', 'i32', 'i64']
class Undefined(Exception): pass          # the page leaves the result open
class Full(Exception): pass               # no register is left for a new name
def was(seed, k):
    x = (seed + k) * 0x9e3779b97f4a7c15 & M64; x ^= x >> 29; x = x * 0xbf58476d1ce4e5b9 & M64; return x >> 56
class Memory:
    def __init__(self, seed): self.seed, self.now = seed, {}
    def read(self, at, n):
        r = bytearray()
        for k in range(at, at + n):
            if k in self.now: r.append(self.now[k])
            elif self.seed is None: raise Undefined
            else: r.append(was(self.seed, k))
        return bytes(r)
    def write(self, at, b):
        for k, v in enumerate(b): self.now[at + k] = v
def get(p, t, i): return wrap(int.from_bytes(p[0].read(p[1] + i * (bits(t) // 8), bits(t) // 8), 'little'), t)
def put(p, t, i, v): p[0].write(p[1] + i * (bits(t) // 8), (v & (1 << bits(t)) - 1).to_bytes(bits(t) // 8, 'little'))
def f32(v):
    try: return struct.unpack('<f', struct.pack('<f', v))[0]
    except OverflowError: return math.copysign(math.inf, v)
def rounded(v, t): return f32(v) if t == 'f32' else v
def tobits(v, t):
    if v != v: raise Undefined
    return int.from_bytes(struct.pack('<f' if t == 'f32' else '<d', v), 'little')
def frombits(n, t): return struct.unpack('<f' if t == 'f32' else '<d', (n & (1 << bits(t)) - 1).to_bytes(bits(t) // 8, 'little'))[0]
def fop(o, a, b, t):
    if o == '+': r = a + b
    elif o == '-': r = a - b
    elif o == '*': r = a * b
    elif b != b or a != a: r = math.nan
    elif b == 0: r = math.nan if a == 0 else math.copysign(math.inf, a) * math.copysign(1, b)
    else: r = a / b
    return rounded(r, t)
def whole_to(n, t):
    """A whole number as the nearest fraction. Python rounds to 64 bits; to 32 it has to be done in one step"""
    if t == 'f64': return float(n)
    a, s = abs(n), n < 0; k = max(0, a.bit_length() - 24); q = a >> k; r = a & (1 << k) - 1
    if k and (r > 1 << k - 1 or r == 1 << k - 1 and q & 1): q += 1
    return math.copysign(float(q << k), -1 if s else 1)
COMPARE = {'<': lambda a, b: a < b, '<=': lambda a, b: a <= b, '>': lambda a, b: a > b, '>=': lambda a, b: a >= b, '==': lambda a, b: a == b, '!=': lambda a, b: a != b}
CALC = {'+': lambda a, b, t: a + b, '-': lambda a, b, t: a - b, '*': lambda a, b, t: a * b, '&': lambda a, b, t: a & b, '|': lambda a, b, t: a | b, '^': lambda a, b, t: a ^ b,
        '<<': lambda a, b, t: a << (b & bits(t) - 1), '>>': lambda a, b, t: a >> (b & bits(t) - 1), '/': lambda a, b, t: a // b, '%': lambda a, b, t: a % b}

class Function:
    def __init__(self, g, name): self.name, self.g = name, g
class Writer:
    """One function, as text and as a list of steps for the model"""
    def __init__(self, r, name, before, tables):
        self.r, self.name, self.before, self.tables = r, name, before, tables
        self.rows, self.steps, self.names, self.k, self.depth = [], [], {}, 0, 0
        r_ = r.random(); self.calls = bool(before) and r_ < .3; self.shared = not self.calls and r_ > .9
        self.bare = r.random() < .5          # never keep or drop: canary has to find out itself what is needed where
        self.fractions = r.random() < .25; self.vectors = r.random() < .25
        self.cell = r.choice(CELLS); size = bits(self.cell) // 8
        self.n = r.choice([16, 16, 24, 32, 64, 300, 40000 // size])
        n = r.randrange(1, 6 if not self.calls else 4); place = r.randrange(n + 1); self.inputs = []; head = []
        for i in range(n + 1):
            keep = 'keep ' if self.calls and not self.bare else ''
            if i == place: head.append(f'{keep}m: {"shared" if self.shared else "write"} {self.cell}[{self.n}]'); self.inputs.append(None)
            else: t = r.choice(CELLS + ['u64'] * 4); a = f'a{i}'; head.append(f'{keep}{a}' + (f': {t}' if t != 'u64' or r.random() < .3 else '')); self.inputs.append((a, t)); self.names[a] = ('i' if signed(t) else 'u') + str(max(32, bits(t)))
        self.mem = place; self.kept = set(self.names)
        self.result = r.choice(CELLS + ['u64', 'i64']); self.head = f'fn {name}({", ".join(head)}) -> {self.result}'
        self.locked, self.pinned, self.loops = set(), set(), False; self.fr = {}; self.ve = {}; self.pt = {'m': (self.cell, self.n)}; self.body()
    # ---- small things
    def say(self, text, step=None): self.rows.append('  ' + '  ' * self.depth + text); step and self.steps.append(step)
    def new(self): self.k += 1; return f'x{self.k}'
    def num(self, t):
        r = self.r; k = r.randrange(6)
        if k == 0: v = r.randrange(0, 20)
        elif k == 1: v = (1 << r.randrange(0, bits(t))) + r.choice([-1, 0, 1])
        elif k == 2: v = r.choice([low(t), high(t), high(t) - 1, low(t) + 1, 0, high(t) // 2])
        elif k == 3: v = r.getrandbits(bits(t))
        elif k == 4: v = -r.randrange(1, 300)
        else: v = r.choice([127, 128, 129, 255, 256, 4095, 4096, 4097, 2 ** 31 - 1, 2 ** 31, 2 ** 32 - 1, 2 ** 32, -128, -129, -4095, -4096, -2 ** 31, -2 ** 31 - 1])
        return min(max(v, low(t)), high(t))
    def show(self, v): return (('-' if v < 0 else '') + hex(abs(v))) if self.r.random() < .3 else str(v)
    def pick(self, ok=lambda t: True):
        l = [a for a, t in self.names.items() if ok(t)]; a = self.r.choice(l) if l else None; self.pinned.add(a); return a
    def count(self): return len(self.names) + len(self.pt)
    def full(self): self.room(); return self.count() > 10
    def room(self):
        while self.count() > 8:
            l = [a for a in self.names if a not in self.locked and a not in self.pinned]
            if not l: break
            a = self.r.choice(l); self.bare or self.say(f'drop {a}'); del self.names[a]
    def target(self, t=None, fits=None):
        """A name for the result: text, name, type. fits: types whose numbers come without a written type"""
        r = self.r; ok = lambda u: t is None or u in t
        a = self.pick(ok) if r.random() < .45 else None
        if a:
            u = self.names[a]; write = fits and not same(fits, u) or r.random() < .1; return a + (f': {u}' if write else ''), a, u
        if self.full():
            l = [(a, u) for a, u in self.names.items() if ok(u)]
            if not l: raise Full
            a, u = r.choice(l); return a + (f': {u}' if fits and not same(fits, u) else ''), a, u
        a = self.new(); u = r.choice([x for x in NAMES if ok(x)])
        write = u != 'u64' or fits and not same(fits, u) or r.random() < .1
        keep = ''
        if self.calls and not self.bare and r.random() < .5 and len([b for b in self.names if b in self.kept]) < 5: keep = 'keep '; self.kept.add(a)
        return keep + a + (f': {u}' if write else ''), a, u
    def second(self, t, turn=False):
        """A name or a number for a row that counts as t"""
        y = self.pick(lambda u: turn or stands(t, u)) if self.r.random() < .6 else None
        if y: return y, lambda e: e[y]
        v = self.r.randrange(bits(t)) if turn else self.num(t); return self.show(v), lambda e: v
    def put(self, a, u, f): self.pinned.add(a); self.steps.append(lambda e: e.__setitem__(a, wrap(f(e), u))); self.names[a] = u
    # ---- rows
    def calculate(self):
        r = self.r; o = r.choice(['+', '+', '-', '-', '*', '&', '|', '^', '<<', '>>', '>>', '/', '%']); turn = o in ('<<', '>>'); f = CALC[o]
        if o in '/%': return self.divide(o)
        how = r.randrange(5)
        if how == 0 and self.names:
            x = self.pick(); t = self.names[x]; b, g = self.second(t, turn); self.say(f'{x} {o}= {b}'); return self.put(x, t, lambda e: f(e[x], g(e), t))
        text, x, t = self.target()
        if how == 1:
            z = self.pick(lambda u: turn or stands(t, u))
            if z: v = self.num(t); self.say(f'{text} = {self.show(v)} {o} {z}'); return self.put(x, t, lambda e: f(v, e[z], t))
        y = self.pick(lambda u: stands(t, u))
        if not y: v = self.num(t); self.say(f'{text} = {self.show(v)}'); return self.put(x, t, lambda e: v)
        b, g = self.second(t, turn); self.say(f'{text} = {y} {o} {b}'); self.put(x, t, lambda e: f(e[y], g(e), t))
    def divide(self, o):
        z = self.pick(lambda u: not signed(u))
        if not z or self.depth > 1: return
        text, x, t = self.target(['u64', 'u32'] if self.names[z] == 'u32' else ['u64'])
        if x == z or x not in self.names and False: return
        y = self.pick(lambda u: stands(t, u) and not signed(u)); v = self.num(t); f = CALC[o]
        born = x not in self.names; l = self.new()
        if born: self.say(f'{text} = 0'); self.put(x, t, lambda e: 0)
        self.say(f'if {z} == 0 -> {l}')
        if y and self.r.random() < .8: self.say(f'{x} = {y} {o} {z}'); g = lambda e: e[y]
        else: self.say(f'{x} = {self.show(v)} {o} {z}'); g = lambda e: v
        self.say(f'link {l}'); self.steps.append(lambda e: e[z] and e.__setitem__(x, f(g(e), e[z], t)))
    def plain(self):
        y = self.pick()
        if self.r.random() < .3 or not y: text, x, t = self.target(); v = self.num(t); self.say(f'{text} = {self.show(v)}'); return self.put(x, t, lambda e: v)
        text, x, t = self.target(fits=self.names[y]); self.say(f'{text} = {y}'); self.put(x, t, lambda e: e[y])
    def comparison(self):
        x = self.pick(); o = self.r.choice(list(COMPARE)); t = self.names[x]
        y = self.pick(lambda u: u == t or {u, t} in ({'u32', 'u64'}, {'u32', 'i64'})) if self.r.random() < .5 else None
        if y: return f'{x} {o} {y}', lambda e: COMPARE[o](e[x], e[y])
        v = self.num(t); return f'{x} {o} {self.show(v)}', lambda e: COMPARE[o](e[x], v)
    def choose(self):
        if not self.names: return
        text, x, t = self.target(); like = lambda u: u == t or u == 'u32' and wide(t)
        def one():
            y = self.pick(like) if self.r.random() < .7 else None
            if y: return y, lambda e: e[y]
            v = self.num(t); return self.show(v), lambda e: v
        (a, f), (b, g) = one(), one(); c, h = self.comparison(); self.say(f'{text} = {a} if {c} else {b}'); self.put(x, t, lambda e: f(e) if h(e) else g(e))
    def single(self):
        y = self.pick()
        if not y: return
        u = self.names[y]; n = bits(u); k = self.r.randrange(3)
        if k == 0:
            text, x, t = self.target(); self.say(f'{text} = first {y}')
            def f(e):
                v = e[y] & (1 << n) - 1
                if v == 0: raise Undefined
                return (v & -v).bit_length() - 1
            return self.put(x, t, f)
        text, x, t = self.target([t for t in NAMES if stands(t, u)])
        if k == 1: self.say(f'{text} = swap {y}'); return self.put(x, t, lambda e: int.from_bytes((e[y] & (1 << n) - 1).to_bytes(n // 8, 'little'), 'big'))
        c = self.r.randrange(n); self.say(f'{text} = rotate {y} {c}'); self.put(x, t, lambda e: (e[y] & (1 << n) - 1) >> c | (e[y] << n - c) & (1 << n) - 1)
    def product(self):
        r = self.r; plain = lambda t: not signed(t); y, z = self.pick(plain), self.pick(plain)
        if not y: return
        if r.random() < .4: text, x, t = self.target(['u64']); self.say(f'{text} = top {y} * {z}'); return self.put(x, t, lambda e: e[y] * e[z] >> 64)
        l = [a for a in self.names if wide(self.names[a]) and self.names[a] == 'u64']
        if r.random() < .5 and len(l) > 1:
            a, b = r.sample(l, 2); any_ = lambda t: stands('u64', t); y, z = self.pick(any_), self.pick(any_); o = r.choice('+-')
            def step(e): v = (e[a] | e[b] << 64); w = (e[y] & M64) + (e[z] & M64) * 2 ** 64; v = v + w if o == '+' else v - w; e[a], e[b] = v & M64, v >> 64 & M64
            self.say(f'{a} {b} {o}= {y} {z}'); return self.steps.append(step)
        if self.full() or self.count() > 9: return
        a, b = (r.sample(l, 2) if len(l) > 1 and r.random() < .5 else (self.new(), self.new()))
        def step(e): v = e[y] * e[z]; e[a], e[b] = v & M64, v >> 64
        self.say(f'{a} {b} = {y} * {z}'); self.names[a] = self.names[b] = 'u64'; self.steps.append(step)
    # ---- memory
    def place(self, n, extra=1):
        """A place below n - extra + 1: text and value. Shown to be inside by a mask"""
        r = self.r; n = n - extra + 1
        if r.random() < .3: c = r.choice([0, n - 1, r.randrange(n)]); return str(c), lambda e: c
        y = self.pick(lambda t: t != 'i32')
        if not y or self.full(): return '0', lambda e: 0
        k = r.randrange(0, n.bit_length()); mask = (1 << k) - 1; c = r.choice([0, n - 1 - mask, r.randrange(n - mask)]); i = self.new(); t = self.names[y]
        over = r.choice([0, 0, r.randrange(1, 9)]) if t != 'i64' else 0
        self.say(f'{i}: {t} = {y} & {mask}' if t != 'u64' else f'{i} = {y} & {mask}'); self.put(i, t, lambda e: e[y] & mask)
        if over: self.say(f'{i} += {over + c}'); self.put(i, t, lambda e: e[i] + over + c); return f'{i} - {over}', lambda e: e[i] - over
        return f'{i} + {c}' if c or r.random() < .1 else i, lambda e: e[i] + c
    def memory(self):
        r = self.r
        if self.shared: return self.together()
        p = r.choice(list(self.pt)); t, n = self.pt[p]
        if n == 0: return
        i, at = self.place(n)
        if r.random() < .5:
            text, x, u = self.target(fits=t); self.say(f'{text} = {p}[{i}]'); return self.put(x, u, lambda e: get(e[p], t, at(e)))
        if p.startswith('t'): return
        y = self.pick(lambda u: bits(t) < 64 or u != 'i32') if r.random() < .6 else None
        if y: self.say(f'{p}[{i}] = {y}'); self.steps.append(lambda e: put(e[p], t, at(e), e[y]))
        else: v = self.num(t); self.say(f'{p}[{i}] = {self.show(v)}'); self.steps.append(lambda e: put(e[p], t, at(e), v))
    def together(self):
        r = self.r; t = self.cell; i, at = self.place(self.n); k = r.randrange(8)
        y = self.pick(lambda u: bits(t) < 64 or u != 'i32') if r.random() < .6 else None
        if y: b, g = y, lambda e: e[y]
        else: v = self.num(t); b, g = self.show(v), lambda e: v
        def old(text, x, u, f):
            def step(e): v = get(e['m'], t, at(e)); w = f(e, v); w is None or put(e['m'], t, at(e), w); e[x] = wrap(v, u)
            self.say(text); self.steps.append(step); self.names[x] = u
        if k == 0: text, x, u = self.target(fits=t); return old(f'{text} = m[{i}]', x, u, lambda e, v: None)
        if k == 1: self.say(f'm[{i}] = {b}'); return self.steps.append(lambda e: put(e['m'], t, at(e), g(e)))
        if k < 5:
            o = r.choice(['add', 'and', 'or', 'xor']); f = CALC[{'add': '+', 'and': '&', 'or': '|', 'xor': '^'}[o]]
            self.say(f'{o} m[{i}] {b}'); return self.steps.append(lambda e: put(e['m'], t, at(e), f(get(e['m'], t, at(e)), g(e), t)))
        text, x, u = self.target(fits=t)
        if k == 5: return old(f'{text} = add m[{i}] {b}', x, u, lambda e, v: v + g(e))
        if k == 6: return old(f'{text} = exchange m[{i}] {b}', x, u, lambda e, v: g(e))
        z = self.pick(lambda u: bits(t) < 64 or u != 'i32')
        if z: return old(f'{text} = compare m[{i}] {b} {z}', x, u, lambda e, v: e[z] if wrap(g(e), t) == v else None)
    def view(self):
        if self.shared or len(self.pt) > 2 or self.calls or self.depth or self.count() > 8: return
        r = self.r; t = r.choice(CELLS); size = bits(t) // 8; q = 'q' + self.new(); k = r.randrange(4)
        if k == 0: n = r.randrange(1, 7); self.say(f'{q}: local {t}[{n}]'); self.steps.append(lambda e: e.__setitem__(q, (Memory(None), 0))); self.pt[q] = (t, n); return [self.fill(q, t, j) for j in range(n)]
        if k == 1 and self.tables: name, t, l = r.choice(self.tables); m = Memory(None); q = 't' + q; self.say(f'{q} = {name}'); [put((m, 0), t, j, v) for j, v in enumerate(l)]; self.steps.append(lambda e: e.__setitem__(q, (m, 0))); self.pt[q] = (t, len(l)); return
        whole = self.n * (bits(self.cell) // 8)
        if k == 2: self.say(f'{q}: {t}[] = m'); self.steps.append(lambda e: e.__setitem__(q, e['m'])); self.pt[q] = (t, whole // size); return
        y = self.pick(lambda t: t in ('u32', 'u64'))
        if not y: return
        i = self.new(); u = self.names[y]; self.room(); self.say(f'{i}: {u} = {y} & 7'); self.put(i, u, lambda e: e[y] & 7); self.say(f'{q}: {t}[] = m + {i}'); self.steps.append(lambda e: e.__setitem__(q, (e['m'][0], e['m'][1] + e[i]))); self.pt[q] = (t, (whole - 7) // size)
    def fill(self, q, t, j): v = self.num(t); self.say(f'{q}[{j}] = {self.show(v)}'); self.steps.append(lambda e: put(e[q], t, j, v))
    # ---- vectors
    def vector(self):
        r = self.r
        if self.shared: return
        lanes = {'u8x16': 1, 'u16x8': 2, 'u32x4': 4, 'u64x2': 8}
        def cut(b, n): return [int.from_bytes(b[i:i + n], 'little') for i in range(0, 16, n)]
        def glue(l, n): return b''.join((v & (1 << 8 * n) - 1).to_bytes(n, 'little') for v in l)
        def new(t): a = r.choice([v for v, u in self.ve.items() if u == t] or [None]) if r.random() < .4 or len(self.ve) > 8 else None; return (a, a) if a else (f'v{self.k + 1}: {t}', 'v' + self.new()[1:])
        k = r.randrange(10); t = r.choice(list(lanes)); n = lanes[t]; like = [v for v, u in self.ve.items() if u == t]
        def give(text, x, f, t=t): self.say(text); self.ve[x] = t; self.steps.append(lambda e: e.__setitem__(x, f(e)))
        if len(self.ve) > 8 and not like: return
        if k == 0: text, x = new(t); return give(f'{text} = 0', x, lambda e: bytes(16))
        if k == 1:
            y = self.pick(lambda u: n < 8 or u != 'i32')
            if y: text, x = new(t); return give(f'{text} = splat {y}', x, lambda e: glue([e[y]] * (16 // n), n))
        if k in (2, 3):
            p = r.choice(list(self.pt)); c, m = self.pt[p]; size = bits(c) // 8; count = (16 + size - 1) // size
            if m < count or p.startswith('t') and k == 3: return
            i, at = self.place(m, count)
            if k == 2: text, x = new(t); return give(f'{text} = {p}[{i}]', x, lambda e: e[p][0].read(e[p][1] + at(e) * size, 16))
            if self.ve: y = r.choice(list(self.ve)); self.say(f'{p}[{i}] = {y}'); return self.steps.append(lambda e: e[p][0].write(e[p][1] + at(e) * size, e[y]))
        if not like: text, x = new(t); return give(f'{text} = 0', x, lambda e: bytes(16))
        y, z = r.choice(like), r.choice(like)
        if k in (4, 5, 6):
            o = r.choice(['+', '-', '&', '|', '^', '==']); f = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '&': lambda a, b: a & b, '|': lambda a, b: a | b, '^': lambda a, b: a ^ b, '==': lambda a, b: -(a == b)}[o]
            if r.random() < .3 and o != '==': return give(f'{y} {o}= {z}', y, lambda e: glue(map(f, cut(e[y], n), cut(e[z], n)), n))
            text, x = new(t); return give(f'{text} = {y} {o} {z}', x, lambda e: glue(map(f, cut(e[y], n), cut(e[z], n)), n))
        if k == 7 and n < 8:
            u = {1: 'u16x8', 2: 'u32x4', 4: 'u64x2'}[n]; h = r.randrange(2)
            if len(self.ve) > 8 and u not in self.ve.values(): return
            text, x = new(u); return give(f'{text} = {["low", "high"][h]} {y}', x, lambda e: glue(cut(e[y], n)[h * 8 // n:][:8 // n], 2 * n), u)
        if k == 8 and n in (1, 8): text, x, u = self.target(['u64', 'i64']); self.say(f'{text} = total {y}'); return self.put(x, u, lambda e: sum(cut(e[y], n)))
        if k == 9:
            place = lambda e: next((i for i, b in enumerate(e[y]) if b > 127), 16)
            if r.random() < .5: text, x, u = self.target(); self.say(f'{text} = first {y}'); return self.put(x, u, place)
            w = r.choice(['any', 'none']); x = self.pick(); l = self.new()
            if x: t = self.names[x]; v = self.num(t); self.say(f'if {w} {y} -> {l}'); self.say(f'{x} = {self.show(v)}'); self.say(f'link {l}'); self.steps.append(lambda e: (place(e) < 16) == (w == 'any') or e.__setitem__(x, v))
    # ---- fractions
    def fraction(self):
        r = self.r
        if self.calls: return
        def new(t): a = r.choice([v for v, u in self.fr.items() if u == t] or [None]) if r.random() < .4 or len(self.fr) > 4 else None; return (a, a) if a else (f'f{self.k + 1}: {t}', 'f' + self.new()[1:])
        def give(text, x, t, f): self.say(text); self.fr[x] = t; self.steps.append(lambda e: e.__setitem__(x, f(e)))
        def number():
            a = r.choice([0, 1, 2, 3, 10, 100, r.randrange(10 ** 6), r.randrange(10 ** 12)]); d = '' if r.random() < .4 else '.' + str(r.randrange(1, 10 ** 5)).zfill(5); s = r.choice(['', '', '-']); from fractions import Fraction
            v = Fraction(str(a) + d); return f'{s}{a}{d}', lambda t: math.copysign(nearest(v, t), -1 if s else 1)
        t = r.choice(['f64', 'f64', 'f32']); like = [v for v, u in self.fr.items() if u == t]; k = r.randrange(9)
        if not like and len(self.fr) > 4: return
        if k == 0 or not like:
            text, x = new(t); y = self.pick(lambda u: not (t == 'f32' and u == 'u64'))
            if y and r.random() < .6: return give(f'{text} = {y}', x, t, lambda e: whole_to(e[y], t))
            if r.random() < .3:
                y = self.pick(lambda u: bits(u) == bits(t))
                if y:
                    def f(e): v = frombits(e[y], t); tobits(v, t); return v
                    return give(f'{text} = bits {y}', x, t, f)
            c, v = number(); w = v(t); return give(f'{text} = {c}', x, t, lambda e: w)
        y, z = r.choice(like), r.choice(like)
        if k in (1, 2, 3):
            o = r.choice('+-*/'); c, v = number(); w = v(t); how = r.randrange(4)
            if how == 0: return give(f'{y} {o}= {z}', y, t, lambda e: fop(o, e[y], e[z], t))
            text, x = new(t)
            if how == 1: return give(f'{text} = {y} {o} {c}', x, t, lambda e: fop(o, e[y], w, t))
            if how == 2: return give(f'{text} = {c} {o} {y}', x, t, lambda e: fop(o, w, e[y], t))
            return give(f'{text} = {y} {o} {z}', x, t, lambda e: fop(o, e[y], e[z], t))
        if k == 4:
            text, x = new(t)
            if r.random() < .5: return give(f'{text} = abs {y}', x, t, lambda e: abs(e[y]))
            return give(f'{text} = sqrt {y}', x, t, lambda e: rounded(math.sqrt(e[y]), t) if e[y] >= 0 else math.nan)
        if k == 5:
            u = 'f32' if t == 'f64' else 'f64'
            if len(self.fr) > 4 and u not in self.fr.values(): return
            text, x = new(u); return give(f'{text} = {y}', x, u, lambda e: rounded(e[y], u))
        if k == 6: text, x, u = self.target(['u64', 'i64'] if t == 'f64' else ['u32', 'i32']); self.say(f'{text} = bits {y}'); return self.put(x, u, lambda e: tobits(e[y], t))
        if k == 7:
            text, x, u = self.target(['i64']); self.say(f'{text} = whole {y}')
            def f(e):
                if e[y] != e[y] or abs(e[y]) >= 2 ** 63: raise Undefined
                return int(e[y])
            return self.put(x, u, f)
        o = r.choice(list(COMPARE)); l = self.new(); x = self.pick()
        if not x: return
        if r.random() < .3: c, v = number(); w = v(t); f = lambda e: COMPARE[o](e[y], w)
        else: c, f = z, lambda e: COMPARE[o](e[y], e[z])
        v = self.num(self.names[x]); self.say(f'if {y} {o} {c} -> {l}'); self.say(f'{x} = {self.show(v)}'); self.say(f'link {l}'); self.steps.append(lambda e: f(e) or e.__setitem__(x, v))
    # ---- the way through
    def inside(self, n):
        """Rows in a block of their own. Names that begin in it end with it"""
        names, ve, fr, steps, locked = dict(self.names), dict(self.ve), dict(self.fr), self.steps, self.locked; self.steps = []; self.depth += 1; self.locked = set(names)
        for _ in range(n): self.row()
        gone = [a for a in self.names if a not in names] + [a for a in list(self.ve) + list(self.fr) if a not in ve and a not in fr]
        if gone: self.say('drop ' + ', '.join(gone))
        inner, self.steps = self.steps, steps; self.names = {a: t for a, t in names.items() if a in self.names}; self.ve, self.fr = {a: t for a, t in ve.items() if a in self.ve}, fr; self.depth -= 1; self.locked = locked; return inner
    def branch(self):
        if not self.names or self.depth > 1: return
        c, h = self.comparison(); l = self.new(); self.say(f'if {c} -> {l}'); inner = self.inside(self.r.randrange(1, 5)); self.say(f'link {l}')
        def step(e):
            if not h(e): run(inner, e)
        self.steps.append(step)
    def loop(self):
        if self.depth or self.full(): return
        k, l, n = self.new(), self.new(), self.r.randrange(1, 6); t = self.r.choice(NAMES); self.say(f'{k}: {t} = {n}'); self.say(f'link {l}')
        self.loops = True; inner = self.inside(self.r.randrange(1, 6)); self.loops = False; self.say(f'{k} -= 1'); self.say(f'if {k} != 0 -> {l}')
        def step(e):
            for _ in range(n): run(inner, e)
        self.steps.append(step)
    def call(self):
        r = self.r; size = self.n * (bits(self.cell) // 8); l = [f for f in self.before if f.n * (bits(f.cell) // 8) <= size and bits(f.cell) <= bits(self.cell) and not f.shared]
        if not self.calls or not l or self.loops: return
        f = r.choice(l); values = []; say = []
        for i in f.inputs:
            if i is None: say.append('m'); values.append(lambda e: e['m']); continue
            t = i[1]; y = self.pick(lambda u: bits(t) < 64 or u != 'i32') if r.random() < .7 else None
            if y: say.append(y); values.append(lambda e, y=y, t=t: wrap(e[y], t))
            else: v = self.num(t); say.append(self.show(v)); values.append(lambda e, v=v: v)
        if r.random() < .2: text = f'{f.name}({", ".join(say)})'; x = None
        else:
            text, x, t = self.target(fits=f.result); text = f'{text} = {f.name}({", ".join(say)})'
        self.say(text); lost = [a for a in self.names if a not in self.kept]
        if self.bare: lost = [a for a in self.names if a != x and a not in self.locked]; r.shuffle(lost); lost = lost[max(0, 5 - len(self.locked) - len(self.pt)):]
        lost = [a for a in lost if a != x and a in self.names] + list(self.ve); self.ve = {}
        for a in lost: self.names.pop(a, None)
        if lost and not self.bare: self.say('drop ' + ', '.join(lost))
        def step(e):
            v = f.run([g(e) for g in values])
            for a in lost: e.pop(a, None)
            if x: e[x] = wrap(v, t)
        self.steps.append(step)
        if x: self.names[x] = t
    def row(self):
        self.pinned = set()
        try: self.one()
        except Full: pass
    def one(self):
        k = self.r.random()
        if self.fractions and k < .3: return self.fraction()
        if self.vectors and k < .35: return self.vector()
        self.r.choice([self.calculate] * 9 + [self.plain] * 3 + [self.choose] * 3 + [self.single] * 2 + [self.product] * 2 + [self.memory] * 6 + [self.view] + [self.branch] * 2 + [self.loop] + [self.call] * 5)()
    def body(self):
        for _ in range(self.r.randrange(3, 22)): self.row()
        x = self.pick(lambda u: bits(self.result) < 64 or u != 'i32'); t = self.result
        if x and self.r.random() < .95: self.say(f'return {x}'); self.back = lambda e: wrap(e[x], t)
        else: v = self.num(t); self.say(f'return {self.show(v)}'); self.back = lambda e: v
    def text(self): return '\n'.join([self.head] + self.rows) + '\n'
    def run(self, a):
        e = {}
        for i, v in zip(self.inputs, a): e['m' if i is None else i[0]] = v if i is None else wrap(v, i[1])
        run(self.steps, e); return self.back(e)
def run(steps, e):
    for s in steps: s(e)
def nearest(v, t):
    """The fraction nearest to v, ties to the even one. v is exact"""
    if v == 0: return 0.0
    d = 24 if t == 'f32' else 53; e = 0
    while v >= 1 << d: v /= 2; e += 1
    while v < 1 << d - 1: v *= 2; e -= 1
    q = v.numerator // v.denominator; r = v - q
    if r > 1 / 2 or r == 1 / 2 and q & 1: q += 1
    return math.ldexp(q, e)
def image(module):
    D, F, T, L, code, data, notes, names = struct.unpack_from('<8I', module, 8); up = lambda x: (x + 63) // 64 * 64; r = 64 + 4 * D; at = up(r + 16 * F + 24 * T + 8 * L)
    return module[at:at + up(code) + data], [struct.unpack_from('<I', module, r + 16 * i)[0] for i in range(F)]
def judge(canary, machine, seed, runner, keep, counts):
    r = random.Random(seed); tables = []; text = ''
    for i in range(r.randrange(3)):
        t = r.choice(CELLS); l = [wrap(r.getrandbits(64), t) if r.random() < .5 else r.randrange(100) for _ in range(r.randrange(1, 40))]; tables.append((f'tab{i}', t, l)); text += f'table tab{i}: {t} = {" ".join(map(str, l))}\n'
    fs = []
    for i in range(r.randrange(1, 9)): fs.append(Writer(r, f'f{i}', fs[:], tables))
    text += '\n'.join(f.text() for f in fs)
    p = subprocess.run([canary, 'make', '-', '--for', machine, '-o', '-'], input=text.encode(), capture_output=True); counts['texts'] += 1
    def save(what):
        if keep: open(os.path.join(keep, f'{what}-{machine}-{seed}.txt'), 'w').write(text)
    if p.returncode:
        said = p.stderr.decode(errors='replace').strip().splitlines()[0]; counts['refused'] += 1; save('refused'); print(f'{seed}: not accepted: {said}', flush=True); return
    img, at = image(p.stdout); cases = []; data = struct.pack('<I', len(img)) + img
    for f, place in zip(fs, at):
        counts['functions'] += 1; counts['rows'] += len(f.rows)
        for _ in range(12):
            a = [r.choice([r.getrandbits(64), r.getrandbits(r.randrange(1, 64)), r.randrange(20), (1 << r.randrange(64)) - r.randrange(3) & M64, M64 - r.randrange(5)]) for _ in range(6)]; s = r.getrandbits(48)
            m = Memory(s); b = list(a[:len(f.inputs)]); b[f.mem] = (m, 4096)
            try: v = f.run(b)
            except Undefined: counts['open'] += 1; continue
            cases.append((f, a, s, v, {k: x for k, x in m.now.items() if x != was(s, k)})); data += b''
            cases[-1] += (struct.pack('<IIQ6Q', place, f.mem, s, *a),)
    data += struct.pack('<I', len(cases)) + b''.join(c[5] for c in cases)
    q = subprocess.run(runner, input=data, capture_output=True); out = q.stdout; k = 0
    if q.returncode: counts['wrong'] += 1; save('stopped'); print(f'{seed}: THE FUNCTIONS STOPPED with {q.returncode}', flush=True); return
    for f, a, s, v, change, _ in cases:
        got, n = struct.unpack_from('<QI', out, k); k += 12; now = {}
        for _ in range(n): now[struct.unpack_from('<I', out, k)[0]] = out[k + 4]; k += 5
        size = 64 if bits(f.result) == 64 else 32; counts['runs'] += 1
        if got & (1 << size) - 1 != v & (1 << size) - 1 or now != change:
            counts['wrong'] += 1; save('wrong'); print(f'{seed}: {f.name} IS WRONG: inputs {[hex(x) for x in a[:len(f.inputs)]]} gives {hex(got)}, should be {hex(v & (1 << size) - 1)}; memory {"differs" if now != change else "as it should be"}', flush=True); return
def main():
    canary, machine, seconds = sys.argv[1], sys.argv[2], float(sys.argv[3]); seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1; keep = sys.argv[5] if len(sys.argv) > 5 else None
    where = tempfile.mkdtemp(); o = os.path.join(where, 'meaning'); arm = machine == 'arm64'
    subprocess.run([*(['aarch64-linux-gnu-gcc', '-static'] if arm else ['gcc']), '-O2', os.path.join(HERE, 'meaning.c'), '-o', o], check=True)
    runner = (['qemu-aarch64'] if arm else []) + [o]; counts = dict.fromkeys(['texts', 'functions', 'rows', 'runs', 'open', 'refused', 'wrong'], 0); end = time.time() + seconds
    if keep: os.makedirs(keep, exist_ok=True)
    while time.time() < end: judge(canary, machine, seed, runner, keep, counts); seed += 1
    print(f'{machine}: {counts["texts"]} texts, {counts["functions"]} functions, {counts["rows"]} rows, {counts["runs"]} runs compared, {counts["open"]} left open by the page. {counts["refused"]} texts not accepted, {counts["wrong"]} wrong'); sys.exit(counts['wrong'] > 0)
if __name__ == '__main__': main()
