"""The same reading, page 6: from bytes to steps. See rules.py. Gives for one instruction its length and does its steps on a state.
What goes elsewhere is handed to `walk` as (kind, ...)."""
import os, re, functools
from rules import *
HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def no(why): raise Refused('6', why)
def signed(b): return int.from_bytes(b, 'little', signed=True)
@functools.lru_cache
def lines(name):
    out = []
    for l in open(f'{HERE}/rules/{name}.txt'):
        if l[0] != '#' and l.strip(): out.append([x.strip() for x in l.rstrip('\n').split('|')])
    return out
CC = ['unknown', 'unknown', 'below', 'above or equal', 'equal', 'not equal', 'below or equal', 'above', 'minus', 'plus', 'unknown', 'unknown', 'less', 'greater or equal', 'less or equal', 'greater']
NEEDS = {'v2': 1, 'v3': 2, 'aes': 4, 'sha': 8, 'lse': 1, 'crc': 2}
# ==== x86-64
@functools.lru_cache
def table():
    t = {}
    for number, (head, operands, width, needs, meaning) in enumerate(lines('x86-64')):
        m, p, rest = head.split(':', 2); op, *conds = rest.split(); k = None
        if '/' in op: op, k = op.split('/')
        if re.fullmatch('[01][01k]{7}|[01][01kw]{7}', op):
            for v in range(256):
                b = f'{v:08b}'
                if all(c in 'kw' or c == x for c, x in zip(op, b)): t.setdefault((int(m), v), []).append((p, ('op', int(''.join(x for c, x in zip(op, b) if c == 'k') or '0', 2)), conds, operands.split(',') if operands else [], width, needs.split(), meaning))
            continue
        a, _, b = op.partition('-'); plus = None
        if '+' in a: a, plus = a.split('+')
        lo = int(a, 16); hi = int(b, 16) if b else lo + (15 if plus == 'c' else 7 if plus else 0)
        for v in range(lo, hi + 1): t.setdefault((int(m), v), []).append((p, ('modrm', None if k == 'k' else int(k)) if k is not None else None, conds, operands.split(',') if operands else [], width, needs.split(), meaning))
    return t
