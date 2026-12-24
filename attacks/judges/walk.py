"""The same reading, pages 2 and 5: the way through a function, and the file. See rules.py.
`check(bytes)` judges a module. `make(...)` makes one, or says at which rule it gives up."""
import hashlib, itertools, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rules import *; import book, processors
KEPT = {1: [3, 5, 12, 13, 14, 15], 2: list(range(19, 31))}; REGISTER = {1: dict(enumerate('rax rcx rdx rbx rsp rbp rsi rdi r8 r9 r10 r11 r12 r13 r14 r15'.split())), 2: {i: f'x{i}' for i in range(31)}}; ARGS = {1: [7, 6, 2, 1, 8, 9], 2: list(range(6))}
# ==== small things, 2.2
def wn(v):
    b = b''
    while v > 127: b += bytes([v & 127 | 128]); v >>= 7
    return b + bytes([v])
def wz(v): return wn(2 * v if v >= 0 else -2 * v - 1)
def ws(s): return bytes([len(s.t)]) + wz(s.c) + b''.join(bytes([n]) + wz(a) for n, a in s.t)
class Bytes:
    def __init__(s, b, at=0, end=None): s.b, s.at, s.end = b, at, len(b) if end is None else end
    def byte(s, top=255):
        if s.at >= s.end: raise Refused('2', 'the bytes end too early')
        s.at += 1; v = s.b[s.at - 1]
        if v > top: raise Refused('2', f'{v} is no such answer')
        return v
    def n(s, most=2**126):
        v = k = 0
        while True:
            b = s.byte(); v |= (b & 127) << k; k += 7; v < most or fits(most)
            if b < 128: break
        if b == 0 and k > 7: raise Refused('2.2', 'a number not in its shortest form')
        return v
    def z(s): v = s.n(2**127); return fits(v >> 1 if v & 1 == 0 else -(v + 1 >> 1))
    def sum(s, names=None):
        k = s.byte(6); c = s.z(); t = []
        for _ in range(k):
            n, a = s.byte(), s.z()
            if a == 0 or t and n <= t[-1][0] or names is not None and n not in names: raise Refused('2.2', 'a sum not in its form, or a name it may not use')
            t.append((n, a))
        return Sum(c, t)
# ==== contracts, 2.3
class Contract:
    inputs = (); result = 0; needs = (); gives = (); example = ()       # an input: (kind,) or (kind, element, length, promise) or (32, table)
    def numbers(s): return {i for i, k in enumerate(s.inputs) if 1 <= k[0] <= 8}
    def write(s):
        b = bytes([len(s.inputs)])
        for k in s.inputs: b += bytes([k[0]]) + (bytes([k[1]]) + ws(k[2]) + (b'\0' if k[3] is None else b'\1' + ws(k[3])) if 16 <= k[0] <= 18 else wn(k[1]) if k[0] == 32 else b'')
        return b + bytes([s.result, len(s.needs)]) + b''.join(map(ws, s.needs)) + bytes([len(s.gives)]) + b''.join(map(ws, s.gives)) + b''.join(map(wz, s.example))
    @staticmethod
    def read(r, doors, door=False):
        c = Contract(); c.inputs = []; k = r.byte(14)
        for _ in range(k):
            t = r.byte()
            if 1 <= t <= 10: c.inputs.append((t,))
            elif 16 <= t <= 18: e = r.byte(); (1 <= e <= 13) or refuse('2.3', 'no such element'); l = r.sum(); p = r.byte(1); c.inputs.append((t, e, l, r.sum() if p else None))
            elif t == 32 and not door: d = r.n(); d < doors or refuse('2.3', 'no such door table'); c.inputs.append((32, d))
            else: refuse('2.3', f'no such kind {t}')
        nums = c.numbers()
        for i in c.inputs:
            if 16 <= i[0] <= 18:
                for s in i[2:]:
                    if s is not None and any(n not in nums for n, _ in s.t): refuse('2.3', 'a length may only use numbers')
                if i[3] is not None and (not 1 <= i[1] <= 4 or i[0] == 18): refuse('2.3', 'a promise on such memory')
                if i[0] == 18 and i[1] > 8: refuse('2.3', 'shared memory is made of whole numbers')
        if sum(i[0] not in (9, 10) for i in c.inputs) > 6 or sum(i[0] in (9, 10) for i in c.inputs) > 8: refuse('2.3', 'too many inputs')
        t = c.result = r.byte()
        if not (t <= 10 or 48 <= t < 62 and t - 48 < k and 16 <= c.inputs[t - 48][0] <= 18): refuse('2.3', 'no such result')
        c.needs = [r.sum(nums) for _ in range(r.byte(64))]; g = r.byte(64)
        if g and not 1 <= t <= 8: refuse('2.3', 'gives without a number')
        c.gives = [r.sum(nums | {k}) for _ in range(g)]; c.example = [r.z() for _ in sorted(nums)]; env = dict(zip(sorted(nums), c.example)); val = lambda s: s.c + sum(a * env[n] for n, a in s.t)
        for i in nums: KINDS[c.inputs[i][0]][0] <= env[i] <= KINDS[c.inputs[i][0]][1] or refuse('2.3', 'the example is not in its range')
        for i in c.inputs:
            if 16 <= i[0] <= 18 and not (0 <= val(i[2]) and val(i[2]) * ELEMENT[i[1]] <= 2**63 - 1 and (i[3] is None or val(i[3]) >= 1)): refuse('2.3', 'the example does not fit a length or a promise')
        all(val(s) >= 0 for s in c.needs) or refuse('2.3', 'the example does not fulfil a need'); return c
