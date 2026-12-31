"""One reading of the rules (rules/1 to 5), written by Claude 2 to try them out. It checks modules, and it makes them: where a rule reads an answer,
it can search for one. It is no witness, because its author has seen the checker of 0.1. It is slow, and nothing of Canary needs it.
The numbers in the comments are those of the rules."""
import itertools
from fractions import Fraction
LIM = 1 << 126
class Refused(Exception):
    def __init__(s, rule, what='', goal=None): s.rule, s.what, s.goal = rule, what, goal; super().__init__(f'{rule}: {what}')
def refuse(rule, what): raise Refused(rule, what)
def fits(v):
    if not -LIM < v < LIM: raise Refused('1.1', 'a number is too large')
    return v
# ---- 1 Numbers
class Sum:
    __slots__ = ('c', 't')
    def __init__(s, c=0, t=()): s.c = fits(c); s.t = tuple(sorted((n, fits(a)) for n, a in (t.items() if isinstance(t, dict) else t) if a))
    def __eq__(s, o): return isinstance(o, Sum) and s.c == o.c and s.t == o.t
    def __hash__(s): return hash((s.c, s.t))
    def plus(s, o, k=1):
        d = dict(s.t)
        for n, a in o.t: d[n] = d.get(n, 0) + k * a
        return Sum(s.c + k * o.c, d)
    def times(s, k): return Sum(s.c * k, [(n, a * k) for n, a in s.t])
    def add(s, c): return Sum(s.c + c, s.t)
    def reduced(s, w): h = (1 << w - 1) - (w == 1); f = lambda v: (v + h) % (1 << w) - h; return Sum(f(s.c), [(n, f(a)) for n, a in s.t])     # 1.7
    def shrunk(s):                                                                                                                 # 1.4
        if not s.t: return s
        k = min((a & -a) for _, a in s.t); return Sum(s.c // k, [(n, a // k) for n, a in s.t])
    long = property(lambda s: len(s.t) > 6)
    def put(s, f):                    # other sums in place of its names
        r = Sum(s.c)
        for n, a in s.t: r = r.plus(f(n), a)
        return r
    def __repr__(s): return ' '.join([f'{a:+d}*{n}' if abs(a) != 1 else ('+' if a > 0 else '-') + f'v{n}' for n, a in s.t] + ([f'{s.c:+d}'] if s.c or not s.t else []))
def name(n): return Sum(0, ((n, 1),))
WIDTHS = {0: 64, 1: 32, 2: 16, 3: 8}; CODES = {v: k for k, v in WIDTHS.items()}
KINDS = {1: (0, 2**8 - 1), 2: (0, 2**16 - 1), 3: (0, 2**32 - 1), 4: (0, 2**64 - 1), 5: (-2**7, 2**7 - 1), 6: (-2**15, 2**15 - 1), 7: (-2**31, 2**31 - 1), 8: (-2**63, 2**63 - 1)}
BITS = {1: 8, 2: 16, 3: 32, 4: 64, 5: 8, 6: 16, 7: 32, 8: 64}
ELEMENT = {1: 1, 2: 2, 3: 4, 4: 8, 5: 1, 6: 2, 7: 4, 8: 8, 9: 4, 10: 8, 11: 1, 12: 16, 13: 64}
T, U = 32, 33
def upto(m): return ('upto', m)
def summed(s, w=64, clear=False): return ('sum', s, w, clear)
def reg(r, k=1): return (0, ((k, r),))
def num(c): return (c, ())
def is_reg(x): return x[0] == 0 and len(x[1]) == 1 and x[1][0][0] == 1
def is_num(x): return not x[1]
ALL = (1 << 64) - 1
class State:
    """What is known at one place (3)"""
    def __init__(s, machine, ans): s.m, s.ans = machine, ans; s.low, s.high, s.facts, s.cuts, s.products, s.choices, s.stack = [], [], [], [], [], [], {}; s.reg = [upto(ALL)] * 34; s.f = 0; s.flags = None; s.deep = 0; s.sp = 4 if machine == 1 else 31
    PARTS = ('low', 'high', 'facts', 'cuts', 'products', 'choices', 'reg')
    def keep(s): return [list(getattr(s, p)) for p in s.PARTS] + [dict(s.stack), s.f, s.flags]
    def back(s, k):
        for p, v in zip(s.PARTS, k): setattr(s, p, list(v))
        s.stack, s.f, s.flags = dict(k[-3]), k[-2], k[-1]
    # 1.2, 1.3
    def new(s, low, high):
        if len(s.low) >= 256: raise Refused('1.2', 'more than 256 names')
        s.low.append(fits(low)); s.high.append(fits(high)); return name(len(s.low) - 1)
    def lower(s, x):
        v = [a * (s.low[n] if a > 0 else s.high[n]) for n, a in x.t]; return None if abs(x.c) + sum(map(abs, v)) >= LIM else x.c + sum(v)
    def upper(s, x):
        v = [a * (s.high[n] if a > 0 else s.low[n]) for n, a in x.t]; return None if abs(x.c) + sum(map(abs, v)) >= LIM else x.c + sum(v)
    def within(s, x, a, b): l, h = s.lower(x), s.upper(x); return l is not None and h is not None and l >= a and h <= b
    def above(s, x, a=0): l = s.lower(x); return l is not None and l >= a
    # 1.5
    def note(s, x):
        x = x.shrunk()
        if s.above(x): return
        if len(x.t) == 1 and x.t[0][1] in (1, -1):
            i = x.t[0][0]; was = s.low[i] is not None and s.high[i] is not None and s.low[i] > s.high[i]
            if x.t[0][1] == 1: s.low[i] = -x.c
            else: s.high[i] = x.c
            if was or s.low[i] is None or s.high[i] is None or s.low[i] <= s.high[i]: return
            x = Sum(s.high[i] - s.low[i])
        if x.long: return
        if len(s.facts) >= 256: raise Refused('1.5', 'more than 256 facts')
        s.facts.append(x)
    # 1.6
    def show(s, g, why=''):
        g = g.shrunk()
        if s.above(g): return
        s.ans.reason(s, g, why)
    def holds(s, g, mu, use):
        rest = g.times(mu)
        for i, k in use: rest = rest.plus(s.facts[i], -k)
        return s.above(rest, 1 - mu)
    # 1.8
    def cut(s, x, k):
        p = 1 << k; W = Sum(x.c // p, [(n, a // p) for n, a in x.t if a % p == 0]); o = Sum(x.c % p, [(n, a) for n, a in x.t if a % p]); q = None
        if not o.t: q, r = W, o
        else:
            l, h = s.lower(o), s.upper(o)
            if l is not None and h is not None and l // p == h // p: q, r = W.add(l // p), o.add(-p * (l // p))
            else:
                v = next((v for oo, kk, v in s.cuts if oo == o and kk == k), None)
                if v is None:
                    if len(o.t) > 5 or l is None or h is None: return None
                    v = s.new(l // p, h // p)
                    if len(s.cuts) >= 32: raise Refused('1.8', 'more than 32 cuts')
                    s.cuts.append((o, k, v)); s.note(o.plus(v, -p)); s.note(Sum(p - 1).plus(o, -1).plus(v, p)); s.fresh = True
                q, r = W.plus(v), o.plus(v, -p)
        return None if q.long or r.long else (q, r)
    fresh = False
    # 1.9
    def exact(s, x, w, sign=False):
        x = x.reduced(w); lo = -(1 << w - 1) if sign else 0; hi = lo + (1 << w) - 1; p = 1 << w; l, h = s.lower(x), s.upper(x)
        if l is not None and h is not None and (l - lo) // p == (h - lo) // p: return x.add(-p * ((l - lo) // p))
        return s.ans.exact(s, x, w, lo, hi)
    def exact_by(s, x, w, lo, hi, how, t=None):
        if how == 0: r = s.cut(x.add(-lo), w); return None if r is None else r[1].add(lo)
        a = x if how == 1 else x.plus(t, -(1 << w))
        if a.long: refuse('1.9', 'long')
        s.show(a.add(-lo), 'exact, from below'); s.show(Sum(hi).plus(a, -1), 'exact, from above'); return a
    # ---- 3.2, 3.4
    def write(s, d, v, what=''):
        if s.flags and s.flags[0] == 'result' and s.flags[1] == d: s.flags = None; s.choices = []
        if v[0] == 'sum':
            x = v[1].reduced(v[2])
            v = summed(x, v[2], v[3])
            v = s.widened(x, v[2], v[3])
        if d == s.sp:
            if v[0] != 'sum' or v[2] != 64: refuse('3.4', 'the stack pointer is not known')
            f = v[1].plus(name(0), -1).reduced(64)
            if f.t or not -(1 << 30) <= f.c <= 0 or f.c % (8 if s.m == 1 else 16): refuse('3.4', f'the stack pointer would be S {f!r}')
            s.f = f.c; s.deep = max(s.deep, -f.c); s.stack = {p: x for p, x in s.stack.items() if p >= s.f}; return
        s.reg[d] = v
    def widened(s, x, w, clear):
        l, h, p = s.lower(x), s.upper(x), 1 << w
        return summed(x.add(-p * (l // p))) if w < 64 and clear and l is not None and h is not None and l // p == h // p else summed(x, w, clear)
    def known(s, r):
        h = s.get(r)
        if h[0] == 'door': refuse('3.3', 'a door is no number')
        return h
    def get(s, r): return summed(name(0).add(s.f)) if r == s.sp else s.reg[r]
    # 3.3
    def read(s, x, w):
        if x[0] is None: return 'sum', x[1].reduced(w), w              # a sum given as it is: a place in the data
        c, rs = x[0], list(x[1])
        if not rs: return 'sum', Sum(c).reduced(w), w
        v = s.known
        hs = [v(r) for _, r in rs]
        if any(h[0] == 'upto' for h in hs) and not any(h[0] == 'sum' for h in hs) and (c < 0 or any(k < 0 for k, _ in rs) or c + sum(k * h[1] for (k, _), h in zip(rs, hs)) > (1 << w) - 1): return 'upto', (1 << w) - 1
        for _, r in rs:
            if v(r)[0] == 'upto': s.reg[r] = summed(s.new(0, v(r)[1]))
        W = min([w] + [v(r)[2] for _, r in rs if not v(r)[3]])
        for _, r in rs:
            h = v(r)
            if h[3] and h[2] < W:
                e = s.exact(h[1], h[2]); s.reg[r] = summed(e if e is not None else s.new(0, (1 << h[2]) - 1))
        t = Sum(c)
        for k, r in rs: t = t.plus(v(r)[1], k)
        t = t.reduced(W)
        if not t.long: return 'sum', t, W
        b = s.ans.bits(s, t, w) if W == w else 0
        if b >= w: refuse('3.3', 'more bits than there are')
        if b: s.show(t, 'a long sum, from below'); s.show(t.times(-1).add((1 << b) - 1), 'a long sum, from above')
        return 'upto', (1 << (b or w)) - 1
    def size(s, x, w):
        if is_num(x): return x[0] % (1 << w)
        h = s.known(x[1][0][1]); top = (1 << w) - 1
        if h[0] == 'upto': return min(h[1], top)
        if h[0] == 'sum' and h[2] >= w:
            r = h[1].reduced(w)
            if s.within(r, 0, top): return s.upper(r)
        return top
    def full(s, x, w): r = s.read(x, w); return r[1] if r[0] == 'sum' and r[2] == w else None
    def held(s, x): return is_reg(x) and s.get(x[1][0][1])[0] == 'sum'
    def loose(s, x): return is_reg(x) and s.known(x[1][0][1])[0] != 'sum'
    @staticmethod
    def result_of(x, w): return summed(x) if w == 64 else summed(x, w, True)
    # ---- 4.1
    def set(s, d, x, k):
        r = s.read(x, k)
        if r[0] == 'upto': s.write(d, r)
        elif r[2] == k:
            if k in (8, 16, 32, 64): s.write(d, s.result_of(r[1], k))
            else: q = s.cut(r[1], k); s.write(d, summed(q[1]) if q else upto((1 << k) - 1))
        else: s.write(d, summed(r[1], r[2]) if k in (32, 64) else upto((1 << k) - 1))
    def merge(s, d, x, w):
        r = s.read(x, w); old = s.get(d); H = None
        if old[0] == 'sum' and old[2] == 64 and not old[1].t: H = old[1].c % (1 << 64); H -= H % (1 << w)
        if r[0] == 'upto': s.write(d, upto(ALL if H is None else H + r[1]))
        elif H is not None and r[2] == w and s.within(r[1], 0, (1 << w) - 1): s.write(d, summed(r[1].add(H)))
        else: s.write(d, summed(r[1], r[2]))
    def some(s, d, m): s.write(d, upto(m))
    def sign(s, d, x, k, w):
        r = s.read(x, k); e = s.exact(r[1], k, True) if r[0] == 'sum' and r[2] == k else None
        s.write(d, upto((1 << w) - 1) if e is None else s.result_of(e, w))
    # ---- 4.2
    def shr(s, d, x, k, w):
        if s.loose(x): return s.write(d, upto(s.size(x, w) >> k))
        v = s.full(x, w); v = s.exact(v, w) if v is not None else None; q = s.cut(v, k) if v is not None else None
        s.write(d, summed(q[0]) if q else upto((1 << w) - 1 >> k))
    def sar(s, d, x, k, w):
        v = s.full(x, w); v = s.exact(v, w, True) if v is not None else None; q = s.cut(v, k) if v is not None else None
        s.write(d, s.result_of(q[0], w) if q else upto((1 << w) - 1))
    def align(s, d, x, k, w):
        if s.loose(x): return s.write(d, upto(s.size(x, w)))
        v = s.full(x, w)
        if v is not None and w < 64: v = s.exact(v, w)
        q = s.cut(v, k) if v is not None else None; r = v.plus(q[1], -1) if q else None
        s.write(d, summed(r) if r is not None and not r.long else upto((1 << w) - 1))
    # ---- 4.3
    def and_(s, d, x, y, w):
        if is_num(x) and not is_num(y): x, y = y, x
        top = (1 << w) - 1
        if is_reg(x) and x == y: return s.set(d, x, w)
        if is_num(y):
            b = y[0] & top
            if b == 0: return s.write(d, summed(Sum(0)))
            if b == top: return s.set(d, x, w)
            if b & b + 1 == 0: return s.set(d, x, b.bit_length())
            k = (b & -b).bit_length() - 1
            if b == top + 1 - (1 << k): return s.align(d, x, k, w)
            return s.write(d, upto(min(b, s.size(x, w))))
        m = min(s.size(x, w), s.size(y, w))
        if s.loose(x) and s.loose(y): return s.write(d, upto(m))
        rs = [s.read(x, w), s.read(y, w)]; v = s.new(0, m)
        for r in rs:
            if r[0] == 'sum' and r[2] == w:
                e = s.exact(r[1], w)
                if e is not None: s.note(e.plus(v, -1))
        s.write(d, summed(v))
    def or_(s, d, x, y, w):
        if is_num(x) and not is_num(y): x, y = y, x
        top = (1 << w) - 1
        if is_reg(x) and x == y: return s.set(d, x, w)
        if is_num(y):
            b = y[0] & top
            if b == 0: return s.set(d, x, w)
            if b == top: return s.write(d, summed(Sum(b)))
            if s.held(x):
                L = b.bit_length(); r = s.full(x, w)
                if r is not None and all(a % (1 << L) == 0 for _, a in r.t): c0 = r.c % (1 << L); return s.write(d, s.result_of(r.add((c0 | b) - c0), w))
            return s.write(d, summed(s.new(b, (1 << max(s.size(x, w), s.size(y, w)).bit_length()) - 1)))
        s.write(d, upto((1 << max(s.size(x, w), s.size(y, w)).bit_length()) - 1))
    def xor(s, d, x, y, w):
        if is_num(x) and not is_num(y): x, y = y, x
        top = (1 << w) - 1
        if is_reg(x) and x == y: return s.write(d, summed(Sum(0)))
        if is_num(y):
            b = y[0] & top
            if b == 0: return s.set(d, x, w)
            if b == top: return s.set(d, (-1 - x[0], tuple((-k, r) for k, r in x[1])), w)
            if b & b + 1 == 0 and s.held(x):
                r = s.full(x, w)
                if r is not None and s.within(r, 0, b): return s.write(d, summed(Sum(b).plus(r, -1)))
        s.write(d, upto((1 << max(s.size(x, w), s.size(y, w)).bit_length()) - 1))
    # ---- 4.4
    def mul(s, d, x, y, w):
        if is_num(x): x, y = y, x
        if is_num(y): return s.set(d, (x[0] * y[0], tuple((k * y[0], r) for k, r in x[1])), w)
        if s.held(x) and s.held(y):
            a, b = s.full(x, w), s.full(y, w)
            if a is not None and b is not None:
                if not b.t: return s.mul(d, x, (b.c, ()), w)
                if not a.t: return s.mul(d, y, (a.c, ()), w)
            for q, Y, P in s.products:
                same = lambda m, n: m.plus(n, -1).reduced(w) == Sum(0)
                if a is not None and b is not None and (same(a, q) and same(b, Y) or same(a, Y) and same(b, q)): return s.write(d, s.result_of(P, w))
        m = s.size(x, w) * s.size(y, w); s.write(d, upto(min(m, (1 << w) - 1)))
    def under(s, d, x, y, w): s.write(d, upto(min(s.size(x, w), s.size(y, w))))
    def divide(s, d, e, x, y, w, stops):
        a = s.full(x, w); X = s.exact(a, w) if a is not None else None; b = s.full(y, w); Y = s.exact(b, w) if b is not None else None
        if X is None or Y is None: refuse('4.4', 'the numbers of a division are not known')
        if stops: s.show(Y.add(-1), 'the divisor is not 0')
        elif not s.above(Y, 1) and not s.ans.divisor(s, Y): m = s.size(x, w); s.write(d, upto(m)); s.write(e, upto(ALL)); return
        top = (1 << w) - 1; hx = min([top] + [v for v in [s.upper(X)] if v is not None]); hy = min([top] + [v for v in [s.upper(Y)] if v is not None]); ly = max([1] + [v for v in [s.lower(Y)] if v is not None])
        q = s.new(0, hx // ly); r = s.new(0, min(hx, hy - 1))
        if not Y.t: g = X.plus(q, -Y.c).plus(r, -1); s.note(g); s.note(g.times(-1))
        else: s.note(X.plus(q, -1)); s.note(X.plus(r, -1)); s.note(Y.add(-1).plus(r, -1))
        P = X.plus(r, -1)
        if not P.long:
            if len(s.products) >= 32: refuse('4.4', 'more than 32 products')
            s.products.append((q, Y, P))
        s.write(d, summed(q)); s.write(e, summed(r))
    def zero(s, x, w):
        v = s.full(x, w)
        if v is None or v != Sum(0): refuse('4.4', 'the upper half of a division is not 0')
    def nonzero(s, x, w):
        if not s.held(x): return None
        v = s.full(x, w); return v if v is not None and s.within(v, 1, (1 << w) - 1) else None
    def ones(s, d, x, w): s.write(d, upto(s.size(x, w).bit_length()))
    def first(s, d, x, w): v = s.nonzero(x, w); s.write(d, upto(ALL if v is None else s.upper(v).bit_length() - 1))
    def top(s, d, x, w): v = s.nonzero(x, w); s.write(d, upto(ALL if v is None else w - 1))
    def zeros(s, d, x, w): v = s.nonzero(x, w); s.write(d, upto(w if v is None else w - s.lower(v).bit_length()))
    def turn(s, d, x, w): v = s.nonzero(x, w); s.write(d, upto((1 << w) - 1) if v is None else summed(s.new(1, (1 << w) - 1)))
    # ---- 3.5, 4.7
    def compare(s, x, y, w):
        def named(e):
            v = s.read(e, w)
            if v[0] == 'upto' and is_reg(e): n = s.new(0, (1 << w) - 1); s.write(e[1][0][1], summed(n, w)); return n
            return v[1] if v[0] == 'sum' and v[2] == w else None
        a = named(x); b = named(y); s.choices = []; s.flags = None if a is None or b is None else ('compare', a, b, w, 'full', {})
    def carry(s, x, y, w):
        """Below says that x + y reaches 2^w: that -1 - y is below x. The next result takes this along"""
        a = s.full(x, w); b = s.full(y, w); s.flags = None; s.choices = []
        if a is None or b is None or (c := b.times(-1).add(-1)).long: return None
        return ('compare', c, a, w, 'carry', {})
    def result(s, d, w, full='plain', carry=None): s.choices = []; s.flags = ('result', d, w, full, carry)
    def lost(s): s.flags = None; s.choices = []
    OPPOSITE = {'equal': 'not equal', 'below': 'above or equal', 'above': 'below or equal', 'less': 'greater or equal', 'greater': 'less or equal', 'minus': 'plus'}; OPPOSITE.update({v: k for k, v in list(OPPOSITE.items())}); OPPOSITE['unknown'] = 'unknown'
    def ask(s, c):
        """Step 1 to 3 of asking. Gives whether something can be learned."""
        if s.flags and s.flags[0] == 'result' and s.flags[4] and c in ('below', 'above or equal'): s.flags = s.flags[4]
        if s.flags and s.flags[0] == 'result':
            _, d, w, full, _ = s.flags; ch = s.choices
            if s.reg[d][0] == 'upto': s.reg[d] = summed(s.new(0, s.reg[d][1]))
            v = s.full(reg(d), w); s.flags = None if v is None else ('compare', v, Sum(0), w, full, {}); s.choices = ch
        f = s.flags
        if f is None or c == 'unknown': return False
        _, x, y, w, full, nums = f
        if full == 'carry' and c not in ('below', 'above or equal'): return False
        if full == 'plain' and c not in ('equal', 'not equal', 'minus', 'plus') or full == 'signed' and c in ('below', 'below or equal', 'above', 'above or equal') or c in ('minus', 'plus') and y != Sum(0): return False
        way = 'e' if 'qual' in c and c in ('equal', 'not equal') else 's' if c in ('less', 'less or equal', 'greater', 'greater or equal', 'minus', 'plus') else 'u'
        if way in nums: return True
        p = 1 << w
        if way == 'e':
            a, b = x.reduced(w), y.reduced(w)
            if s.within(a, 0, p - 1) and s.within(b, 0, p - 1) or s.within(a, -(p >> 1), (p >> 1) - 1) and s.within(b, -(p >> 1), (p >> 1) - 1): X, Y = a, b
            else: X = s.exact(x, w); Y = s.exact(y, w) if X is not None else None
        else: X = s.exact(x, w, way == 's'); Y = s.exact(y, w, way == 's') if X is not None else None
        if X is None or Y is None: s.flags = None; return False
        s.flags = ('compare', x, y, w, full, {**nums, way: (X, Y)}); return True
    def learn(s, c):
        nums = s.flags[5]; X, Y = nums['e' if c in ('equal', 'not equal') else 's' if c in ('less', 'less or equal', 'greater', 'greater or equal', 'minus', 'plus') else 'u']; D = X.plus(Y, -1); N = D.times(-1)
        if c == 'equal': s.note(D); s.note(N)
        elif c == 'not equal':
            if s.above(D): s.note(D.add(-1))
            elif s.above(N): s.note(N.add(-1))
            else:
                k = s.ans.unequal(s, D)
                if k == 3: X = s.exact(X, s.flags[3]); Y = s.exact(Y, s.flags[3]) if X is not None else None; k = 0 if Y is None else 1; D = X.plus(Y, -1) if k else D
                if k == 1: s.show(D); s.note(D.add(-1))
                elif k == 2: s.show(N); s.note(N.add(-1))
        elif c in ('below', 'less'): s.note(N.add(-1))
        elif c in ('below or equal', 'less or equal'): s.note(N)
        elif c in ('above', 'greater'): s.note(D.add(-1))
        elif c in ('above or equal', 'greater or equal'): s.note(D)
        elif c == 'minus': s.note(X.times(-1).add(-1))
        elif c == 'plus': s.note(X)
        for cc, v, A, B in s.choices:
            if cc == c: s.note(v.plus(A, -1)); s.note(A.plus(v, -1))
            elif cc == s.OPPOSITE[c]: s.note(v.plus(B, -1)); s.note(B.plus(v, -1))
    # ---- 4.5
    def pick(s, d, c, x, y, w):
        if s.loose(x) and s.loose(y): return s.write(d, upto(max(s.size(x, w), s.size(y, w))))
        a = s.read(x, w); b = s.read(y, w); no = upto((1 << w) - 1)
        if a[0] != 'sum' or b[0] != 'sum' or a[2] != w or b[2] != w: return s.write(d, no)
        X, Y = a[1], b[1]
        if X == Y: return s.write(d, s.result_of(X, w))
        e = [s.lower(X), s.lower(Y), s.upper(X), s.upper(Y)]
        if None in e: return s.write(d, no)
        can = s.ask(c); v = s.new(min(e[:2]), max(e[2:])); n = v.t[0][0]
        sums = s.ans.choice(s, v, X, Y, c, can)
        for cc, Z in ((c, X), (s.OPPOSITE[c], Y)):
            k = s.keep()
            if can: s.learn(cc)
            for g in sums: s.show(g.put(lambda m: Z if m == n else name(m)), 'a claim about a choice')
            s.back(k)
        for g in sums: s.note(g)
        if len(s.choices) < 4 and s.flags and s.flags[0] == 'compare': s.choices.append((c, v, X, Y))
        s.write(d, s.result_of(v, w))
    # ---- 3.4 To reach
    def base(s, a):
        bs = [n for n, k in a.t if k == 1 and (n == 0 or n in s.areas)]
        if len(bs) != 1: refuse('3.4', f'{len(bs)} bases in {a!r}')
        if bs[0] == 0:
            e, b = s.block
            if not b: refuse('3.4', 'no block')
            begin = -e - b - (8 if s.m == 1 else 0)
            if s.f > begin: refuse('3.4', 'the stack pointer is above the block')
            return dict(name=0, bytes=Sum(b), mode='write', element=16, align=16, below=None, kind='block'), a.plus(name(0), -1).add(-begin)
        return s.areas[bs[0]], a.plus(name(bs[0]), -1)
    def aligned(s, area, offset, z, rule='3.4'):
        if z > 1 and (area['align'] % z or offset.c % z or any(k % z for _, k in offset.t)): refuse(rule, f'not at a multiple of {z}')
    def reach(s, x, n, write, z=1, shared=False):
        r = s.read(x, 64)
        if r[0] != 'sum' or r[2] != 64: refuse('3.4', 'the address is not known')
        a = r[1]; f = a.plus(name(0), -1); e, b = s.block; hi = -e - (8 if s.m == 1 else 0); lo = hi - b
        if not f.t and (not b or f.c + n <= lo or f.c >= hi):
            f = f.c
            if f < s.f: refuse('3.4', 'below the stack pointer')
            if f + n > 0: refuse('3.4', 'above the stack of this function')
            if (f + (8 if s.m == 1 else 0)) % z: refuse('3.4', f'not at a multiple of {z}')
            return dict(kind='place', name=0, mode='write', below=None), f
        area, o = s.base(a)
        if write and area['mode'] not in ('write', 'shared'): refuse('3.4', 'this memory is not to be written')
        if area['mode'] == 'shared':
            if n != area['element']: refuse('3.4', 'a shared cell in pieces')
            z = max(z, n)
        rest = area['bytes'].plus(o, -1).add(-n)
        if not (s.above(o) and s.above(rest)):
            t = s.ans.around(s, [lambda o: o, lambda o: area['bytes'].plus(o, -1).add(-n)], o)
            if t is not None: o = o.plus(t, -(1 << 64))
            s.show(o, 'inside, from below'); s.show(area['bytes'].plus(o, -1).add(-n), 'inside, from above')
        s.aligned(area, o, z); return area, o
    def whole(s, area, o, n): return n == area['element'] and o.c % n == 0 and all(k % n == 0 for _, k in o.t)
    # ---- 4.6
    def load(s, d, x, n, sign=0, z=1):
        area, o = s.reach(x, n, False, z); top = (1 << 8 * n) - 1
        if area['kind'] == 'place':
            v = s.stack.get(o)
            if v and v[0] == n and not sign: return s.write(d, v[1])
        elif area['kind'] == 'doors':
            if n != 8 or o.t or o.c % 8 or sign: refuse('4.6', 'a door is read whole and by its number')
            return s.write(d, ('door', area['table'], o.c // 8, area['name']))
        elif area['kind'] == 'table' and s.whole(area, o, n) and not sign: return s.write(d, upto(area['largest']))
        elif area['below'] is not None and s.whole(area, o, n) and not sign: v = s.new(0, top); s.note(area['below'].add(-1).plus(v, -1)); return s.write(d, summed(v))
        if not sign: return s.write(d, upto(top))
        v = s.new(-(1 << 8 * n - 1), (1 << 8 * n - 1) - 1); s.write(d, s.result_of(v, sign))
    def forget(s, f, n): s.stack = {p: v for p, v in s.stack.items() if p + v[0] <= f or p >= f + n}
    def store(s, x, n, y, z=1):
        area, o = s.reach(x, n, True, z)
        if area['kind'] == 'place':
            s.forget(o, n); v = None
            if n == 8:
                if is_num(y): v = summed(Sum(y[0]).reduced(64))
                elif is_reg(y): v = s.get(y[1][0][1])
            elif n == 4:
                r = s.read(y, 32)
                if r[0] == 'upto': v = r
                elif r[2] == 32: v = summed(r[1], 32, True); v = summed(r[1]) if s.within(r[1], 0, 2**32 - 1) else v
            if v:
                if len(s.stack) >= 32: refuse('3.4', 'more than 32 values on the stack')
                s.stack[o] = (n, v)
        elif is_reg(y) and s.known(y[1][0][1]) is None: pass
        elif area['kind'] == 'doors': refuse('4.6', 'doors are not written')
        elif area['below'] is not None:
            if not s.whole(area, o, n): refuse('4.6', 'not a whole element of an array with a promise')
            v = s.full(y, 8 * n); v = s.exact(v, 8 * n) if v is not None else None
            if v is None: refuse('4.6', 'what is written is not known')
            s.show(area['below'].add(-1).plus(v, -1), 'the promise of the elements')
    def touch(s, x, n, write, z=1):
        area, o = s.reach(x, n, write, z)
        if area['kind'] == 'place': 
            if write: s.forget(o, n)
        elif area['kind'] == 'doors' or area['mode'] == 'shared' or write and area['below'] is not None: refuse('4.6', 'not with this memory')
    def share(s, x, n):
        area, o = s.reach(x, n, True)
        if area['mode'] != 'shared': refuse('4.6', 'this memory is not shared')
        s.used_shared = True
    used_shared = False; block = (0, 0); areas = {}
