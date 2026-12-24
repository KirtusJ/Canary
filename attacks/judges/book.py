"""Reads the attacks. The other judges use it. `book.py FILE` compares every byte with what LLVM makes of the text beside it; with
`write` in front it puts the bytes there. Needs llvm-mc, llvm-nm and llvm-objcopy. A judge from outside: nothing of Canary needs this."""
import re, subprocess, sys, tempfile, os
WIDTH = {'u8': 1, 'u16': 2, 'u32': 4, 'u64': 8, 'i8': 1, 'i16': 2, 'i32': 4, 'i64': 8, 'f32': 4, 'f64': 8}
class Sum:
    """A number and names with factors, such as 4*n + 3"""
    def __init__(s, t):
        s.c, s.t = 0, {}
        for sign, part in re.findall(r'([+-]?)\s*([^+-]+)', t.strip()):
            m = re.fullmatch(r'(?:(\w+)\s*\*\s*)?(\w+)', part.strip()); assert m, t
            k = int(m[1], 0) if m[1] else 1; k = -k if sign == '-' else k
            if m[2][0].isdigit(): s.c += k * int(m[2], 0)
            else: s.t[m[2]] = s.t.get(m[2], 0) + k
    def value(s, env): return s.c + sum(k * env[n] for n, k in s.t.items())
class Condition:
    def __init__(s, t): a, s.op, b = re.fullmatch(r'(.+?)\s*(<=|>=|==|<|>)\s*(.+)', t.strip()).groups(); s.text, s.a, s.b = t.strip(), Sum(a), Sum(b)
    def holds(s, env): a, b = s.a.value(env), s.b.value(env); return {'<': a < b, '<=': a <= b, '>': a > b, '>=': a >= b, '==': a == b}[s.op]
class Input:
    def __init__(s, t):
        s.text = t.strip(); m = re.fullmatch(r'(\w+)(?:\s*:\s*(.+))?', s.text); assert m, t
        s.name, kind = m[1], (m[2] or 'u64').strip(); s.below = s.length = s.mode = None; s.doors = None
        if kind in WIDTH: s.type = kind; return
        m = re.fullmatch(r'doors (.+)', kind)
        if m: s.type, s.doors = 'doors', m[1].split(); return
        m = re.fullmatch(r'(read|write|shared) (\w+)\[(.+?)\](?:\s+below\s+(.+))?', kind); assert m, kind
        s.mode, s.type, s.length, s.below = m[1], m[2], Sum(m[3]), Sum(m[4]) if m[4] else None
class Head:
    def __init__(s, t):
        s.text = t = t.strip(); m = re.match(r'(\w+)\((.*?)\)(?=\s*(?:->|needs|gives|ends|$))', t); assert m, t
        s.name = m[1]; s.inputs = [Input(x) for x in m[2].split(',')] if m[2].strip() else []; rest = t[m.end():]
        m = re.match(r'\s*->\s*(\w+)', rest); s.result = m[1] if m else None; rest = rest[m.end():] if m else rest
        s.ends = bool(re.search(r'\bends\b', rest)); rest = re.sub(r'\bends\b', '', rest)
        m = re.search(r'gives (.*)', rest); s.gives = [Condition(x) for x in m[1].split(',')] if m else []; rest = rest[:m.start()] if m else rest
        m = re.search(r'needs (.*)', rest); s.needs = [Condition(x) for x in m[1].split(',')] if m else []
class Function:
    def __init__(s, head): s.head, s.lines, s.at, s.code = head, [], 0, b''       # lines: (bytes or None, text)
class Attack: open = ''; falls = None
class Case:
    """Inputs, registers set by name, the number of the line, and what is said to happen"""
def values(t):
    out = []
    for x in t.split():
        m = re.fullmatch(r'(-?\w+)\*(\d+)', x); out += [int(m[1], 0)] * int(m[2]) if m else [int(x, 0)]
    return out
def case(t, line):
    c = Case(); left, _, c.want = (' ' + t + ' ').partition(' : '); left = ' ' + left.strip(' :'); c.want = c.want.strip(); c.line = line; c.set, c.place, c.on = {}, {}, ''; c.text = t.strip()
    for name, place, v in re.findall(r'(\w+)(?:@(\d+))?=(\[.*?\]|\S+)', left):
        if name == 'on': c.on = v; continue
        if place: c.place[name] = int(place)
        if v[0] == '[': c.set[name] = [values(p) for p in v[1:-1].split(' then ')]
        elif re.fullmatch(r'nan|-?\d+\.\d+|inf|-inf', v): c.set[name] = float(v)
        else: c.set[name] = int(v, 0)
    return c
