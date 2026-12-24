#!/usr/bin/env python3
"""canary call against a model: random functions from meaning.py, with random values written in every way the command knows.

usage: calls.py HUMBOLDT CANARY SECONDS [SEED]

The model says what the function gives back and what it leaves in its memory. The answer of the command is read here by other code than
its own. Then the tripwire: the tool behind the command is handed memory that a wrong function would have left, and has to notice."""
import os, random, struct, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meaning as M
def ask(*a, **k): return subprocess.run(a, capture_output=True, **k)
def number(r, v): return ('-' if v < 0 else '') + hex(abs(v)) if r.random() < .3 else str(v)
def written(r, l, t):
    """Numbers as text for the command line"""
    o = []; i = 0
    while i < len(l):
        n = 1
        while i + n < len(l) and l[i + n] == l[i]: n += 1
        if t == 'u8' and r.random() < .5:
            k = i
            while k < len(l) and k < i + 9 and (32 <= l[k] < 127 or r.random() < .5): k += 1
            if k > i: o.append('"' + ''.join('\\' + chr(c) if c in (34, 92) else chr(c) if 32 <= c < 127 else r.choice(['\\x%02x', '\\x%02X']) % c for c in l[i:k]) + '"'); i = k; continue
        n = r.randrange(1, n + 1) if r.random() < .5 else n
        o.append(number(r, l[i]) + (f':{number(r, n)}' if n > 1 or r.random() < .1 else '')); i += n
    return ','.join(o)
def read(s):
    """And back"""
    o = []; i = 0
    while i < len(s):
        if s[i] == '"':
            i += 1
            while s[i] != '"':
                i += s[i] == '\\'; o.append(ord(s[i])); i += 1
            i += 1
        else:
            k = i
            while k < len(s) and s[k] != ',': k += 1
            v, _, n = s[i:k].partition(':'); o += [int(v)] * int(n or 1); i = k
        assert i == len(s) or s[i] == ',', s[i:i + 20]
        i += 1
    return o
def functions(canary, r, folder):
    fs = []
    for i in range(r.randrange(1, 5)): fs.append(M.Writer(r, f'f{i}', fs[:], []))
    p = ask(canary, 'make', '-', '-o', f'{folder}/m.canary', input='\n'.join(f.text() for f in fs).encode())
    return fs if p.returncode == 0 else []
def one(canary, r, folder, f):
    size = M.bits(f.cell) // 8; s = r.getrandbits(48); some = r.choice([lambda: r.getrandbits(64), lambda: r.randrange(3), lambda: 0, lambda: r.randrange(256)])
    l = [M.wrap(some(), f.cell) for _ in range(f.n)]; m = M.Memory(s); a = []; w = []
    raw = b''.join((x & (1 << 8 * size) - 1).to_bytes(size, 'little') for x in l); m.write(4096, raw)
    for i in f.inputs:
        if i is None:
            t = written(r, l, f.cell); k = r.random(); a.append((m, 4096))
            if len(t) > 100000 or k < .3: open(f'{folder}/memory', 'wb').write(raw); t = f'{folder}/memory'
            elif not any(l) and k < .6: t = '_'
            elif k < .8 and all(32 < b < 127 for b in raw): t = '=' + raw.decode()
        else: v = M.wrap(r.choice([r.getrandbits(64), r.randrange(20), M.high(i[1]), M.low(i[1])]), i[1]); a.append(v); t = number(r, v)
        w.append(t)
    try: v = f.run(a)
    except M.Undefined: return 0
    p = ask(canary, 'call', f'{folder}/m.canary', f.name, *w); o = p.stdout.decode().split('\n')
    end = [M.get((m, 4096), f.cell, i) for i in range(f.n)]
    if p.returncode or o[0] != str(M.wrap(v, f.result)) or not o[1].startswith('m = ') or read(o[1][4:]) != end or o[2:] != ['']:
        print('WRONG', f.head, [x[:80] for x in w], 'should be', M.wrap(v, f.result), 'and is', p.returncode, p.stdout[:200], p.stderr[:300]); print(f.text()); return -1
    return 1
def tripwire(humboldt, canary, folder):
    text = b'fn f(a: read u8[n], n, b: write u32[2] below 9, c: write u8[4]) -> u64 gives result <= n\n  return 0\n'
    ask(canary, 'make', '-', '-o', f'{folder}/t.canary', input=text); facts = ask(canary, 'check', f'{folder}/t.canary')
    piece = lambda b: struct.pack('<I', len(b)) + b; there = lambda n, b: open(f'{folder}/{n}', 'wb').write(b)
    there('request', b''.join(map(piece, (b'accepted\n0 depth 0 needs 0 marks 0\n', b'f', b'=abc', b'_', b'1,2', b'0:4'))))
    tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../tools/call.txt')
    go = lambda *more: ask(humboldt, 'run', tool, f'{folder}/t.canary', f'{folder}/request', *more)
    first = go(); image = first.stdout[80:]; assert first.returncode == 0 and len(image) % 64 == 0, first
    def after(image, result): there('image', image); there('result', struct.pack('<Q', result)); return go(f'{folder}/image', f'{folder}/result')
    ok = after(image, 3); assert ok.returncode == 0 and ok.stdout == b'3\nb = 1,2\nc = 0:4\n', ok
    a, b, c = (struct.unpack_from('<Q', first.stdout, 8 * i)[0] for i in (0, 2, 3)); mine = set(range(b, b + 8)) | set(range(c, c + 4)); n = 0
    for k in range(len(image)):
        x = bytearray(image); x[k] ^= 128 if k not in mine else 0; r = after(bytes(x), 0)
        if k in mine: continue
        assert r.returncode == 1 and b'HAS A MISTAKE' in r.stderr, (k, r); n += 1
    x = bytearray(image); x[b] = 9; r = after(bytes(x), 0); assert b'HAS A MISTAKE' in r.stderr, r
    r = after(image, 4); assert b'HAS A MISTAKE' in r.stderr, r
    return n + 2
def main():
    humboldt, canary, seconds = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), float(sys.argv[3]); seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    folder = tempfile.mkdtemp(); n = wrong = 0; end = time.time() + seconds
    alarms = tripwire(humboldt, canary, folder)
    while time.time() < end:
        r = random.Random(seed); seed += 1
        for f in functions(canary, r, folder):
            for _ in range(4):
                k = one(canary, r, folder, f); n += k != 0; wrong += k < 0
    print(f'canary call: {n} calls, {wrong} wrong. {alarms} touches of memory or results that are not allowed, all noticed'); sys.exit(wrong > 0 or n < seconds)
if __name__ == '__main__': main()