def refuse(rule, what): raise Refused(rule, what)
CODE = {'u8': 1, 'u16': 2, 'u32': 3, 'u64': 4, 'i8': 5, 'i16': 6, 'i32': 7, 'i64': 8, 'f32': 9, 'f64': 10}
def contract(head, example):
    """From the notation of the book"""
    c = Contract(); at = {i.name: k for k, i in enumerate(head.inputs)}; at['result'] = len(head.inputs); su = lambda s: Sum(s.c, [(at[n], k) for n, k in s.t.items()])
    c.inputs = [(32, 0) if i.doors else ({'read': 16, 'write': 17, 'shared': 18}[i.mode], CODE[i.type], su(i.length), su(i.below) if i.below else None) if i.mode else (CODE[i.type],) for i in head.inputs]
    def conditions(l):
        out = []
        for x in l: a, b = su(x.a), su(x.b); d = b.plus(a, -1); out += {'<': [d.add(-1)], '<=': [d], '>': [d.times(-1).add(-1)], '>=': [d.times(-1)], '==': [d, d.times(-1)]}[x.op]
        return out
    c.result = CODE[head.result] if head.result else 0; c.needs, c.gives = conditions(head.needs), conditions(head.gives); c.example = [example[head.inputs[i].name] for i in sorted(c.numbers())]; return c
class Door: pass
class Link:
    """2.8. regs: (register, width, clear, sum or None); stack: (depth, size, width, clear, sum)"""
    def __init__(s): s.names, s.depth, s.regs, s.stack, s.facts, s.order = [], 0, [], [], [], []
    def write(s):
        b = bytes([len(s.names)])
        for r in s.names: k = next((k for k, v in KINDS.items() if v == tuple(r)), 0); b += bytes([k]) + (b'' if k else wz(r[0]) + wz(r[1]))
        b += wn(s.depth) + bytes([len(s.regs)])
        for r, w, c, v in s.regs: b += bytes([r | (0 if v is None else CODES[w]) << 5 | (128 if c or v is None else 0)]) + (ws(v) if v is not None else b'')
        b += bytes([len(s.stack)])
        for d, size, w, c, v in s.stack: b += wn(d) + bytes([(size == 4) | CODES[w] << 5 | c << 7]) + ws(v)
        return b + bytes([len(s.facts)]) + b''.join(map(ws, s.facts)) + b''.join(map(ws, s.order))
    @staticmethod
    def read(r, F, orders, machine):
        l = Link()
        for _ in range(r.byte()):
            k = r.byte(8); a = KINDS[k] if k else (r.z(), r.z()); a[0] <= a[1] or refuse('2.8', 'a range upside down'); l.names.append(a)
        names = range(F + len(l.names)); l.depth = r.n()
        for _ in range(r.byte()):
            b = r.byte(); g, w, c = b & 31, WIDTHS[b >> 5 & 3], bool(b & 128)
            if g == (4 if machine == 1 else 31) or machine == 1 and g > 15 or l.regs and g <= l.regs[-1][0]: refuse('2.8', 'a register that cannot stand there')
            l.regs.append((g, w, c, None) if w == 64 and c else (g, w, c, r.sum(names)))
        for _ in range(r.byte(32)):
            d = r.n(); b = r.byte(); size, w, c = 4 if b & 1 else 8, WIDTHS[b >> 5 & 3], bool(b & 128)
            if b & 30 or w == 64 and c or size == 4 and not (w == 32 and c or w == 64 and not c) or l.stack and d >= l.stack[-1][0]: refuse('2.8', 'a value on the stack that cannot be')
            l.stack.append((d, size, w, c, r.sum(names)))
        l.facts = [r.sum(names) for _ in range(r.byte())]; l.order = [r.sum(names) for _ in range(orders)]; return l
# ==== answers, read
class Reader:
    making = False
    def __init__(s, r): s.r = r
    def byte(s, top=255): return s.r.byte(top)
    def names(s, st): return range(len(st.low))
    def reason(s, st, g, why, inner=False):
        h = s.r.byte()
        def fact(k): return len(st.facts) - 1 - k if k < len(st.facts) else refuse('1.6', 'no such fact')
        if h < 240: mu, use = 1, [(fact(h), 1)]
        elif 241 <= h <= 248: mu, use = 1, [(fact(s.r.byte()), 1) for _ in range(h - 240)]
        elif h == 249:
            k = s.r.byte(8); mu = s.r.n(); use = []; k and mu or refuse('1.6', 'nothing taken')
            for _ in range(k): f = fact(s.r.byte()); l = s.r.n(); l or refuse('1.6', 'a fact taken 0 times'); use.append((f, l))
        elif h == 250 and not inner:
            c = s.r.sum(s.names(st)); q = c.shrunk()
            if not st.above(q): s.reason(st, q, why, True)
            st.note(c); return None if st.above(g) else s.reason(st, g, why)
        else: refuse('1.6', f'{h} begins no reason')
        st.holds(g, mu, use) or refuse('1.6', f'{why}: the reason does not hold for {g!r}')
    def exact(s, st, x, w, lo, hi): how = s.r.byte(2); return st.exact_by(x, w, lo, hi, how, s.r.sum(s.names(st)) if how == 2 else None)
    def divisor(s, st, Y):
        if s.r.byte(1): st.show(Y.add(-1)); return True
        return False
    def unequal(s, st, D): return s.r.byte(3)
    def bits(s, st, t, w): return s.r.byte(255)
    def choice(s, st, v, X, Y, c, can): return [s.r.sum(s.names(st)) for _ in range(s.r.byte(8))]
    def around(s, st, tests, o): return s.r.sum(s.names(st)) if s.r.byte(1) else None
    def nobody(s, st): s.r.byte(2) and refuse('5.2', 'a jump to where no link is'); s.reason(st, Sum(-1), 'nobody gets here')
    def arrival(s, st, l, meet):
        k = s.r.byte(2)
        if k == 0: return s.reason(st, Sum(-1), 'nobody gets here')
        meet([s.one(st) for _ in l.names] if k == 2 else None)
    def one(s, st):
        if s.r.at < s.r.end and s.r.b[s.r.at] == 255: s.r.at += 1; return None
        return s.r.sum(s.names(st))
    def either(s, st, a, b): st.show(b if s.r.byte(1) else a, 'two inputs do not overlap')
    def falls(s, st, d):
        if s.r.byte(1): st.show(d.add(-1), 'it falls'); return True
        st.show(d, 'it does not grow'); return False
