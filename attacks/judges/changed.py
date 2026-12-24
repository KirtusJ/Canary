#!/usr/bin/env python3
"""Changes the machine code of the attacks at random, lets my reading of the rules explain it anew, and runs what is accepted in the emulator of emulate.py.
Whatever does harm there has been accepted by rules that are not true.
usage: changed.py BOOK [SECONDS] [SEED]"""
import os, random, sys, time, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import book, emulate, modules, walk, processors, truth; from rules import *
def change(r, machine, code, start, end, cpu):
    b = bytearray(code); k = r.randrange(6)
    if machine == 'arm64':
        at = start + 4 * r.randrange((end - start) // 4); w = int.from_bytes(b[at:at + 4], 'little')
        if k == 0: w ^= 1 << r.randrange(32)
        elif k == 1: w = int.from_bytes(cpu.some(r, None)[0], 'little')
        elif k == 2: o = start + 4 * r.randrange((end - start) // 4); w = int.from_bytes(b[o:o + 4], 'little')
        elif k == 3: w = 0xd503201f
        elif k == 4: f = r.choice([0, 5, 16]); w = w & ~(31 << f) | r.choice([0, 1, 2, 3, 4, 31]) << f
        else: w ^= r.choice([1 << 10, 1 << 12, 1 << 31, 1 << 30, 1 << 29, 1, 1 << 5])
        b[at:at + 4] = w.to_bytes(4, 'little'); return bytes(b)
    at = r.randrange(start, end)
    if k == 0: b[at] ^= 1 << r.randrange(8)
    elif k == 1: b[at] = r.choice([0, 1, 0xff, 0x7f, 0x80, 0x90, r.randrange(256)])
    elif k == 2: b[at] = (b[at] + r.choice([-1, 1, 2, -2, 8])) % 256
    else:
        # one instruction for another of the same length, filled up with idle bytes
        places = []; o = start; fake = processors.X86(bytes(b))
        class Quiet:
            f = 0; sp = 99; reg = [upto(0)] * 35
            def __getattr__(s, n): return lambda *a, **k: ('sum', Sum(0), 64) if n == 'read' else ('upto', 0) if n == 'get' else None
        old = processors.data_place; processors.data_place = lambda *a: (0, ())
        try:
            while o < end:
                try: n = fake.do(Quiet(), o, end, [], 0)[0]
                except Refused: break
                places.append((o, n)); o += n
        finally: processors.data_place = old
        if not places: return bytes(b)
        o, n = r.choice(places)
        if k == 3: b[o:o + n] = b'\x90' * n
        elif k == 4: q = r.choice([p for p in places if p[1] <= n]); b[o:o + n] = b[q[0]:q[0] + q[1]] + b'\x90' * (n - q[1])
        else:
            x = cpu.some(r, None)
            if x:
                try: size = cpu.step(State(1, truth.Quick()), x[0])[0] if False else processors.X86(x[0]).do(Quiet(), 0, len(x[0]), [], 0)[0]
                except Refused: return bytes(b)
                if size <= n: b[o:o + n] = x[0][:size] + b'\x90' * (n - size)
    return bytes(b)
def main():
    path = sys.argv[1]; seconds = int(sys.argv[2]) if len(sys.argv) > 2 else 60; r = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1); machine = 'arm64' if 'arm64' in path else 'x86-64'; cpu = truth.Unicorn() if machine == 'arm64' else truth.Native()
    walk.Search.linear = lambda s, st, g: None
    attacks = [a for a in book.read(path) if not a.open]; start = time.time(); n = same = taken = runs = bad = endless = 0; why = collections.Counter(); hits = collections.Counter()
    if machine == 'arm64': pass
    while time.time() - start < seconds:
        a = r.choice(attacks); which = r.choice(['good', 'good', 'bad']); code, places, data_at = book.image(machine, a, which); x = code
        for _ in range(r.choice([1, 1, 1, 2, 3])): x = change(r, machine, x, places[-1][0], places[-1][1], cpu)
        if x == code: same += 1; continue
        if machine == 'arm64' and any(int.from_bytes(x[i:i + 4], 'little') & 0x7fa00000 == 0x13800000 for i in range(0, len(x) - 3, 4)): continue        # extr: known to allow words that do not exist
        n += 1
        try: file, made = modules.explain(machine, a, x, places, data_at); walk.check(file)
        except Refused as e: why[e.rule] += 1; continue
        except RecursionError: continue
        taken += 1; hits[a.name] += 1; head = places[-1][2]
        if machine == 'arm64': emulate.UNDECIDED.update(emulate.undecided([x]))
        for _ in range(25):
            env = emulate.some(r, head)
            if env is None: break
            runs += 1; q = emulate.Run(machine, x, places, data_at, a.tables, a.doors, emulate.number(head, env), {'flush': r.getrandbits(1)}, r.getrandbits(32), limit=20000)
            if q.harm and q.harm != 'in pieces' and not (q.harm == 'does not end' and not made[-1].ends) or q.endless and made[-1].ends and head.ends:
                bad += 1; print(f'{a.name}, {which}: {q.harm}, endless {q.endless}, with {env}\n  was {code[places[-1][0]:places[-1][1]].hex()}\n  is  {x[places[-1][0]:places[-1][1]].hex()}'); sys.stdout.flush(); break
    print(f'{n} changed functions, {taken} accepted, {runs} runs, {bad} of them did harm'); print('refused by', dict(why.most_common())); sys.exit(bad > 0)
if __name__ == '__main__': main()
