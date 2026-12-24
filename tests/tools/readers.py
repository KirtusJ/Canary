#!/usr/bin/env python3
"""Compare Canary's reader of x86-64 instructions with Capstone: length, memory touched, registers written, CPU features.
usage: readers.py NUMBER [SEED]    needs: pip install capstone, cargo build --release --examples"""
import random, re, subprocess, sys, collections
import capstone as C, capstone.x86 as X
md = C.Cs(C.CS_ARCH_X86, C.CS_MODE_64); md.detail = True
G64 = 'rax rcx rdx rbx rsp rbp rsi rdi r8 r9 r10 r11 r12 r13 r14 r15'.split()
NUM = {n: i for i, n in enumerate(G64)}
for i, l in enumerate('a c d b'.split()): NUM.update({f'e{l}x': i, f'{l}x': i, f'{l}l': i, f'{l}h': i})
for i, n in enumerate('sp bp si di'.split()): NUM.update({'e' + n: i + 4, n: i + 4, n + 'l': i + 4})
for i in range(8, 16): NUM.update({f'r{i}d': i, f'r{i}w': i, f'r{i}b': i})
R = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
def sample():
    b = []
    k = R.random()
    if k < .45:
        for p, q in ((0x66, .15), (0xf2, .1), (0xf3, .1), (0xf0, .04), (0x2e, .01)):
            if R.random() < q: b.append(p)
        if R.random() < .5: b.append(0x40 + R.randrange(16))
        if R.random() < .5:
            b.append(0x0f)
            if R.random() < .3: b.append(R.choice([0x38, 0x3a]))
        b.append(R.randrange(256))
    elif k < .7: b += [0xc5, R.randrange(256), R.randrange(256)]
    else: b += [0xc4, R.randrange(8) << 5 | R.randrange(1, 4), R.randrange(256) & (0xff if R.random() < .5 else 0x87) | (0 if R.random() < .5 else 0x78), R.randrange(256)]
    m = R.randrange(256)
    b.append(m)
    return bytes(b + [R.randrange(256) if R.random() < .5 else R.choice([0, 1, 4, 0x80, 0xff]) for _ in range(15)])[:15]
def expect(b):
    i = next(md.disasm(b, 0, 1), None)
    if i is None: return None
    w = set()
    for r in i.regs_access()[1]:
        n = i.reg_name(r)
        if n in NUM: w.add(NUM[n])
    mem = []
    for o in i.operands:
        if o.type == X.X86_OP_MEM: mem.append((i.reg_name(o.mem.base), i.reg_name(o.mem.index), o.mem.scale, o.mem.disp, o.size, o.access, i.reg_name(o.mem.segment) if o.mem.segment else None))
    return i, w, mem
LIN = r'Lin \{ c: (-?\d+), t: \[\((\d+), (-?\d+)\), \((\d+), (-?\d+)\)\], here: (\w+) \}'
def ours(line):
    n, ops = line.split(' ', 1)
    w, mem = set(), []
    for o in re.finditer(r'(\w+)(?:\((.*?)\)(?=, [A-Z]|\]$)| \{ (at: .*?align: \d+) \}|(?=[,\]]))', ops.strip()[1:]):
        name, a = o[1], o[2] or o[3] or ''
        if name in ('Set', 'Any', 'Split', 'Load', 'Sign', 'Bits', 'Times', 'Find', 'Top', 'Pick', 'Divide'):
            for x in re.findall(r'^\d+', a) + (re.findall(r'^\d+, (\d+)', a) if name == 'Divide' else []): w.add(int(x))
        if name in ('Load', 'Store', 'Touch', 'Atomic', 'Span'):
            l = re.search(LIN, a); rest = a[l.end():]
            size = int(re.search(r'\d+', rest)[0]) if name in ('Load', 'Store', 'Atomic', 'Touch') else 0
            wr = {'Load': 'r', 'Store': 'w', 'Atomic': 'rw'}.get(name) or ('w' if 'true' in rest else 'r')
            mem.append((tuple(int(x) for x in l.groups()[:5]), l[6], size, wr))
    return int(n), {x for x in w if x < 32}, mem
def addr(m, end):
    d = collections.Counter()
    c = m[3]
    here = m[0] == 'rip'
    if m[0] and not here: d[NUM[m[0]]] += 1
    if m[1] and m[1] not in ('riz', 'eiz'): d[NUM[m[1]]] += m[2]
    return d, c + (end if here else 0), here
