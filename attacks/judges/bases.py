"""Honest modules to start lies from: the good functions of the attacks, and random functions in rows from meaning.py. All made by `canary make`,
so that every one of them is accepted before anything is changed. And the checker for many modules at once, tools/many.txt, run by Humboldt."""
import os, random, struct, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import book, command, emulate, links, meaning
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(HERE, '..', '..', 'tools'); RULES = os.path.join(HERE, '..', '..', 'rules')
class Base:
    """code: as it lies in memory, with the data behind it. places: where functions begin and end, and their heads. The last function is the one that is watched"""
    def __init__(s, name, machine, m, heads, tables, doors):
        s.name, s.machine, s.m, s.tables, s.doors = name, machine, m, tables, doors; g = links.Module(m); s.links = g.functions[-1].links
        s.data_at = links.up(len(g.code)); fill = b'\xcc' if machine == 'x86-64' else b'\0'; s.code = g.code + fill * (s.data_at - len(g.code)) + g.data
        at = [f.at for f in g.functions] + [len(g.code)]; s.places = [(at[i], at[i + 1], h) for i, h in enumerate(heads)]; s.start, s.end = s.places[-1][:2]; s.length = len(g.code)
        s.head = heads[-1]; s.head.ends = True; s.frame = 1 + (6 if machine == 'x86-64' else 12) + len(s.head.inputs); s.people = []; s.seen = set()
        r = 64 + 4 * len(g.doors); d, f, t, l, cl, dl, nl, _ = struct.unpack_from('<8I', m, 8); s.link_at = [r + 16 * f + 24 * t + 8 * i for i in range(l)]; s.at = links.up(r + 16 * f + 24 * t + 8 * l)
        notes = links.up(links.up(s.at + cl) + dl); s.claims = (notes + struct.unpack_from('<I', m, r + 8)[0], notes + nl)
def attacks(canary, machine):
    out = []
    for a in book.read(os.path.join(HERE, '..', machine + '.txt')):
        if a.open: continue
        m, _ = command.make(canary, machine, command.text(machine, a, 'good'))
        if m is None: continue
        b = Base(a.name, machine, m, [x.head for x in (a.first, a.good) if x], a.tables, a.doors); code, places, at = book.image(machine, a, 'good'); assert b.code[:len(code)] == code, a.name; out.append(b)
    return out
def rows(canary, machine, r, count):
    out = []
    while len(out) < count:
        q = random.Random(r.getrandbits(32)); fs = []
        for i in range(q.choice([1, 1, 2])): fs.append(meaning.Writer(q, f'f{i}', fs[:], []))
        text = '\n'.join(f.text() for f in fs); m, _ = command.make(canary, machine, text)
        if m is None: continue
        b = Base(f'rows {len(out)}', machine, m, [book.Head(f.head[3:].replace('keep ', '')) for f in fs], [], [])
        if b.links or q.random() < .2: b.text = text; out.append(b)
    return out
def compiled(canary, machine):
    """What a compiler made of Rust: tests/compiled. Only those that the scout explains quickly"""
    out = []
    for n in ('canary_pulse', 'hold_watch', 'init_voyage', 'splendida_lens', 'forge_sp01', 'fill_map') if machine == 'x86-64' else ():
        text = open(os.path.join(HERE, '..', '..', 'tests', 'compiled', f'fram_{n}.txt')).read(); m, said = command.make(canary, machine, text)
        if m is None: sys.exit(f'fram_{n} is not accepted: {said}')
        b = Base(n, machine, m, [book.Head(next(l for l in text.split('\n') if l.startswith('fn '))[3:])], [], []); b.text = text; out.append(b)
    return out
class Checker:
    def __init__(s, humboldt):
        s.humboldt = humboldt; s.where = tempfile.mkdtemp(); s.hb = os.path.join(s.where, 'many.hb'); s.table = os.path.join(s.where, 'table'); s.file = os.path.join(s.where, 'modules')
        subprocess.run([humboldt, 'make', os.path.join(TOOLS, 'many.txt'), s.hb], check=True, capture_output=True)
        subprocess.run([humboldt, 'run', os.path.join(TOOLS, 'table.txt'), os.path.join(RULES, 'x86-64.txt'), os.path.join(RULES, 'arm64.txt'), '--output', s.table], check=True, capture_output=True)
    def ask(s, ms):
        """For each module 0 if it is refused, otherwise 1 and the marks of its last function times 2"""
        open(s.file, 'wb').write(struct.pack('<I', len(ms)) + b''.join(struct.pack('<I', len(m)) + m for m in ms))
        r = subprocess.run([s.humboldt, 'run', s.hb, s.table, s.file, '--steps', '1000000000000', '--memory', '1000000000'], capture_output=True)
        if len(r.stdout) != len(ms): sys.exit(f'the checker stopped, and it must never do that: {r.stderr[:300]!r}, see {s.file}')
        return r.stdout
def ready(arguments, usage):
    if len(arguments) < 5: sys.exit(usage)
    humboldt, canary, machine, seconds = arguments[1:5]; seed = int(arguments[5]) if len(arguments) > 5 else 1; r = random.Random(seed)
    B = attacks(canary, machine) + compiled(canary, machine) + rows(canary, machine, r, 80)
    if machine == 'arm64': emulate.UNDECIDED.update(emulate.undecided([b.code for b in B]))
    return Checker(humboldt), B, machine, float(seconds), r, seed