class X86:
    def __init__(s, code): s.code = code
    def do(s, st, at, limit, tables, data_at):
        """One instruction at `at`. Gives (its length, what goes elsewhere or None, what it needs)."""
        c = s.code; i = at; p66 = 0; rep = None; lock = False; idle = False; first = at
        def byte():
            nonlocal i
            if i >= limit: no('the bytes end inside an instruction')
            i += 1; return c[i - 1]
        while i < limit and c[i] in (0x66, 0xf2, 0xf3, 0xf0, 0x2e):
            b = byte()
            if b == 0x66: idle |= p66 > 0; p66 = 1
            elif b == 0x2e: idle = True
            elif b == 0xf0: lock = no('lock twice') if lock else True
            else: rep = no('two of f2, f3') if rep else b
        prefixed = i > at; W = R = X = B = L = 0; vex = False; v = 15; rex = False; b = byte()
        if b in (0xc4, 0xc5):
            if prefixed: no('a prefix before VEX')
            vex = True; b1 = byte(); R = ~b1 >> 7 & 1; m = 1
            if b == 0xc4: X = ~b1 >> 6 & 1; B = ~b1 >> 5 & 1; m = b1 & 31; b1 = byte(); W = b1 >> 7
            if not 1 <= m <= 3: no('no such map')
            v = ~b1 >> 3 & 15; L = b1 >> 2 & 1; pp = b1 & 3; p66 = pp == 1; rep = {2: 0xf3, 3: 0xf2}.get(pp); unused = b1 >> 3 & 15 == 15; op = byte()
        else:
            if p66 and rep: no('66 with f2 or f3')
            if b & 0xf0 == 0x40: rex = True; W, R, X, B = b >> 3 & 1, b >> 2 & 1, b >> 1 & 1, b & 1; b = byte()
            m, op, unused = 0, b, True
            if b == 0x0f:
                m, op = 1, byte()
                if op in (0x38, 0x3a): m = 2 if op == 0x38 else 3; op = byte()
        pre = '66' if p66 else 'f3' if rep == 0xf3 else 'f2' if rep else '-'; found = table().get((m, op), [])
        if not found: no(f'no line for map {m}, {op:02x}')
        modrm = None; mem = None
        if any(o in ('reg', 'rm') for l in found for o in l[3]):
            modrm = byte(); mod, mid, low = modrm >> 6, modrm >> 3 & 7, modrm & 7
            if mod != 3:
                base = low | B << 3; index = None; scale = 1; d = 0; place = False
                if low == 4:
                    sib = byte(); scale = 1 << (sib >> 6); ix = sib >> 3 & 7 | X << 3; index = None if ix == 4 else ix; base = sib & 7 | B << 3
                    if sib & 7 == 5 and mod == 0: base = None; d = signed(bytes(byte() for _ in range(4)))
                elif low == 5 and mod == 0: base = None; place = True; d = signed(bytes(byte() for _ in range(4)))
                if mod == 1: d = signed(bytes([byte()]))
                if mod == 2: d = signed(bytes(byte() for _ in range(4)))
                mem = (d, base, index, scale, place)
                if base is None and index is None and not place: no('an address without a register')
        def holds(l):
            p, k, conds, ops, width, needs, _ = l
            if not (p == pre or p == 'o' and pre in ('-', '66')): return False
            if k and k[0] == 'modrm' and k[1] is not None and k[1] != mid: return False
            if vex != ('v' in conds) and '*' not in conds: return False
            if lock != ('lock' in conds): return False
            if 'm' in conds and mem is None or 'r' in conds and mem is not None: return False
            for x in conds:
                if re.fullmatch('rm[0-7]', x) and low != int(x[2]): return False
                if x in ('W0', 'W1') and W != int(x[1]) or x in ('L0', 'L1') and L != int(x[1]): return False
            if vex and 'v3' not in conds and not unused or 'norex' in conds and rex or 'B0' in conds and B or idle and 'fill' not in conds: return False
            return True
        fit = [l for l in found if holds(l)]
        if len(fit) != 1:
            if len({l[6] for l in fit}) > 1 or len(fit) > 1 and not all('i8<' in ''.join(l[5]) for l in fit): raise SystemExit(f'two lines fit {c[at:i].hex()}: {fit}')
            if not fit: no(f'no line fits {c[at:i].hex(" ")}')
        p, k, conds, ops, width, needs, meaning = fit[0]; kk = (k[1] if k[0] == 'op' or k[1] is not None else mid) if k else None
        base_w = 64 if W else 32
        w = {'b': 8, 'y': base_w, 'z': base_w if W or not p66 or vex else 16, 'q': 64}.get(width[0], base_w)
        if width[0] == 'g': w = 8 if op & 1 == 0 else base_w if W or not p66 else 16
        bn = int(width[1]) if width[0] in 'byzgq' and len(width) > 1 else w // 8
        n = None
        for o in ops:
            if o in ('i8', 'iz', 'iv'): size = 1 if o == 'i8' else {8: 1, 16: 2, 32: 4, 64: 4}[w] if o == 'iz' else 8 if W else 4; raw = bytes(byte() for _ in range(size)); n = signed(raw)
        if i - at > 15: no('longer than 15 bytes')
        need = 0
        for x in needs:
            if x in NEEDS: need |= NEEDS[x]
            elif not eval(x.replace('=0', '==0'), {'i8': n & 0xff}): no('a condition of the number')
        if vex and need & 1: need = need & ~1 | 2
        if vex and any('v' == x or '*' == x for x in conds): need |= 2 if 'v2' in needs or 'v' in conds or '*' in conds else 0
        def address():
            d, base, index, scale, place = mem
            if place: return data_place(st, i + d, tables, data_at)
            r = tuple((k, r) for k, r in ((1, base), (scale, index)) if r is not None); return (d, r)
        def operand(o, bits):
            if o == 'reg': r = mid | R << 3
            elif o == 'rm':
                if mem is not None: return ('mem',)
                r = low | B << 3
            elif o == 'low': r = op & 7 | B << 3
            elif o == 'acc': r = 0
            elif o == 'vex': r = v
            elif o == 'cl': return ('reg', 1)
            elif o == 'one': return ('num', 1)
            else: return ('num', n)
            if bits == 8 and 4 <= r <= 7 and not rex: return ('high', r - 4)
            return ('reg', r)
        e = meaning; vec = width[0].isupper()
        a = operand(ops[0], w if not vec and e not in ('VEC', 'VECL') else 64) if ops else None
        second = [o for o in ops[1:] if o not in ('i8', 'iz', 'iv')]; b = operand(second[0], bn * 8 if not vec else 64) if second else ('num', n) if len(ops) > 1 else None
        go = X86Meaning(st, a, b, n, w, bn, address, len(ops), i, kk, op, vex, L, width, lock, mid | R << 3 if modrm is not None else 0, ops)
        return i - first, go.run(e), need