N = int(sys.argv[1]); samples = [sample() for _ in range(N)]
out = subprocess.run(['target/release/examples/ops'], input='\n'.join(s.hex() for s in samples) + '\n', capture_output=True, text=True).stdout.split('\n')
strange = []; st = collections.Counter(); shown = collections.Counter(); names = collections.Counter()
def bad(kind, b, i, l):
    st['BAD ' + kind] += 1
    key = kind + (i.mnemonic if i else '?')
    shown[key] += 1
    if shown[key] == 1 and len(shown) < 60: print(kind, b.hex(), i and f'{i.mnemonic} {i.op_str} [{i.size}]', l[:260])
for b, l in zip(samples, out):
    e = expect(b)
    if l == '-': st['refused'] += 1; st['refused, though an instruction'] += e is not None; continue
    if e is None: st['accepted, unknown to Capstone'] += 1; strange.append((b, l)); continue
    i, w, mem = e; n, ow, om = ours(l); st['accepted'] += 1; names[i.mnemonic] += 1
    if n != i.size: bad('length', b, i, l); continue
    # Capstone says cdq, cqo and test write rax, and that shifts by a multiple of 32 or 64 write. The manual says otherwise.
    if i.mnemonic in ('cdq', 'cqo', 'test'): w -= {0}
    k = re.search(r', (0x[0-9a-f]+|\d+)$', i.op_str)
    if i.mnemonic in ('shl', 'shr', 'sar', 'rol', 'ror') and k and int(k[1], 0) & (63 if b[i.size - 3 - (0)] >= 0x48 and re.match(r'r\w+,|r\d+,|qword', i.op_str) and not re.match(r'r\d+[dwb],', i.op_str) else 31) == 0: w = w & ow
    # partial writes and multiplications: ours may forget more, never less
    if not w <= ow and not (w - ow <= {4} and i.mnemonic in ('push', 'pop', 'call', 'ret', 'leave')) and not (i.mnemonic in ('nop', 'pause', 'repz ret')) and not (i.mnemonic == 'xchg' and w - ow and len(set(NUM.get(x) for x in re.findall(r'\w+', i.op_str))) == 1): bad('register not known as written', b, i, l)
    if ow - w and not (i.mnemonic == 'push' and ow - w == {4}): st['forgets more'] += 1
    if i.mnemonic in ('nop', 'lea'):
        if om: bad('memory', b, i, l)
        continue
    if i.mnemonic in ('push', 'pop', 'leave', 'call', 'ret'): continue
    if len({(a, h) for a, h, _, _ in om}) != len(mem): bad('memory count', b, i, l); continue
    for m in mem:
        if i.mnemonic.startswith('rep'): break
        d, c, here = addr(m, i.size)
        ok = False
        for a, h, size, wr in om:
            od = collections.Counter({}); od[a[1]] += a[2]; od[a[3]] += a[4]
            od = {k: v for k, v in od.items() if v}
            if od == {k: v for k, v in d.items() if v} and a[0] == c and (h == 'true') == here:
                ok = True
                # Capstone's idea of size and direction is sometimes wrong for vectors; differences are listed
                # The manual: comisd, ucomisd and their kind read as much as they compare.
                if size < m[4] and not re.match('v?u?comis', i.mnemonic): bad('size too small', b, i, l)
                elif size > m[4]: st['size larger'] += 1
        if not ok: bad('address', b, i, l)
        writes = any('w' in x[3] for x in om)
        if m[5] & C.CS_AC_WRITE and not writes: bad('write not known', b, i, l)
# What Capstone does not know, LLVM has to know, with the same length.
t = ''.join(' '.join('0x%02x' % x for x in b[:int(l.split(' ')[0])]) + '\n' for b, l in strange)
e = subprocess.run(['llvm-mc', '-disassemble', '-triple=x86_64'], input=t, capture_output=True, text=True).stderr
unknown = {int(x) for x in re.findall(r'^<stdin>:(\d+):', e, re.M)}
for k, (b, l) in enumerate(strange):
    if k + 1 in unknown: bad('unknown to LLVM too', b, None, l)
print(dict(st)); print(len(names), 'different instructions')
sys.exit(any(k.startswith('BAD') for k in st))