def read(path):
    out, a, into = [], None, None
    for number, l in enumerate(open(path), 1):
        l = l.rstrip('\n')
        if not l.strip() or l[0] == '#': continue
        word, _, rest = l.strip().partition(' '); rest = rest.strip()
        if l[0] != ' ':
            if word == 'attack': a = Attack(); out.append(a); a.name, a.rule, a.first, a.doors, a.data, a.tables, a.bad, a.good, a.cases, a.f, a.line = rest, '', None, [], b'', [], None, None, [], None, number; a.head = None
            elif word == 'rule': a.rule = rest
            elif word == 'open': a.open = rest
            elif word == 'falls': a.falls = [[Sum(x) for x in l.split(',')] for l in rest.split('/')]
            elif word == 'fn': a.head = Head(rest); into = Function(a.head); a.first, a.f = (a.f, into) if a.f and a.f.lines and not a.bad else (a.first, into)
            elif word == 'door': a.doors.append(Head(rest))
            elif word == 'data': a.data += bytes.fromhex(rest)
            elif word == 'table': at, what = rest.split(); m = re.fullmatch(r'(\w+)\[(\d+)\]', what); a.tables.append((int(at), WIDTH[m[1]] * int(m[2])))
            elif word in ('bad', 'good'): into = Function(a.head); setattr(a, word, into)
            elif word in ('harm', 'fine'): c = case(rest, number); c.harm = word == 'harm'; a.cases.append(c)
            else: raise SystemExit(f'{path}:{number}: {word}?')
        else:
            m = re.fullmatch(r'\s+((?:[0-9a-f]{2} )*)\s*\|(.*)', l); into.lines.append((bytes.fromhex(m[1]), m[2].strip(), number) if m else (None, l.strip(), number))
    return out
def assemble(machine, functions, data):
    """The functions behind one another, each at a multiple of 16, the data at the next multiple of 64. Gives for each line its bytes."""
    t = ['.intel_syntax noprefix'] if machine == 'x86-64' else ['.arch armv8.2-a+lse+crc+crypto+aes+sha2']; t.append('.text')
    fill = '0xcc'
    for i, f in enumerate(functions):
        t += [f'.p2align 4, {fill}' if machine == 'x86-64' else '.p2alignl 4, 0', f'{f.head.name}:']
        for k, l in enumerate(f.lines): t += [f'L_{i}_{k}:', l[1]]
        t += [f'L_{i}_{len(f.lines)}:']
    t += [f'.p2align 6, {fill}' if machine == 'x86-64' else '.p2alignl 6, 0', 'data:']
    with tempfile.TemporaryDirectory() as d:
        open(d + '/a.s', 'w').write('\n'.join(t) + '\n')
        r = subprocess.run(['llvm-mc', '-filetype=obj', '-triple=' + ('x86_64' if machine == 'x86-64' else 'aarch64') + '-linux-gnu', d + '/a.s', '-o', d + '/a.o'], capture_output=True, text=True)
        if r.returncode: raise SystemExit(r.stderr)
        subprocess.check_call(['llvm-objcopy', '-O', 'binary', '-j', '.text', d + '/a.o', d + '/a.bin']); code = open(d + '/a.bin', 'rb').read()
        at = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.check_output(['llvm-nm', d + '/a.o'], text=True).splitlines()}
        if b'R_' in subprocess.check_output(['llvm-readobj', '-r', d + '/a.o']): raise SystemExit('something is left for a linker: ' + repr([f.lines for f in functions]))
    return [[code[at[f'L_{i}_{k}']:at[f'L_{i}_{k + 1}']] for k in range(len(f.lines))] for i, f in enumerate(functions)], code[:at['data']] + data, [at[f.head.name] for f in functions]
def image(machine, a, which):
    """The bytes of a module, the places of its functions with their ends, and where the data begins"""
    b, places = b'', []
    for f in [x for x in (a.first, getattr(a, which)) if x]:
        pad = -len(b) % 16; b += b'\xcc' * pad if machine == 'x86-64' else bytes(4) * (pad // 4); at = len(b); b += b''.join(l[0] for l in f.lines); places.append((at, len(b), f.head))
    pad = -len(b) % 64; b += b'\xcc' * pad if machine == 'x86-64' else bytes(4) * (pad // 4)
    return b + a.data, places, len(b)
if __name__ == '__main__':
    write = sys.argv[1] == 'write'; path = sys.argv[1 + write]; machine = 'arm64' if 'arm64' in os.path.basename(path) else 'x86-64'; lines = open(path).read().split('\n'); wrong = n = 0
    for a in read(path):
        done = set()
        for which in ('bad', 'good'):
            fs = [x for x in (a.first, getattr(a, which)) if x]; got, code, _ = assemble(machine, fs, a.data)
            for f, bs in zip(fs, got):
                for (have, text, number), b in zip(f.lines, bs):
                    n += 1; new = ' '.join(f'{x:02x}' for x in b) + ' ' if b else ''
                    if write:
                        if number in done: assert lines[number - 1] == f'  {new:<30}| {text}', (a.name, text)
                        lines[number - 1] = f'  {new:<30}| {text}'; done.add(number)
                    elif have != b: wrong += 1; print(f'{path}:{number}: {text}: {b.hex(" ")} and not {have and have.hex(" ")}')
            if not write and image(machine, a, which)[0] != code: wrong += 1; print(a.name, which, 'the layout is different')
    if write: open(path, 'w').write('\n'.join(lines))
    else: print(f'{n} lines of text say what their bytes say' if not wrong else f'{wrong} of {n} lines wrong'); sys.exit(wrong > 0)