def data_place(st, p, tables, data_at):
    for number, nm, at, n in tables:
        if data_at + at <= p < data_at + at + n: return (None, name(nm).add(p - data_at - at))
    no('no constant table of this function there')
class X86Meaning:
    def __init__(s, *v): s.st, s.a, s.b, s.n, s.w, s.bn, s.address, s.count, s.behind, s.k, s.op, s.vex, s.L, s.width, s.lock, s.regfield, s.ops = v
    def x(s, o): return reg(o[1]) if o[0] == 'reg' else num(o[1]) if o[0] == 'num' else reg(T)
    def run(s, e):
        highs = [o for o in (s.a, s.b) if o and o[0] == 'high']
        if highs:
            twice = e == 'TEST' and s.a == s.b
            if len(highs) == 2 and not twice or s.a in highs and not (e == 'TEST' or e == 'ALU' and s.k == 7): no('ah, ch, dh or bh is not read there')
            if e not in ('ALU', 'TEST', 'MOV', 'MOVZX', 'MOVSX') or e != 'MOV' and any(o and o[0] == 'mem' for o in (s.a, s.b)): no('ah, ch, dh or bh is not read there')
            s.st.shr(T, reg(highs[0][1]), 8, 16); s.a, s.b = (('reg', T) if o in highs else o for o in (s.a, s.b))
        st, a, b, w = s.st, s.a, s.b, s.w; memory = [o for o in (a, b) if o and o[0] == 'mem']
        def loaded(o, n):
            if o and o[0] == 'mem': st.load(T, s.address(), n)
            return s.x(o) if o else None
        D = a[1] if a and a[0] == 'reg' and w >= 32 else T
        def rsp_ok(ok): 
            if a and a == ('reg', 4) and not ok: no('rsp is not written so')
        def put():
            if D == T:
                if a[0] == 'reg': st.merge(a[1], reg(T), w)
                else: st.store(s.address(), w // 8, reg(T))
        bits = w // 8; top = (1 << w) - 1; name_ = f'{e}'
        if s.lock and e != 'XCHG' and e not in ('XADD', 'CMPXCHG'):
            if e == 'LOCKED' and s.k == 7: no('lock cmp')
            st.share(s.address(), bits); return st.lost()
        if e in ('ALU', 'TEST'):
            if e == 'ALU' and s.k != 7: rsp_ok(w == 64)
            same = a[0] == 'reg' and a == b
            if a[0] == 'mem': X, Y = loaded(a, bits), s.x(b)
            else: Y = loaded(b, bits); X = s.x(a)
            if e == 'TEST':
                if same: return st.compare(X, num(0), w)
                st.and_(T, X, Y, w); return st.result(T, w, 'full')
            k = s.k
            if k == 7: return st.compare(X, Y, w)
            if k in (1, 4, 6): [None, st.or_, None, None, st.and_, None, st.xor][k](D, X, Y, w); st.result(D, w, 'full'); return put()
            plus = lambda q: (X[0] + q * Y[0], X[1] + tuple((q * kk, r) for kk, r in Y[1]))
            if k == 0: c = st.carry(X, Y, w); st.set(D, plus(1), w); st.result(D, w, carry=c); return put()
            if k == 5: st.compare(X, Y, w); st.set(D, plus(-1), w); return put()
            if k == 3 and same: st.pick(T, 'below', num(1), num(0), 64); st.set(D, reg(T, -1), w); st.lost(); return put()
            st.set(U, plus(1 if k == 2 else -1), w); st.pick(T, 'below', num(1), num(0), 64); st.set(D, (0, ((1, U), (1 if k == 2 else -1, T))), w); st.lost(); return put()
        if e in ('INC', 'DEC', 'NEG', 'NOT'):
            rsp_ok(False); X = loaded(a, bits); r = X[1][0][1]
            st.set(D, {'INC': (1, ((1, r),)), 'DEC': (-1, ((1, r),)), 'NEG': (0, ((-1, r),)), 'NOT': (-1, ((-1, r),))}[e], w)
            if e != 'NOT': st.result(D, w)
            return put()
        if e == 'SHIFT':
            rsp_ok(False); X = loaded(a, bits)
            if s.k in (0, 1): st.some(D, top); st.lost(); return put()
            if s.k not in (4, 5, 7): no('no such turn')
            if b[0] == 'reg':
                if s.k == 5: st.under(D, X, X, w)
                else: st.some(D, top)
                st.lost(); return put()
            k = b[1] % (64 if w == 64 else 32)
            if not 0 < k < w: no('shifted by nothing or by too much')
            if s.k == 4: st.set(D, (0, ((1 << k if k < 63 else -(1 << 63), X[1][0][1]),)), w)
            elif s.k == 5: st.shr(D, X, k, w)
            elif w >= 32: st.sar(D, X, k, w)
            else: st.some(D, top)
            st.result(D, w); return put()
        if e == 'MOV':
            if a[0] == 'mem': return st.store(s.address(), bits, s.x(b))
            rsp_ok(w == 64 and b[0] == 'reg')
            if b[0] == 'mem':
                if w >= 32: return st.load(a[1], s.address(), bits)
                st.load(T, s.address(), bits); return st.merge(a[1], reg(T), w)
            return st.set(a[1], s.x(b), w) if w >= 32 else st.merge(a[1], s.x(b), w)
        if e in ('MOVZX', 'MOVSX'):
            rsp_ok(False)
            if b[0] == 'mem': return st.load(a[1], s.address(), s.bn, w if e == 'MOVSX' else 0)
            return st.set(a[1], s.x(b), 8 * s.bn) if e == 'MOVZX' else st.sign(a[1], s.x(b), 8 * s.bn, w)
        if e == 'LEA': rsp_ok(w == 64); return st.set(a[1], s.address(), w)
        if e == 'PUSH': rsp_ok(False); st.write(4, summed(name(0).add(st.f - 8))); return st.store(reg(4), 8, s.x(a))
        if e == 'POP': rsp_ok(False); st.load(a[1], reg(4), 8); return st.set(4, (8, ((1, 4),)), 64)
        if e == 'LEAVE': st.set(4, reg(5), 64); st.load(5, reg(4), 8); return st.set(4, (8, ((1, 4),)), 64)
        if e == 'XCHGA' or e == 'XCHG' and a[0] == 'reg':
            if w < 32: no('xchg of parts of registers')
            if 4 in (a[1], b[1]): no('rsp is not written so')
            st.set(U, reg(a[1]), 64); st.set(a[1], reg(b[1]), w); return st.set(b[1], reg(U), w)
        if e in ('XCHG', 'XADD', 'CMPXCHG'):
            st.share(s.address(), bits); r = 0 if e == 'CMPXCHG' else b[1]
            if r == 4: no('rsp is not written so')
            st.some(r, top if w >= 32 and e != 'CMPXCHG' else ALL); return st.lost() if e != 'XCHG' else None
        if e == 'IMUL': rsp_ok(False); Y = loaded(b, bits); st.mul(a[1], Y if s.n is not None else s.x(a), num(s.n) if s.n is not None else Y, w); return st.lost()
        if e == 'MUL':
            X = loaded(a, bits)
            if s.k == 4: st.under(U, reg(0), X, w); st.mul(0, reg(0), X, w); st.under(2, reg(U), reg(U), w)
            else: st.some(0, top); st.some(2, top)
            return st.lost()
        if e == 'DIV8':
            st.set(T, loaded(a, 1), 8); st.divide(U, T, reg(0), reg(T), 16, True); u = st.full(reg(U), 64); u is None or st.show(Sum(255).plus(u, -1))     # None only while a way is looked at in advance
            st.set(U, (0, ((1, U), (256, T))), 64); st.merge(0, reg(U), 16); return st.lost()
        if e == 'DIV': X = loaded(a, bits); st.zero(reg(2), w); st.divide(0, 2, reg(0), X, w, True); return st.lost()
        if e == 'CWDE': return st.sign(0, reg(0), w // 2, w)
        if e == 'CDQ': return st.sar(2, reg(0), w - 1, w)
        if e == 'CMOV': rsp_ok(False); Y = loaded(b, bits); return st.pick(a[1], CC[s.op & 15], Y, s.x(a), w)
        if e == 'SETCC': st.pick(T, CC[s.op & 15], num(1), num(0), 64); return put()
        if e == 'LOST': loaded(memory[0], bits) if memory else None; return st.lost()
        if e in ('ONES', 'FIRST', 'TOP'): rsp_ok(False); {'ONES': st.ones, 'FIRST': st.first, 'TOP': st.top}[e](a[1], loaded(b, bits), w); return st.lost()
        if e in ('SOME', 'SOMEL', 'SOMER', 'CRC'):
            rsp_ok(False)
            if b and b[0] == 'mem': st.load(T, s.address(), s.bn)
            st.some(a[1], (1 << 32) - 1 if e == 'CRC' else top)
            return st.lost() if e == 'SOMEL' else st.result(a[1], w) if e == 'SOMER' else None
        if e in ('UNDER', 'UNDERR'): rsp_ok(False); Y = loaded(b, bits); st.under(a[1], Y, Y, w); return st.result(a[1], w) if e == 'UNDERR' else None
        if e == 'NOP': return None
        if e in ('JCC', 'JMP', 'CALL'): to = s.behind + s.n; return ('jump', CC[s.op & 15], to) if e == 'JCC' else ('go', to) if e == 'JMP' else ('call', to)
        if e == 'CALLX':
            X = loaded(a, 8); return ('door', X[1][0][1])
        if e == 'RET': return ('return',)
        size = {'B': 1, 'W': 2, 'D': 4, 'Q': 8, 'X': 16}
        V = 32 if s.L else 16; code, writes, free, al = '', False, False, False; z = 1; got = re.fullmatch('(Q4|Q8|Dq|[BWDQXVH])(w?)([ua]?)', s.width)
        if got: code, writes, free, al = got[1], got[2] == 'w', got[3] == 'u', got[3] == 'a'
        n = V if code == 'V' else V // 2 if code == 'H' else V // 4 if code == 'Q4' else V // 8 if code == 'Q8' else (32 if s.L else 8) if code == 'Dq' else size.get(code, 0)
        z = n if al else 16 if not free and not s.vex and n == 16 else 1
        if e in ('VEC', 'VECL'):
            if memory: st.touch(s.address(), n, writes, z)
            return st.lost() if e == 'VECL' else None
        if e in ('MASK1', 'MASK4', 'MASK8'): rsp_ok(False); return st.some(a[1], (1 << V // int(e[4])) - 1)
        if e == 'EXTRACT':
            if a[0] == 'mem': return st.touch(s.address(), n, True, z)
            rsp_ok(False); return st.some(a[1], (1 << 8 * n) - 1)
        if e == 'CVT':
            rsp_ok(False)
            if b[0] == 'mem': st.touch(s.address(), n, False, z)
            return st.some(a[1], top)
        if e == 'MULX':
            rsp_ok(False)
            if b[0] == 'mem': st.load(T, s.address(), bits)
            raise Refused('6', 'mulx is not in my reading')
        raise SystemExit('no meaning ' + e)
# ==== ARM64
@functools.lru_cache
def patterns(): return [(int(''.join('1' if c in '01' else '0' for c in p), 2), int(''.join('1' if c == '1' else '0' for c in p), 2), cond, needs, e) for p, cond, needs, e in lines('arm64')]
A_CC = ['equal', 'not equal', 'above or equal', 'below', 'minus', 'plus', 'unknown', 'unknown', 'above', 'below or equal', 'greater or equal', 'less', 'greater', 'less or equal']
def f(x, lo, n=1): return x >> lo & (1 << n) - 1
def sx(v, n): return v - (1 << n) if v >> n - 1 else v
COND = {'': lambda x: True, 'shift': lambda x: f(x, 22, 2) != 3, 'dmb': lambda x: f(x, 8, 2) != 0, 'crc': lambda x: (f(x, 10, 2) == 3) == (f(x, 31) == 1), 'extr': lambda x: f(x, 22) == f(x, 31) and (f(x, 31) == 1 or f(x, 15) == 0), 'rev': lambda x: f(x, 31) == 1 or f(x, 10, 2) != 3, 'not3': lambda x: f(x, 30, 2) != 3, 'sw': lambda x: f(x, 23, 2) != 0, 'ldst': lambda x: f(x, 30, 2) < 2 or f(x, 22, 2) != 3, 'ldstv': lambda x: f(x, 23) == 0 or f(x, 30, 2) == 0, 'twos': lambda x: f(x, 10, 2) != 3 or f(x, 30) == 1}
def pattern_line(x):
    fit = [l for l in patterns() if x & l[0] == l[1] and COND[l[2]](x)]
    if len(fit) > 1: raise SystemExit(f'two lines fit {x:08x}: {fit}')
    return fit[0] if fit else None
def bitmask(N, r, s_, w):
    v = N << 6 | 63 - s_
    if v == 0: no('no such pattern')
    e = v.bit_length() - 1
    if e < 1 or w == 32 and N: no('no such pattern')
    size = 1 << e; S = s_ % size; R = r % size
    if S == size - 1: no('no such pattern')
    x = (1 << S + 1) - 1; x = (x >> R | x << size - R) & (1 << size) - 1 if R else x
    return sum(x << k for k in range(0, w, size))
class Arm:
    def __init__(s, code): s.code = code
    def do(s, st, at, limit, tables, data_at):
        if at + 4 > limit: no('the bytes end inside an instruction')
        x = int.from_bytes(s.code[at:at + 4], 'little'); l = pattern_line(x)
        if not l: no(f'no line for {x:08x}')
        need = sum(NEEDS[k] for k in l[3].split()); return 4, s.run(st, x, l[4], at, tables, data_at), need
    def run(s, st, x, e, at, tables, data_at):
        d, n, m = f(x, 0, 5), f(x, 5, 5), f(x, 16, 5); w = 64 if f(x, 31) else 32; top = (1 << w) - 1; SP = 31
        R = lambda r: num(0) if r == 31 else reg(r)
        RS = lambda r: reg(r)                        # 31 is the stack pointer
        def W(r):
            if r == 18: no('register 18 is not written')
            return U if r == 31 else r
        def WS(r):
            if r == 31 and w != 64: no('the stack pointer has 64 bits')
            return W(r) if r != 31 else 31
        def scaled(a, k): return (a[0] * k, tuple((q * k, r) for q, r in a[1]))
        def added(a, b, k=1): return (a[0] + k * b[0], a[1] + tuple((k * q, r) for q, r in b[1]))
        def moved():
            kind, k = f(x, 22, 2), f(x, 10, 6)
            if k >= w: no('moved too far')
            if k == 0: return R(m)
            if kind == 0: return scaled(R(m), 1 << k if k < 63 else -(1 << 63))
            if m == 31: return num(0)
            if kind == 1: st.shr(U, R(m), k, w)
            elif kind == 2: st.sar(U, R(m), k, w)
            else: st.some(U, top)
            return reg(U)
        def widened(k):
            kind = f(x, 13, 3); y = R(m)
            if kind not in (3, 7) and m != 31:
                if kind < 3: st.set(U, y, 8 << kind)
                else: st.sign(U, y, 8 << kind - 4, 64)
                y = reg(U)
            return scaled(y, 1 << k)
        place = lambda o: data_place(st, at + o, tables, data_at)
        if e == 'ADR': return st.set(W(d), place(sx(f(x, 5, 19) << 2 | f(x, 29, 2), 21)), 64)
        if e in ('ADDI', 'ADD', 'ADDX'):
            o, S = f(x, 30), f(x, 29)
            if e == 'ADDI': y = num(f(x, 10, 12) << (12 if f(x, 22) else 0)); a = RS(n); to = W(d) if S else WS(d)
            elif e == 'ADD': y = moved(); a = R(n); to = W(d)
            else:
                k = f(x, 10, 3)
                if k > 4: no('widened and moved too far')
                y = widened(k); a = RS(n); to = W(d) if S else WS(d)
            if S and o: st.compare(a, y, w); return st.set(to, added(a, y, -1), w)
            if S and e == 'ADDI':
                if y[0] == 0: no('adds of 0')
                st.compare(a, scaled(y, -1), w); return st.set(to, added(a, y), w)
            st.set(to, added(a, y, -1 if o else 1), w)
            if S: st.result(to, w)
            return None
        if e in ('LOGICI', 'LOGIC'):
            op = f(x, 29, 2)
            if e == 'LOGICI': y = num(sx(bitmask(f(x, 22), f(x, 16, 6), f(x, 10, 6), w), w)); to = W(d) if op == 3 else WS(d)
            else:
                y = moved(); to = W(d)
                if f(x, 21): y = added(num(-1), y, -1)
            if n == 31 and op in (1, 2): return st.set(to, y, w)
            if not (is_num(y) or is_reg(y)): st.set(T, y, w); y = reg(T)
            [st.and_, st.or_, st.xor, st.and_][op](to, R(n), y, w)
            return st.result(to, w, 'signed') if op == 3 else None
        if e == 'MOVE':
            v, k, op = f(x, 5, 16), 16 * f(x, 21, 2), f(x, 29, 2)
            if k >= w or op == 1: no('no such move')
            if op == 0: return st.set(W(d), num(-1 - (v << k) if (v << k) < 1 << 63 else -1 - (v << k) + (1 << 64)), w)
            if op == 2: return st.set(W(d), num(v << k if (v << k) < 1 << 63 else (v << k) - (1 << 64)), w)
            st.set(U, R(d), 64); h = st.reg[U]
            if h[0] == 'sum' and h[2] == 64 and not h[1].t: c = h[1].c % (1 << 64); c = c & ~(0xffff << k) | v << k; return st.set(W(d), num(c - (1 << 64) if c >> 63 else c), w)
            return st.some(W(d), top)
        if e == 'FIELD':
            r, k, op = f(x, 16, 6), f(x, 10, 6), f(x, 29, 2)
            if r >= w or k >= w or f(x, 22) != f(x, 31) or op == 3: no('no such field')
            to = W(d); a = R(n); pow_ = lambda q: 1 << q if q < 63 else -(1 << 63)
            if op == 1: return st.some(to, top)
            if n == 31: return st.set(to, num(0), w)
            if op == 2:
                if k == w - 1: return st.set(to, a, w) if r == 0 else st.shr(to, a, r, w)
                if k >= r: st.set(U, a, k + 1); return st.set(to, reg(U), 64) if r == 0 else st.shr(to, reg(U), r, 64)
                if k + 1 == r: return st.set(to, scaled(a, pow_(w - r)), w)
                st.set(U, a, k + 1); return st.set(to, reg(U, pow_(w - r)), w)
            if k == w - 1: return st.set(to, a, w) if r == 0 else st.sar(to, a, r, w)
            st.sign(U, a, k + 1, 64)
            if k >= r:
                if r: st.sar(U, reg(U), r, 64)
                return st.set(to, reg(U), w)
            return st.set(to, reg(U, pow_(w - r)), w)
        if e == 'CARRY': st.some(W(d), top); return st.lost() if f(x, 29) else None
        if e == 'SELECT':
            c = f(x, 12, 4)
            if c > 13: no('always, as a choice')
            y = R(m); y = [[y, added(num(1), y)], [added(num(-1), y, -1), scaled(y, -1)]][f(x, 30)][f(x, 10)]
            return st.pick(W(d), A_CC[c], R(n), y, w)
        if e == 'DIVIDE':
            if f(x, 10): return st.some(W(d), top)
            st.divide(T, U, R(n), R(m), w, False); return st.set(W(d), reg(T), 64)
        if e == 'SHIFTR': return st.under(W(d), R(n), R(n), w)
        if e.startswith('SOME'): return st.some(W(d), (1 << int(e[4:] or w)) - 1)
        if e == 'TURN': return st.turn(W(d), R(n), w)
        if e == 'ZEROS': return st.zeros(W(d), R(n), w)
        if e in ('MADD', 'MADDL'):
            a, minus = f(x, 10, 5), f(x, 15); p, q = R(n), R(m); to = W(d)
            if e == 'MADDL':
                w = 64
                for r, o in ((T, p), (U, q)): st.set(r, o, 32) if f(x, 23) else st.sign(r, o, 32, 64)
                p, q = reg(T), reg(U)
            if a == 31 and not minus: return st.mul(to, p, q, w)
            st.mul(U, p, q, w); return st.set(to, added(R(a), reg(U), -1 if minus else 1), w)
        if e == 'HIGH': return st.under(W(d), R(n), R(m), 64)
        if e == 'B': return ('go', at + 4 * sx(f(x, 0, 26), 26))
        if e == 'BL': return ('call', at + 4 * sx(f(x, 0, 26), 26))
        if e == 'BLR': return ('door', n) if n != 31 else no('blr of 31')
        if e == 'RET': return ('return',)
        if e == 'BCOND':
            if f(x, 0, 4) > 13: no('always, as a condition')
            return ('jump', A_CC[f(x, 0, 4)], at + 4 * sx(f(x, 5, 19), 19))
        if e == 'CBZ': st.compare(R(d), num(0), w); return ('jump', 'not equal' if f(x, 24) else 'equal', at + 4 * sx(f(x, 5, 19), 19), 'lost')
        if e == 'TBZ':
            k = f(x, 19, 5) | f(x, 31) << 5; to = at + 4 * sx(f(x, 5, 14), 14)
            if k in (31, 63): st.compare(R(d), num(0), k + 1); return ('jump', 'less' if f(x, 24) else 'greater or equal', to, 'lost')
            st.set(U, R(d), k + 1)
            if k: st.shr(U, reg(U), k, 64)
            st.compare(reg(U), num(0), 64); return ('jump', 'not equal' if f(x, 24) else 'equal', to, 'lost')
        if e == 'LOST': return st.lost()
        if e == 'NOP': return None
        V = f(x, 26)
        def vector(r):
            if 8 <= r % 32 <= 15: no('the lower half of v8 to v15')
        def move(addr, size, r, read, sign=0):
            if V: return (vector(r) if read else None, st.touch(addr, size, not read))[1]
            if read: st.load(W(r), addr, size, sign)
            else: st.store(addr, size, R(r))
        if e == 'V': return vector(d)
        if e == 'LITERAL':
            o = f(x, 30, 2); a = place(4 * sx(f(x, 5, 19), 19)); return move(a, 4 << o, d, True) if V else move(a, 8 if o == 1 else 4, d, True, 64 if o == 2 else 0)
        size, o = 1 << f(x, 30, 2), f(x, 22, 2); base = reg(n)
        if e in ('OFFSET', 'OFFSET9', 'INDEX', 'POST', 'PRE'):
            if V: size = 16 if o >= 2 else size; read, sign = bool(o & 1), 0
            else: read, sign = o > 0, {2: 64, 3: 32}.get(o, 0)
            imm = sx(f(x, 12, 9), 9); hint = not V and size == 8 and o == 2
            if hint: return no('a hint that moves') if e in ('POST', 'PRE') else None
            if e in ('POST', 'PRE'):
                if n == 18 or not V and d == n and n != 31: no('the register that moves')
                if e == 'PRE': st.set(n, (imm, ((1, n),)), 64); return move(base, size, d, read, sign)
                move(base, size, d, read, sign); return st.set(n, (imm, ((1, n),)), 64)
            if e == 'OFFSET': return move((f(x, 10, 12) * size, base[1]), size, d, read, sign)
            if e == 'OFFSET9': return move((imm, base[1]), size, d, read, sign)
            return move(added(base, widened(f(x, 30, 2) if f(x, 12) and not (V and size == 16) else 4 if f(x, 12) else 0)), size, d, read, sign)
        if e == 'PAIR':
            o2 = f(x, 30, 2); t2 = f(x, 10, 5); read = f(x, 22); mode = f(x, 23, 2); size = 4 << o2 if V else 8 if o2 == 2 else 4; sign = 64 if o2 == 1 and not V else 0; i = sx(f(x, 15, 7), 7) * size
            if o2 == 1 and not V and not read: no('no such pair')
            if read and d == t2: no('a pair into one register')
            if mode in (1, 3) and (n == 18 or not V and n in (d, t2) and n != 31): no('the register that moves')
            if mode == 3: st.set(n, (i, ((1, n),)), 64); i0 = 0
            else: i0 = i if mode != 1 else 0
            b0 = base
            if read and not V and mode in (0, 2): st.set(U, (i0, base[1]), 64); b0, i0 = reg(U), 0
            move((i0, b0[1]), size, d, read, sign); move((i0 + size, b0[1]), size, t2, read, sign)
            return st.set(n, (i, ((1, n),)), 64) if mode == 1 else None
        if e in ('LDXR', 'STXR', 'LSE', 'CAS'):
            if e == 'STXR' and m != 31 and m in (d, n): no('no such stxr')
            st.share(base, size); return st.some(W(d if e in ('LDXR', 'LSE') else m), 1 if e == 'STXR' else (1 << 8 * size) - 1)
        if e == 'LDAR': return st.load(W(d), base, size, z=size)
        if e == 'STLR': return st.store(base, size, R(d), z=size)
        if e in ('MULTIPLE', 'SINGLE'):
            if e == 'MULTIPLE': k = {0: 4, 2: 4, 4: 3, 6: 3, 7: 1, 8: 2, 10: 2}[f(x, 12, 4)]; bytes_ = k * (16 if f(x, 30) else 8)
            else: k = 2 * f(x, 13) + f(x, 21) + 1; q = f(x, 14, 2); bytes_ = k * (1 if q == 0 else 2 if q == 1 else (8 if f(x, 10) else 4) if q == 2 else 1 << f(x, 10, 2))
            if f(x, 22): [vector(d + j) for j in range(k)]
            st.touch(base, bytes_, not f(x, 22))
            if f(x, 23):
                if n == 18: no('the register that moves')
                st.set(n, (bytes_, ((1, n),)) if m == 31 else (0, ((1, n), (1, m))), 64)
            return None
        raise SystemExit('no meaning ' + e)