# ==== the walk, page 5
class Function: pass
class Walk:
    """One function. `made` holds the earlier ones: (place, contract, depth, needs, ends, shared, doors)."""
    def __init__(s, machine, code, start, end, c, made, tables, data_at, doors, claims, links, ans):
        s.m, s.code, s.start, s.end, s.c, s.made, s.tables, s.data_at, s.doors, s.links, s.ans = machine, code, start, end, c, made, tables, data_at, doors, links, ans; s.block, s.used, s.parts, s.orders = claims
        s.cpu = processors.X86(code) if machine == 1 else processors.Arm(code); s.needs, s.shared, s.back, s.calls_end = 0, False, False, True
    def frame(s):
        st = State(s.m, s.ans); st.block = s.block; st.areas = {}; st.new(0, ALL); kept = {r: st.new(0, ALL) for r in KEPT[s.m]}; s.kept = kept; s.input = []
        for k in s.c.inputs: s.input.append(st.new(*KINDS[k[0]]) if 1 <= k[0] <= 8 else st.new(0, ALL))
        s.table_names = []
        for t in s.used: at, count, big, size = s.tables[t]; n = st.new(0, ALL); s.table_names.append((t, n.t[0][0], at, count * size)); st.areas[n.t[0][0]] = dict(name=n.t[0][0], bytes=Sum(count * size), mode='read', element=size, align=64, below=None, kind='table', largest=big)
        def put(x): return x.put(lambda n: s.input[n])
        s.put = put
        for i, k in enumerate(s.c.inputs):
            n = s.input[i].t[0][0]
            if 16 <= k[0] <= 18:
                L = put(k[2]); size = ELEMENT[k[1]]; b = L.times(size); st.areas[n] = dict(name=n, bytes=b, mode={16: 'read', 17: 'write', 18: 'shared'}[k[0]], element=size, align=size, below=put(k[3]) if k[3] is not None else None, kind='input')
                st.note(L); st.note(Sum(2**63 - 1).plus(b, -1)); st.note(Sum(ALL).plus(s.input[i], -1).plus(b, -1))
            elif k[0] == 32: st.areas[n] = dict(name=n, bytes=Sum(8 * len(s.doors[k[1]])), mode='read', element=8, align=8, below=None, kind='doors', table=k[1])
        for x in s.c.needs: st.note(put(x))
        for x, k in s.parts:
            st.fresh = False; q = st.cut(x, k)
            if q is None or not st.fresh: refuse('3.1', 'a part that makes no new name')
        s.F = len(st.low); s.base = st.keep(); return st
    def begin(s, st):
        free = [r for r in ARGS[s.m]]
        for r, n in s.kept.items(): st.reg[r] = summed(n)
        for i, k in enumerate(s.c.inputs):
            if k[0] in (9, 10): continue
            w = BITS[k[0]] if k[0] <= 8 else 64; st.reg[free.pop(0)] = summed(s.input[i], w)
    def at_link(s, l):
        st = s.st; st.back(s.base); st.flags = None; st.products, st.choices = [], []; st.stack = {}; st.f = -l.depth
        for a, b in l.names: st.new(a, b)
        for x in l.facts: st.note(x)
        st.reg = [upto(ALL)] * 34
        for r, n in s.kept.items(): st.reg[r] = summed(n)
        for r, w, c, v in l.regs: st.reg[r] = upto(ALL) if v is None else s.value(st, v, w, c)
        for d, size, w, c, v in l.stack: st.stack[-d] = (size, s.value(st, v, w, c))
    @staticmethod
    def value(st, v, w, c): return st.widened(v.reduced(w), w, c)
    # 5.2
    def arrive(s, place):
        st = s.st; l = s.link(place)
        if l is None: return s.ans.nobody(st)
        def meet(written):
            stands = {s.F + i: x for i, x in enumerate(written) if x is not None} if written is not None else {}
            if st.f != -l.depth: raise Meet('5.2', 'the stack pointer is at another depth', place, ('depth',))
            def inst(v): return v.put(lambda n: name(n) if n < s.F else stands[n] if n in stands else refuse('5.2', 'a name that stands for nothing yet'))
            def same(r, w, c, V, item):
                raw = st.get(r) if r < 34 else st.reg[34]
                if c and raw[0] == 'sum' and raw[2] == w and raw[3]: H = raw[1]
                else:
                    k = 64 if c else w; v = st.read(reg(r), k)
                    if v[0] != 'sum' or v[2] != k: raise Meet('5.2', f'register {r} does not hold {w} known bits', place, item)
                    H = v[1]
                    if c: st.show(H, 'a clear upper part'); st.show(Sum((1 << w) - 1).plus(H, -1), 'a clear upper part')
                n = V.t[0][0] if len(V.t) == 1 and V.c == 0 and V.t[0][1] == 1 else -1
                if n >= s.F and n not in stands: stands[n] = H; return
                D = H.plus(inst(V), -1)
                if D.reduced(w) == Sum(0): return
                try: st.show(D, 'the same value'); st.show(D.times(-1), 'the same value')
                except Refused as e: raise Meet(e.rule, e.what, place, item, D) if s.ans.making else e
            listed = {r[0]: r for r in l.regs}
            for r in sorted(set(listed) | set(s.kept)):
                if r in listed: _, w, c, V = listed[r]
                else: w, c, V = 64, False, s.kept[r]
                if V is not None: same(r, w, c, V, ('reg', r))
            for d, size, w, c, V in l.stack:
                v = st.stack.get(-d)
                if not v or v[0] != size: raise Meet('5.2', 'no such value on the stack', place, ('stack', d))
                if v[1][0] == 'upto': v = (size, summed(st.new(0, v[1][1]))); st.stack[-d] = v
                while len(st.reg) < 35: st.reg.append(None)
                st.reg[34] = v[1]; same(34, w, c, V, ('stack', d))
            for i, (a, b) in enumerate(l.names):
                x = stands.get(s.F + i)
                if x is None: refuse('5.2', 'a name of a link that stands for nothing')
                try: st.show(x.add(-a), 'the range of a name'); st.show(Sum(b).plus(x, -1), 'the range of a name')
                except Refused as e: raise Meet(e.rule, e.what, place, ('range', i)) if s.ans.making else e
            for i, x in enumerate(l.facts):
                y = inst(x)
                try: st.show(y, 'a fact of a link')
                except Refused as e: raise Meet(e.rule, e.what, place, ('fact', i)) if s.ans.making else e
                st.note(y)
            # 5.4
            new = [inst(x) for x in l.order]
            for x in new: st.show(x, 'a number of the order is not below 0')
            if s.began is None: return
            for old, x in zip(s.began[1].order, new):
                d = old.plus(x, -1)
                if not d.t:
                    if d.c == 0: continue
                    if d.c > 0: return
                    refuse('5.4', 'a number of the order grows')
                if st.above(d, 1) or s.ans.falls(st, d): return
            if place <= s.began[0]:
                s.back = True
                if l.order: refuse('5.4', 'nothing falls on a way backwards')
        s.ans.arrival(st, l, meet)
    def link(s, place): return s.links.get(place)
    def go(s):
        st = s.st = s.frame(); s.begin(st); at = s.start; opened = True; s.began = None
        while at < s.end:
            l = s.link_here(at)
            if l:
                if opened: s.arrive(at)
                s.at_link(l); opened = True; s.began = (at, l)
            if opened:
                limit = min([p for p in s.places() if p > at] + [s.end]); s.at = at
                size, e, need = s.cpu.do(st, at, limit, s.table_names, s.data_at); s.needs |= need; at += size
                if e: opened = s.elsewhere(e)
            elif s.m == 1: s.code[at] == 0xcc or refuse('5.1', f'nobody gets to the byte at {at:#x}'); at += 1
            else: s.code[at:at + 4] == bytes(4) or refuse('5.1', f'nobody gets to the word at {at:#x}'); at += 4
        if opened: refuse('5.1', 'the function runs over its end')
        s.shared |= st.used_shared; r = Function(); r.place, r.contract, r.depth, r.needs, r.shared = s.start, s.c, st.deep, s.needs, s.shared; r.doors = any(k[0] == 32 for k in s.c.inputs)
        r.ends = (s.orders > 0 or not s.back) and s.calls_end; return r
    def places(s): return s.links
    def link_here(s, at): return s.links.get(at)
    # 5.5
    def elsewhere(s, e):
        st = s.st
        if e[0] == 'jump':
            can = st.ask(e[1]); k = st.keep()
            if can: st.learn(e[1])
            s.arrive(e[2]); st.back(k)
            if can: st.learn(st.OPPOSITE[e[1]])
            if len(e) > 3: st.lost()
            return True
        early = next((x for x in s.made if len(e) > 1 and e[0] in ('go', 'call') and x.place == e[1]), None)
        if e[0] == 'go':
            if early is None: s.arrive(e[1]); return False
            if st.f: refuse('5.5', 'the stack pointer is not where it was')
            s.call(early.contract, early.depth, early.needs, early.ends, early.shared, 0, True); s.leave(); return False
        if e[0] == 'call':
            if early is None: refuse('5.5', 'a call goes to an earlier function')
            s.call(early.contract, early.depth, early.needs, early.ends, early.shared, 8 if s.m == 1 else 0); return True
        if e[0] == 'door':
            h = st.get(e[1])
            if h[0] != 'door': refuse('5.5', 'no door')
            d = s.doors[h[1]][h[2]]; s.call(d.contract, d.depth, 0, bool(d.marks & 1), False, 8 if s.m == 1 else 0, door=d); return True
        s.leave(); return False
    # 5.6
    def call(s, c, depth, needs, ends, shared, pushed, go=False, door=None):
        st = s.st; f = st.f - pushed
        if f % 16: refuse('5.6', f'the stack pointer is crooked at a call')          # as it has to be, not as the first text said it
        st.deep = max(st.deep, -f + depth); st.deep <= 1 << 30 or refuse('5.6', 'too much stack'); s.needs |= needs; s.calls_end &= ends; s.shared |= shared
        free = list(ARGS[s.m]); given = []
        for k in c.inputs:
            if k[0] in (9, 10): given.append(None); continue
            r = free.pop(0)
            if k[0] <= 8:
                w = BITS[k[0]]; v = st.full(reg(r), w); v = st.exact(v, w, k[0] > 4) if v is not None else None; given.append(v if v is not None else st.new(*KINDS[k[0]]))
            else:
                v = st.full(reg(r), 64); given.append(v if v is not None else refuse('5.6', 'an address that is not known'))
        put = lambda x: x.put(lambda n: given[n]); lent = {}
        for i, k in enumerate(c.inputs):
            if not 16 <= k[0] <= 18: continue
            area, o = st.base(given[i]); size = ELEMENT[k[1]]; b = put(k[2]).times(size); B = put(k[3]) if k[3] is not None else None
            if area['kind'] == 'doors' or area['mode'] not in {16: ('read', 'write'), 17: ('write',), 18: ('shared',)}[k[0]]: refuse('5.6', 'memory lent on for more than it was lent')
            rest = area['bytes'].plus(o, -1).plus(b, -1)
            if not (st.above(o) and st.above(b) and st.above(rest)):
                t = s.ans.around(st, [lambda o: o, lambda o: b, lambda o: area['bytes'].plus(o, -1).plus(b, -1)], o)
                if t is not None: o = o.plus(t, -(1 << 64))
                st.show(o, 'what is lent on, from below'); st.show(b, 'the length of what is lent on'); st.show(area['bytes'].plus(o, -1).plus(b, -1), 'what is lent on, from above')
            st.aligned(area, o, size, '5.6')
            if area['below'] is not None and k[0] == 17:
                if B is None or size != area['element']: refuse('5.6', 'a promise is not passed on')
                st.show(area['below'].plus(B, -1), 'the same promise'); st.show(B.plus(area['below'], -1), 'the same promise')
            elif B is not None:
                if k[0] == 16 and area['below'] is not None and size == area['element']: st.show(B.plus(area['below'], -1), 'the promise')
                elif k[0] == 16 and area['kind'] == 'table' and size == area['element']: st.show(B.add(-1 - area['largest']), 'the promise')
                else: refuse('5.6', 'a promise nobody has made')
            lent[i] = (area['name'], o, b, B is not None, k[0] == 17)
        for i, k in enumerate(c.inputs):
            if k[0] == 32:
                n = next((n for n, a in st.areas.items() if a['kind'] == 'doors' and a['table'] == k[1] and given[i] == name(n)), None); n is not None or refuse('5.6', 'other doors than were handed')
        for j in sorted(lent):
            for i in sorted(lent):
                if i < j and lent[i][0] == lent[j][0] and (lent[i][3] and lent[j][4] or lent[j][3] and lent[i][4]): s.ans.either(st, lent[j][1].plus(lent[i][1], -1).plus(lent[i][2], -1), lent[i][1].plus(lent[j][1], -1).plus(lent[j][2], -1))
        for x in c.needs: st.show(put(x), 'what the called function needs')
        for r in range(34):
            if r not in s.kept or r == 30 and s.m == 2 and not go: st.reg[r] = upto(ALL)
        st.lost(); R = 0
        if 1 <= c.result <= 8:
            v = st.new(*KINDS[c.result]); k = len(c.inputs); w = BITS[c.result]
            for x in c.gives: st.note(x.put(lambda n: v if n == k else given[n]))
            st.write(R, summed(v, w))
        elif c.result >= 48: st.write(R, summed(given[c.result - 48]))
    # 5.7
    def leave(s):
        st = s.st; c = s.c
        if st.f: refuse('5.7', 'the stack pointer is not where it was')
        for r, n in s.kept.items():
            if st.full(reg(r), 64) is None or st.full(reg(r), 64).plus(n, -1).reduced(64) != Sum(0): refuse('5.7', f'register {r} is not given back')
        if c.gives:
            w = BITS[c.result]; v = st.full(reg(0), w); v = st.exact(v, w, c.result > 4) if v is not None else refuse('5.7', 'the result is not known'); v is not None or refuse('5.7', 'the result is not known'); k = len(c.inputs)
            for x in c.gives: st.show(x.put(lambda n: v if n == k else s.input[n]), 'what the contract gives')
        if c.result >= 48 and ((v := st.full(reg(0), 64)) is None or v.plus(s.input[c.result - 48], -1).reduced(64) != Sum(0)): refuse('5.7', 'another address than that of the input')
        if st.get(0)[0] == 'door': refuse('5.7', 'the address of a door as the result')
