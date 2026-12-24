"""What a module claims at its links, read from the bytes by pages 2 and 3 of the rules, and whether it is true.
`Module` takes a module apart and puts it together again. `Watch` runs a function in the emulator of emulate.py, and each time it comes to a link
it compares every claim there with what the registers, the stack and the inputs really are. Written from the text of the rules, without looking at a checker.
A claim that a checker accepts and that is false once is a hole, whether harm follows or not."""
import hashlib, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emulate
from book import WIDTH
up = lambda x: (x + 63) // 64 * 64
M64 = (1 << 64) - 1
KINDS = {1: (0, 2**8 - 1), 2: (0, 2**16 - 1), 3: (0, 2**32 - 1), 4: (0, 2**64 - 1), 5: (-2**7, 2**7 - 1), 6: (-2**15, 2**15 - 1), 7: (-2**31, 2**31 - 1), 8: (-2**63, 2**63 - 1)}
def n_(v):
    o = b''
    while v > 127: o += bytes([v & 127 | 128]); v >>= 7
    return o + bytes([v])
def z_(v): return n_(2 * v if v >= 0 else -2 * v - 1)
class Reader:
    def __init__(s, b, at=0): s.b, s.at = b, at
    def byte(s): s.at += 1; return s.b[s.at - 1]
    def n(s):
        v = k = 0
        while True:
            c = s.byte(); v |= (c & 127) << k; k += 7
            if c < 128: return v
    def z(s): v = s.n(); return v >> 1 if v & 1 == 0 else -(v >> 1) - 1
    def sum(s): k = s.byte(); c = s.z(); return (c, tuple((s.byte(), s.z()) for _ in range(k)))
def sum_(x): c, t = x; return bytes([len(t)]) + z_(c) + b''.join(bytes([i]) + z_(a) for i, a in t)
class Link:
    """at: the place in the code. names: ranges, each (kind, low, high). regs: [register, width, clear, sum or None]. stack: [depth, four, width, clear, sum]"""
    def __init__(s, at, r=None):
        s.at = at
        if r is None: s.names, s.depth, s.regs, s.stack, s.facts, s.order = [], 0, [], [], [], []; return
        s.names = []
        for _ in range(r.byte()): k = r.byte(); s.names.append((k, *KINDS[k]) if k else (0, r.z(), r.z()))
        s.depth = r.n(); s.regs = []; s.stack = []
        for _ in range(r.byte()): h = r.byte(); w = 64 >> (h >> 5 & 3); s.regs.append([h & 31, w, h >> 7, None if h >> 5 == 4 else r.sum()])
        for _ in range(r.byte()): d = r.n(); h = r.byte(); s.stack.append([d, h & 1, 64 >> (h >> 5 & 3), h >> 7, r.sum()])
        s.facts = [r.sum() for _ in range(r.byte())]; s.order = []
    def bytes(s):
        o = bytes([len(s.names)]) + b''.join(bytes([k]) if k else b'\0' + z_(a) + z_(b) for k, a, b in s.names) + n_(s.depth) + bytes([len(s.regs)])
        code = lambda w, c: {64: 0, 32: 1, 16: 2, 8: 3}[w] << 5 | c << 7
        for r, w, c, x in s.regs: o += bytes([r | (0x80 if x is None else code(w, c))]) + (b'' if x is None else sum_(x))
        o += bytes([len(s.stack)]) + b''.join(n_(d) + bytes([four | code(w, c)]) + sum_(x) for d, four, w, c, x in s.stack)
        return o + bytes([len(s.facts)]) + b''.join(map(sum_, s.facts)) + b''.join(map(sum_, s.order))
class Function: pass
class Module:
    def __init__(s, b):
        assert b[:4] == b'CN02'; s.machine, s.apart = b[4], b[5]; d, f, t, l, cl, dl, nl, ml = struct.unpack_from('<8I', b, 8); at = 64
        s.doors = struct.unpack_from(f'<{d}I', b, at); at += 4 * d; F = [struct.unpack_from('<4I', b, at + 16 * i) for i in range(f)]; at += 16 * f
        s.tables = [struct.unpack_from('<IIQII', b, at + 24 * i) for i in range(t)]; at += 24 * t; L = [struct.unpack_from('<2I', b, at + 8 * i) for i in range(l)]; at = up(at + 8 * l)
        s.code = b[at:at + cl]; at = up(at + cl); s.data = b[at:at + dl]; at = up(at + dl); notes = b[at:at + nl]; at = up(at + nl); s.names = b[at:at + ml]
        s.front = notes[:F[0][2]]; s.contracts = [x[1] for x in F]; s.functions = []
        for i, (p, _, c, first) in enumerate(F):
            g = Function(); s.functions.append(g); g.at = p; r = Reader(notes, c); g.block = (r.n(), r.n()); g.tables = [r.n() for _ in range(r.byte())]
            g.parts = [(r.sum(), r.byte()) for _ in range(r.byte())]; g.order = r.byte(); last = F[i + 1][3] if i + 1 < f else l; g.links = []
            for p2, q in L[first:last]:
                assert q == r.at; k = Link(p2, r); k.order = [r.sum() for _ in range(g.order)]; g.links.append(k)
            g.answers = notes[r.at:F[i + 1][2] if i + 1 < f else nl]
    def bytes(s):
        notes = s.front; F = []; L = []
        for g, c in zip(s.functions, s.contracts):
            F.append((g.at, c, len(notes), len(L))); notes += n_(g.block[0]) + n_(g.block[1]) + bytes([len(g.tables)]) + b''.join(map(n_, g.tables)) + bytes([len(g.parts)]) + b''.join(sum_(x) + bytes([k]) for x, k in g.parts) + bytes([g.order])
            for k in g.links: L.append((k.at, len(notes))); notes += k.bytes()
            notes += g.answers
        h = b'CN02' + bytes([s.machine, s.apart, 0, 0]) + struct.pack('<8I', len(s.doors), len(F), len(s.tables), len(L), len(s.code), len(s.data), len(notes), len(s.names)) + bytes(24)
        h += b''.join(struct.pack('<I', x) for x in s.doors) + b''.join(struct.pack('<4I', *x) for x in F) + b''.join(struct.pack('<IIQII', *x) for x in s.tables) + b''.join(struct.pack('<2I', *x) for x in L)
        for part in (s.code, s.data, notes, s.names): h += bytes(up(len(h)) - len(h)) + part
        return h + hashlib.sha256(h).digest()
