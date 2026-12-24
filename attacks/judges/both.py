#!/usr/bin/env python3
"""Two readings of the rules, the same modules, whole and damaged: do they say the same?
usage: both.py CHECK SECONDS [SEED] [MODULE...]    CHECK is a command that ends with 0 if it accepts the module whose name is added to it.
It takes the modules that my reading makes for the good functions of both books, and those that are named. Needs z3-solver.
A damaged module gets the right SHA-256 again, and the places in its tables are moved with what they point to."""
import collections, hashlib, os, random, shlex, signal, struct, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import book, modules, walk; from rules import Refused
def up(n): return -(-n // 64) * 64
class Parts:
    """A module taken apart. The tables stay as they are, what they point to can grow"""
    def __init__(s, m):
        s.head = m[:8]; s.n = list(struct.unpack('<8I', m[8:40])); D, F, T, L = s.n[:4]; at = 64 + 4 * D + 16 * F + 24 * T + 8 * L
        if at > len(m): raise ValueError
        s.tables = bytearray(m[64:at]); s.bodies = []; s.D, s.F, s.T, s.L = D, F, T, L
        for size in s.n[4:]: at = up(at); s.bodies.append(bytearray(m[at:at + size])); at += size
    def move(s, where, by):
        """The notes became longer or shorter from here on"""
        spots = [4 * i for i in range(s.D)] + [4 * s.D + 16 * i + k for i in range(s.F) for k in (4, 8)] + [4 * s.D + 16 * s.F + 24 * s.T + 8 * i + 4 for i in range(s.L)]
        for p in spots:
            v = struct.unpack_from('<I', s.tables, p)[0]
            if v > where: struct.pack_into('<I', s.tables, p, v + by & 0xffffffff)
    def write(s):
        o = bytearray(s.head + struct.pack('<8I', *s.n[:4], *[len(b) for b in s.bodies]) + bytes(24) + s.tables)
        for b in s.bodies: o += bytes(up(len(o)) - len(o)); o += b
        return bytes(o + hashlib.sha256(o).digest())
def damage(r, m):
    p = Parts(m); how = r.choices(['note', 'code', 'more', 'less', 'swap', 'table', 'head', 'data', 'copy'], [40, 12, 10, 10, 5, 8, 2, 2, 6])[0]
    code, data, notes, names = p.bodies
    def other(v): return r.choice([v + 1, v - 1, v ^ 1 << r.randrange(8), v ^ 128, r.randrange(256), 0, 255, 2, 32, 1]) & 255
    if how == 'note': i = r.randrange(len(notes)); notes[i] = other(notes[i])
    if how == 'code': i = r.randrange(len(code)); code[i] = other(code[i])
    if how == 'more': i = r.randrange(len(notes) + 1); notes[i:i] = bytes([r.choice([0, 1, 2, 255, r.randrange(256)])]); p.move(i, 1)
    if how == 'less': i = r.randrange(len(notes)); del notes[i]; p.move(i, -1)
    if how == 'swap': i = r.randrange(len(notes) - 1); notes[i], notes[i + 1] = notes[i + 1], notes[i]
    if how == 'copy': i = r.randrange(len(notes)); n = r.randrange(1, 8); j = r.randrange(len(notes)); x = notes[i:i + n]; notes[j:j + len(x)] = x
    if how == 'table' and p.tables: i = r.randrange(len(p.tables)); p.tables[i] = other(p.tables[i])
    if how == 'data' and data: i = r.randrange(len(data)); data[i] = other(data[i])
    if how == 'data' and not data: i = r.randrange(len(names)); names[i] = other(names[i])
    b = p.write()
    if how == 'head': b = bytearray(b[:-32]); i = r.randrange(64); b[i] = other(b[i]); b = bytes(b) + hashlib.sha256(bytes(b)).digest()
    return how, b
class Slow(Exception): pass
def slow(*a): raise Slow
signal.signal(signal.SIGALRM, slow)
def mine(m):
    signal.alarm(20)
    try: walk.check(m); return True, ''
    except Refused as e: return False, str(e)
    except Slow: return None, 'after 20 seconds without an answer'
    finally: signal.alarm(0)
def main():
    command = shlex.split(sys.argv[1]); seconds = float(sys.argv[2]); seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1; r = random.Random(seed); whole = []
    for f in sys.argv[4:]: whole.append((os.path.basename(f), open(f, 'rb').read()))
    if 'ONLY' not in os.environ:
        for machine in ('x86-64', 'arm64'):
            for a in book.read(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', machine + '.txt')): whole.append((machine + ' ' + a.name, modules.make(machine, a, 'good')))
    end = time.time() + seconds; said = collections.Counter(); told = 0
    with tempfile.TemporaryDirectory() as d:
        name = os.path.join(d, 'm.canary'); keep = os.environ.get('KEEP')
        def ask(what, m):
            nonlocal told
            open(name, 'wb').write(m); b, why = mine(m)
            try: t = subprocess.run(command + [name], capture_output=True, text=True, timeout=20); a, more, odd = t.returncode == 0, t.stdout + t.stderr, t.returncode not in (0, 1)
            except subprocess.TimeoutExpired: a, more, odd = False, 'after 20 seconds without an answer', True
            said[(what.split(':')[0], a, b)] += 1
            if a != b or odd:
                told += 1; print(f'{what}: the other one {"accepts" if a else "refuses"}, mine {"accepts" if b else "refuses"}. {more.strip()[:110]} | {why}', flush=True)
                if keep: open(os.path.join(keep, f'{seed}-{told}.canary'), 'wb').write(m)
        for n, m in whole: ask('whole: ' + n, m)
        while time.time() < end:
            n, m = r.choice(whole); how = []
            for _ in range(r.choice([1, 1, 1, 2])):
                try: h, m = damage(r, m); how.append(h)
                except (ValueError, struct.error, IndexError): break      # damaged so much already that it cannot be taken apart
            ask('damaged: ' + n + ' ' + ' '.join(how), m)
    n = {k: sum(v for (w, a, b), v in said.items() if w == k) for k in ('whole', 'damaged')}; same = sum(v for (w, a, b), v in said.items() if w == 'damaged' and a and b)
    print(f'{n["whole"]} whole modules and {n["damaged"]} damaged ones, of which both accept {same}. {told} times they do not say the same')
    sys.exit(told > 0)
if __name__ == '__main__': main()