class Meet(Refused):
    def __init__(s, rule, what, place, item, d=None): super().__init__(rule, what); s.place, s.item, s.d = place, item, d
# ==== the file, 2.1
def up(n, k): return -(-n // k) * k
def build(machine, layout, tables_of_doors, code, functions, tables, data, names):
    """functions: (place, contract, claims, {place: Link}, answers). names: (name, names of the inputs or nothing)"""
    notes = b''; doors_at = []
    for t in tables_of_doors:
        doors_at.append(len(notes)); notes += bytes([len(t)])
        for d in t: notes += bytes([len(d.name)]) + d.name.encode() + d.contract.write() + wn(d.depth) + bytes([d.marks])
    contracts = []
    for f in functions: contracts.append(len(notes)); notes += f[1].write()
    rows, links = [], []
    for f, c in zip(functions, contracts):
        (e, b), used, parts, orders = f[2]; rows.append((f[0], c, len(notes), len(links))); notes += wn(e) + wn(b) + bytes([len(used)]) + b''.join(map(wn, used)) + bytes([len(parts)]) + b''.join(ws(x) + bytes([k]) for x, k in parts) + bytes([orders])
        for p in sorted(f[3]): links.append((p, len(notes))); notes += f[3][p].write()
        notes += f[4]
    nm = b''.join(b''.join(bytes([len(n)]) + n.encode() + (bytes([len(more)]) if not i else b'') for i, n in enumerate([f, *more])) for f, more in names)
    b = b'CN02' + bytes([machine, layout, 0, 0]) + struct.pack('<8I', len(doors_at), len(functions), len(tables), len(links), len(code), len(data), len(notes), len(nm)) + bytes(24)
    b += b''.join(struct.pack('<I', x) for x in doors_at) + b''.join(struct.pack('<4I', *r) for r in rows) + b''.join(struct.pack('<IIQII', at, count, big, size, 0) for at, count, big, size in tables) + b''.join(struct.pack('<2I', *l) for l in links)
    for part in (code, data, notes): b += bytes(-len(b) % 64) + part
    b += bytes(-len(b) % 64) + nm; return b + hashlib.sha256(b).digest()
def check(file):
    """Judges a module. Gives the functions, or raises Refused."""
    if len(file) < 96 or file[:4] != b'CN02': refuse('2.1', 'no CN02')
    if hashlib.sha256(file[:-32]).digest() != file[-32:]: refuse('2.1', 'another SHA-256')
    machine, layout = file[4], file[5]; D, F, T, L, nc, nd, nn, nm = struct.unpack('<8I', file[8:40])
    if machine not in (1, 2) or layout > 1 or any(file[6:8]) or any(file[40:64]) or not F or not nc or max(nc, nd, nn, nm) > 1 << 30 or 4 * D + 16 * F + 24 * T + 8 * L > 1 << 30: refuse('2.1', 'the head')
    at = 64; end = 64 + 4 * D + 16 * F + 24 * T + 8 * L; parts = []
    where = end
    for size in (nc, nd, nn, nm): parts.append(up(where, 64)); where = parts[-1] + size
    if len(file) != where + 32: refuse('2.1', 'the length of the file')
    for a, b in zip([end] + [p + n for p, n in zip(parts, (nc, nd, nn))], parts): any(file[a:b]) and refuse('2.1', 'a gap that is not 0')
    doors_at = struct.unpack_from(f'<{D}I', file, at); at += 4 * D; rows = [struct.unpack_from('<4I', file, at + 16 * i) for i in range(F)]; at += 16 * F; tabs = [struct.unpack_from('<IIQII', file, at + 24 * i) for i in range(T)]; at += 24 * T; lks = [struct.unpack_from('<2I', file, at + 8 * i) for i in range(L)]
    code, data = file[parts[0]:parts[0] + nc], file[parts[1]:parts[1] + nd]; r = Bytes(file, parts[2], parts[2] + nn); here = lambda: r.at - parts[2]
    def expect(p, what): p == here() or refuse('2.5', f'{what} begins elsewhere')
    q = Bytes(file, parts[3], parts[3] + nm); names = []
    def word(q): n = q.byte(63); n or refuse('2.5', 'no name'); b = bytes(q.byte() for _ in range(n)); all(c in b'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_' for c in b) or refuse('2.5', 'a letter in a name'); return b.decode()
    def named(): n = word(q); more = [word(q) for _ in range(q.byte())]; len(set(more)) == len(more) or refuse('2.5', 'two inputs with one name'); return n, len(more)
    names = [named() for _ in range(F)]; q.at == q.end or refuse('2.5', 'the names')
    last = 0; tables = []
    for a, count, big, size, zero in tabs:
        if a % 64 or a < last or size not in (1, 2, 4, 8) or zero or not count or a + count * size > nd: refuse('2.5', 'a constant table')
        if any(data[last:a]) or max(int.from_bytes(data[a + i * size:a + (i + 1) * size], 'little') for i in range(count)) != big: refuse('2.5', 'the bytes of a constant table')
        last = a + count * size; tables.append((a, count, big, size))
    any(data[last:]) and refuse('2.5', 'data that belongs to nothing')
    doors = []
    for p in doors_at:
        expect(p, 'a door table'); t = []; k = r.byte(64); k or refuse('2.4', 'no door')
        for _ in range(k):
            d = Door(); d.name = word(r); d.contract = Contract.read(r, D, True); d.depth = r.n(); d.marks = r.byte(3); d.depth <= 1 << 20 and d.depth % 16 == 0 or refuse('2.4', 'the stack of a door'); t.append(d)
        doors.append(t)
    contracts = []
    for row in rows: expect(row[1], 'a contract'); contracts.append(Contract.read(r, D))
    for (_, n), c in zip(names, contracts): n in (0, len(c.inputs)) or refuse('2.5', 'the names of the inputs')
    places = [x[0] for x in rows]; a64 = machine == 2
    if places[0] or any(b <= a for a, b in zip(places, places[1:])) or places[-1] >= nc or a64 and (nc % 4 or any(p % 4 for p in places)) or rows[0][3] or any(b[3] < a[3] for a, b in zip(rows, rows[1:])) or rows[-1][3] > L: refuse('2.5', 'the places of functions')
    data_at = up(nc, 64 if layout == 0 else 65536); made = []
    for i, row in enumerate(rows):
        expect(row[2], 'the claims'); block = (r.n(), r.n()); used = [r.n() for _ in range(r.byte(16))]
        if block[0] % 16 or block[1] % 16 or not block[1] and block[0] or any(t >= T for t in used) or any(b <= a for a, b in zip(used, used[1:])): refuse('2.6', 'the claims')
        np = r.byte(16); base = 1 + len(KEPT[machine]) + len(contracts[i].inputs) + len(used); ps = []
        for j in range(np): x = r.sum(range(base + j)); k = r.byte(63); k or refuse('2.6', 'a part'); ps.append((x, k))
        orders = r.byte(4); end = places[i + 1] if i + 1 < F else nc; links = {}; mine = lks[row[3]:rows[i + 1][3] if i + 1 < F else L]; before = -1
        for p, note in mine:
            if not places[i] <= p < end or p <= before or a64 and p % 4: refuse('2.5', 'the place of a link')
            before = p; expect(note, 'a link'); links[p] = Link.read(r, base + np, orders, machine)
        made.append(Walk(machine, code, places[i], end, contracts[i], list(made), tables, data_at, doors, (block, used, ps, orders), links, Reader(r)).go()); made[-1].name = names[i][0]
        if i + 1 < F: expect(rows[i + 1][2], 'the next claims')
    r.at == r.end or refuse('2.5', 'notes that nobody read'); return made
# ==== making
class Search:
    """Finds the answers and writes them down"""
    making = True
    def __init__(s): s.out = bytearray(); s.known = {}
    def nobody(s, st): refuse('5.2', 'a jump to where no link is')
    def can(s, st, g):
        g = g.shrunk()
        if st.above(g): return True
        k, n = st.keep(), len(s.out)
        try: s.reason(st, g, ''); return True
        except Refused: return False
        finally: st.back(k); del s.out[n:]
    def find(s, st, g):
        F = st.facts; k = len(F)
        for r in (1, 2, 3):
            if r == 3 and k > 26: break
            for c in itertools.combinations(range(k), r):
                if st.holds(g, 1, [(i, 1) for i in c]): return 1, [(i, 1) for i in c]
        return s.linear(st, g)
    def linear(s, st, g):
        import z3
        F = list(enumerate(st.facts))[-60:]; o = z3.Solver(); o.set('timeout', 2000); L = [z3.Real(f'l{i}') for i, _ in F]; names = sorted({n for x in [g] + [f for _, f in F] for n, _ in x.t}); total = z3.RealVal(g.c) - z3.Sum([l * f.c for l, (_, f) in zip(L, F)] or [z3.RealVal(0)]); o.add([l >= 0 for l in L])
        for n in names:
            p, q = z3.Real(f'p{n}'), z3.Real(f'q{n}'); o.add(p >= 0, q >= 0, p - q == dict(g.t).get(n, 0) - z3.Sum([l * dict(f.t).get(n, 0) for l, (_, f) in zip(L, F)] or [z3.RealVal(0)])); total = total + p * st.low[n] - q * st.high[n]
        o.add(total > -1)
        if o.check() != z3.sat: return None
        m = o.model(); v = [m.eval(l, True).as_fraction() for l in L]; mu = 1
        import math
        for x in v: mu = math.lcm(mu, x.denominator)
        for k in range(1, 64):
            use = [(i, int(x * mu * k)) for x, (i, _) in zip(v, F) if x]
            if len(use) <= 8 and use and max([mu * k] + [q for _, q in use]) < 1 << 90 and st.holds(g, mu * k, use): return mu * k, use
        return None
    def reason(s, st, g, why):
        r = s.find(st, g)
        if r is None:
            for n in sorted({n for x in [g] + st.facts for n, _ in x.t}):
                if st.high[n] - st.low[n] > 3: continue
                for c in (Sum(st.high[n] - 1, ((n, -1),)), Sum(-st.low[n] - 1, ((n, 1),))):
                    f = s.find(st, c)
                    if f is None: continue
                    k = st.keep(); st.note(c); after = s.find(st, g)
                    if after is None: st.back(k); continue
                    st.back(k); s.out += b'\xfa' + ws(c); s.write(st, f); st.note(c); return s.write(st, after)
            raise Refused('1.6', why, g)
        s.write(st, r)
    def write(s, st, r):
        mu, use = r; k = len(st.facts); back = lambda i: k - 1 - i
        if mu == 1 and all(q == 1 for _, q in use): s.out += bytes([back(use[0][0])]) if len(use) == 1 and back(use[0][0]) < 240 else bytes([240 + len(use)] + [back(i) for i, _ in use])
        else: s.out += bytes([249, len(use)]) + wn(mu) + b''.join(bytes([back(i)]) + wn(q) for i, q in use)
    def attempt(s, st, f):
        k, n = st.keep(), len(s.out)
        try: return f()
        except Refused: st.back(k); del s.out[n:]; return None
    def exact(s, st, x, w, lo, hi):
        def one(how, t=None): s.out += bytes([how]) + (ws(t) if t is not None else b''); return st.exact_by(x, w, lo, hi, how, t)
        for how, t in ((1, None), (2, Sum(1)), (2, Sum(-1))):
            r = s.attempt(st, lambda: one(how, t))
            if r is not None: return r
        return one(0)
    def divisor(s, st, Y): ok = s.can(st, Y.add(-1)); s.out += bytes([ok]); ok and st.show(Y.add(-1)); return ok
    def bits(s, st, t, w): b = next((b for b in range(1, w) if s.can(st, t.times(-1).add((1 << b) - 1))), 0) if s.can(st, t) else 0; s.out += bytes([b]); return b
    def unequal(s, st, D): k = 1 if s.can(st, D) else 2 if s.can(st, D.times(-1)) else 0; s.out += bytes([k]); return k
    def choice(s, st, v, X, Y, c, can):
        n = v.t[0][0]; atoms = [X, Y] + [name(i) for i in range(len(st.low) - 1) if i in s.numbers]; found = []
        for p in atoms:
            for g in (p.plus(v, -1).add(-1), p.plus(v, -1), v.plus(p, -1)):
                if g in found or st.above(g.shrunk()) or len(found) == 8 or g.add(-1) in found: continue
                good = True
                for cc, Z in ((c, X), (st.OPPOSITE[c], Y)):
                    k = st.keep()
                    if can: st.learn(cc)
                    good = good and s.can(st, g.put(lambda m: Z if m == n else name(m))); st.back(k)
                if good: found.append(g)
        s.out += bytes([len(found)]) + b''.join(map(ws, found)); return found
    def around(s, st, tests, o):
        for t in (None, Sum(1), Sum(-1)):
            q = o if t is None else o.plus(t, -(1 << 64))
            if all(s.can(st, f(q)) for f in tests): break
        else: t = None
        s.out += b'\0' if t is None else b'\1' + ws(t); return t
    def arrival(s, st, l, meet):
        if s.find(st, Sum(-1)) is not None: s.out += b'\0'; return s.reason(st, Sum(-1), 'nobody gets here')
        s.out += b'\1'; meet(None)
    def either(s, st, a, b): k = s.can(st, a); s.out += bytes([not k]); st.show(a if k else b, 'two inputs do not overlap')
    def falls(s, st, d):
        k = s.can(st, d.add(-1)); s.out += bytes([k]); st.show(d.add(-1) if k else d, 'it falls' if k else 'it does not grow'); return k
class Again(Exception): pass
class Maker(Walk):
    """Walks with guesses about the links, and weakens them until they hold"""
    def places(s): return s.targets
    def link_here(s, at):
        if at not in s.targets: return None
        if at not in s.links: s.links[at] = s.propose(s.st, at); s.order_of(at)
        return s.links[at]
    def link(s, place):
        if place not in s.targets: return None
        if place not in s.links: s.links[place] = s.propose(s.st, place); s.order_of(place)
        return s.links[place]
    def order_of(s, place): pass
    def known_before(s, y):
        """Is this true of the whole function anyway?"""
        t = State(s.m, s.ans); t.back(s.base); return s.ans.can(t, y)
    def propose(s, st, place):
        """What holds at the first arrival"""
        l = Link(); l.depth = -st.f; frame = range(s.F); stands = {}
        def value(v, key):
            _, x, w, c = v
            if (place, key) not in s.loose and all(n in frame for n, _ in x.t): return w, c, x
            if w == 64 or c: 
                if x in stands and (place, key) not in s.loose: return w, c, stands[x]
            n = name(s.F + len(l.names)); l.names.append(KINDS[{64: 4, 32: 3, 16: 2, 8: 1}[w]] if (place, 'low', key) not in s.loose else KINDS[{64: 8, 32: 7, 16: 6, 8: 5}[w]]); stands[x] = n; s.was[(place, n.t[0][0])] = x; return w, c, n
        for r in range(32):
            if r == st.sp: continue
            v = st.reg[r]
            if r in s.kept and v == summed(s.kept[r]): continue
            if (place, ('drop', r)) in s.loose or v[0] != 'sum':
                if r in s.kept: l.regs.append((r, 64, True, None))
                continue
            w, c, x = value(v, ('reg', r)); l.regs.append((r, w, c, x))
        for d in sorted((-p for p in st.stack), reverse=True):
            size, v = st.stack[-d]
            if v[0] != 'sum' or (place, ('drop', 'stack', d)) in s.loose: continue
            w, c, x = value(v, ('stack', d)); l.stack.append((d, size, w, c, x))
        atoms = [name(s.F + i) for i in range(len(l.names))] + [name(n) for n in s.numbers] + [x for x in {r[3] for r in l.regs if r[3] is not None and r[1] == 64 and not r[2]} if not any(n in st.areas or n == 0 or n in [k.t[0][0] for k in s.kept.values()] for n, _ in x.t)] + [Sum(0)]
        inst = lambda y: y.put(lambda n: name(n) if n < s.F else s.was[(place, n)])
        for a, b in itertools.permutations(atoms, 2):
            for k in (1, 0):
                y = a.plus(b, -1).add(-k)
                if not y.t or (place, y) in s.loose or y.add(-1) in l.facts or len(l.facts) > 40 or all(n < s.F for n, _ in y.t) and s.known_before(y): continue
                try: ok = s.ans.can(st, inst(y))
                except Refused: ok = False
                if ok and y not in l.facts: l.facts.append(y)
        if s.orders:
            if isinstance(s.orders_at, list):
                w = s.orders_at[sorted(s.targets).index(place)]; back = {n: k for k, n in REGISTER[s.m].items()}; at = lambda n: next((r[3] for r in l.regs if r[0] == back[n] and r[3] is not None), Sum(0)); l.order = []
                for q in w:
                    y = Sum(q.c)
                    for n, k in q.t.items(): y = y.plus(at(n), k)
                    l.order.append(y)
                return l
            how = s.orders_at.get(place); x = next((r[3] for r in l.regs if how and r[0] == how[0] and r[3] is not None), None)
            l.order = [Sum(0) if x is None else x if how[1] is None else name(how[1]).plus(x, -1)]
        return l
def make_function(machine, code, start, end, c, made, tables, data_at, doors, used, ends, block=(0, 0), order=None, log=None):
    count = len(order[0]) if isinstance(order, list) else 1 if order else 0; targets = jumps(machine, code, start, end, [m.place for m in made]); loose = set(); tries = 0
    while True:
        tries += 1
        if tries > 400: raise Refused('making', 'no end to weakening')
        ans = Search(); w = Maker(machine, code, start, end, c, made, tables, data_at, doors, (block, used, [], count), {}, ans); w.targets, w.loose, w.was = targets, loose, {}; w.orders_at = order or {}
        first = 1 + len(KEPT[machine]); w.numbers = [first + i for i in c.numbers()]; ans.numbers = w.numbers
        try: r = w.go(); break
        except Meet as e:
            kind = e.item[0]
            if log: log(f'{e.place:#x} {e.item} {e.what} {e.d!r}')
            if kind == 'fact': loose.add((e.place, w.links[e.place].facts[e.item[1]]))
            elif kind == 'range': raise
            elif kind == 'depth': raise
            else:
                key = e.item
                if (e.place, key) not in loose: loose.add((e.place, key))
                elif (e.place, ('drop',) + key[1:] if key[0] == 'reg' else ('drop', 'stack', key[1])) not in loose: loose.add((e.place, ('drop',) + key[1:] if key[0] == 'reg' else ('drop', 'stack', key[1])))
                else: raise
    if ends and not r.ends: raise Refused('5.4', 'nobody could show that it ends')
    return r, ((block, used, [], count), w.links, bytes(ans.out))
def jumps(machine, code, start, end, others):
    """Where jumps inside the function go, by a plain look at its instructions"""
    class Quiet:
        def __getattr__(s, n): return lambda *a, **k: ('sum', Sum(0), 64) if n in ('read',) else ('upto', 0) if n == 'get' else None
        f = 0; sp = 99; reg = [upto(0)] * 35
    cpu = processors.X86(code) if machine == 1 else processors.Arm(code); at = start; out = set()
    old = processors.data_place; processors.data_place = lambda *a: (0, ())
    try:
        while at < end:
            if machine == 1 and code[at] == 0xcc: at += 1; continue
            if machine == 2 and code[at:at + 4] == bytes(4): at += 4; continue
            try: size, e, _ = cpu.do(Quiet(), at, end, [], 0)
            except Refused: break
            at += size
            if e and e[0] in ('jump', 'go') and start <= e[2 if e[0] == 'jump' else 1] < end: out.add(e[2 if e[0] == 'jump' else 1])
    finally: processors.data_place = old
    return out