def solve(claims, ranges, known):
    """claims: (width, value, sum), each meaning value = sum mod 2^width. Finds what the names of a link stand for as far as that is clear.
    Gives the names, and what cannot be true."""
    v = dict(known); wrong = []; left = list(claims); go = True
    while go:
        go = False
        for c in list(left):
            w, x, (k, t) = c; open_ = [(i, a) for i, a in t if i not in v]
            rest = x - k - sum(a * v[i] for i, a in t if i in v); m = 1 << w
            if not open_: left.remove(c); go = True; wrong += [('value', c)] if rest % m else []; continue
            if len(open_) > 1: continue
            i, a = open_[0]; g = 1
            while a % (2 * g) == 0 and g < m: g *= 2
            if rest % g: left.remove(c); go = True; wrong.append(('value', c)); continue
            n = m // g; lo, hi = ranges[i]; y = rest // g * pow(a // g, -1, n) % n if n > 1 else 0; y = lo + (y - lo) % n
            if y > hi: left.remove(c); go = True; wrong.append(('range', c, i)); continue
            if y + n > hi: v[i] = y; left.remove(c); go = True
    return v, wrong
class Watch(emulate.Run):
    """lies: what was claimed and not true, at the first link where that happened"""
    def __init__(s, module, machine, code, places, data_at, tables, doors, env, place, seed, limit=20000):
        s.g = module.functions[-1]; s.module = module; s.lies = None; s.visits = 0; s.at = {k.at: k for k in s.g.links}; s.frame = None; s.arm = module.machine == 2
        super().__init__(machine, code, places, data_at, tables, doors, env, place, seed, limit=limit)
    def names(s):
        """The names of the frame, 3.1"""
        kept = [s.before[n] for n in ('rbx', 'rbp', 'r12', 'r13', 'r14', 'r15')] if s.x86 else [s.before[f'x{i}'] for i in range(19, 30)] + [emulate.BACK]
        v = [s.entry] + kept; where = {i.name: at for at, _, _, i in s.areas}
        for i in s.head.inputs: v.append(where[i.name] if i.name in where else 0 if i.type[0] == 'f' else s.env[i.name])
        for t in s.g.tables: v.append(emulate.CODE + s.data_place + s.module.tables[t][0])
        for (c, t), k in s.g.parts: v.append(c + sum(a * v[i] for i, a in t) >> k)
        return dict(enumerate(v))
    data_place = 0
    def instruction(s, u, at, size, x):
        super().instruction(u, at, size, x)
        k = s.at.get(at - emulate.CODE)
        if k is None or s.harm or s.lies or s.now != len(s.places) - 1: return
        s.visits += 1
        if s.frame is None: s.data_place = up(len(s.module.code)); s.frame = s.names()
        s.lies = s.compare(k)
        if s.lies: u.emu_stop()
    def compare(s, k):
        f = len(s.frame); ranges = {f + i: (a, b) for i, (_, a, b) in enumerate(k.names)}; claims = []
        if s.entry - s.sp != k.depth: return f'depth {s.entry - s.sp} and not {k.depth}'
        order = 'rax rcx rdx rbx rsp rbp rsi rdi r8 r9 r10 r11 r12 r13 r14 r15'.split() if s.x86 else [f'x{i}' for i in range(31)]
        for r, w, clear, x in k.regs:
            if x is None: continue
            v = s.get(order[r])
            if clear and w < 64 and v >> w: return f'{order[r]} is {v:#x} and not below 2^{w}'
            claims.append((w, v & (1 << w) - 1, x, order[r]))
        listed = {r for r, *_ in k.regs}
        for i, r in enumerate([3, 5, 12, 13, 14, 15] if s.x86 else range(19, 31)):
            if r not in listed and s.get(order[r]) != s.frame[1 + i]: return f'{order[r]} is not what it was at the start'
        for d, four, w, clear, x in k.stack:
            v = int.from_bytes(s.u.mem_read(s.entry - d, 4 if four else 8), 'little')
            if clear and w < 64 and v >> w: return f'the stack at -{d} is {v:#x} and not below 2^{w}'
            claims.append((w, v & (1 << w) - 1, x, f'stack -{d}'))
        v, wrong = solve([c[:3] for c in claims], ranges, s.frame)
        if wrong: q = wrong[0]; return f'{q[0]}: {[c[3] for c in claims if c[:3] == q[1]][0]} is {q[1][1]:#x}, claimed {q[1][2]} at {q[1][0]} bits, with {({i: v[i] for i in v if i >= f})}'
        for what, l in (('fact', k.facts), ('order', k.order)):
            for c, t in l:
                if all(i in v for i, _ in t) and c + sum(a * v[i] for i, a in t) < 0: return f'{what}: {c}, {t} is {c + sum(a * v[i] for i, a in t)}, with {({i: v[i] for i in v if i >= f})}'
        return None
