#!/usr/bin/env python3
"""Tries every attack on my reading of the rules: a good function has to become a module that is accepted, a bad one must not.
usage: modules.py BOOK [NAME...]     with names it says more. Needs z3-solver. See rules.py."""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import book, walk, emulate; from rules import *
MARKS = 3
def example(head):
    r = random.Random(3)
    for _ in range(4000):
        env = {i.name: r.choice([0, 1, 2, 4, 16, 33, 64, 70, 5, 100]) for i in head.inputs if not i.mode and not i.doors}
        if all(c.holds(env) for c in head.needs) and all(i.length.value(env) >= 0 and (i.below is None or i.below.value(env) >= 1) for i in head.inputs if i.mode): return env
    raise SystemExit('no example for ' + head.text)
def make(machine, a, which, log=None):
    """The bytes of a module, or raises Refused"""
    return explain(machine, a, *book.image(machine, a, which), log)[0]
def explain(machine, a, code, places, data_at, log=None):
    """The same for any bytes at these places. Gives the module and its functions."""
    number = {'x86-64': 1, 'arm64': 2}[machine]; data = code[data_at:]; end = places[-1][1]; code = code[:end]
    tables = [(at, n // w, max(int.from_bytes(data[at + k:at + k + w], 'little') for k in range(0, n, w)), w) for at, n, w in getattr(a, 'typed', [(at, n, 1) for at, n in a.tables])]; doors = []
    if a.doors:
        t = []
        for d in a.doors: x = walk.Door(); x.name, x.contract, x.depth, x.marks = d.name, walk.contract(d, example(d)), 256, MARKS; t.append(x)
        doors = [t]
    made, functions = [], []; used = list(range(len(tables)))
    for k, (start, stop, head) in enumerate(places):
        c = walk.contract(head, example(head)); limit = places[k + 1][0] if k + 1 < len(places) else end; f = None
        def one(block=(0, 0), order=None): return walk.make_function(number, code, start, limit, c, made, tables, data_at, doors, used, head.ends and k == len(places) - 1, block, order, log)
        falls = a.falls if a.falls and k == len(places) - 1 and len(walk.jumps(number, code, start, limit, [])) == len(a.falls) else None
        try: f = one(order=falls)
        except Refused as e:
            if e.rule == '5.4' and not a.falls: f = ending(one, e)
            elif 'no block' in e.what or 'bases' in e.what:
                for b in (16, 32, 48, 64):
                    try: f = one((0, b)); break
                    except Refused as e2: e = e2
                if f is None: raise e
            else: raise
        made.append(f[0]); functions.append((start, c, f[1][0], f[1][1], f[1][2]))
    return walk.build(number, 0, doors, code, functions, tables, data, [(h.name, [i.name for i in h.inputs]) for _, _, h in places]), made
def ending(one, e):
    """Tries one number for each link: what a register holds, or how far it is from an input"""
    seen = {}; old = walk.Maker.order_of
    def look(s, place): seen.setdefault(place, set()).update((r[0], n) for r in s.links[place].regs if r[3] is not None and r[1] == 64 and not r[2] for n in [None] + s.numbers)
    walk.Maker.order_of = look
    try: one()
    except Refused: pass
    finally: walk.Maker.order_of = old
    places = sorted(seen)
    for head in places:
        for how in sorted(seen[head], key=str):
            for rest in (True, False):
                try: return one(order={p: how if p == head or not rest and how in seen[p] else (99, None) for p in places})
                except Refused as e2: e = e2
    raise e
def main():
    path = sys.argv[1]; only = sys.argv[2:]; machine = 'arm64' if 'arm64' in os.path.basename(path) else 'x86-64'; wrong = n = size = 0
    for a in book.read(path):
        if only and a.name not in only: continue
        n += 1; said = {}
        for which in ('good', 'bad'):
            try: b = make(machine, a, which, print if only else None); walk.check(b); said[which] = f'accepted, {len(b)} bytes'; size += len(b); ok = True
            except Refused as e: said[which] = f'{e.rule}: {e.what}' + (f' {e.goal!r}' if e.goal else ''); ok = False
            if ok != (which == 'good' or bool(a.open)): wrong += 1; said[which] = '*** ' + said[which]
        if only or '***' in ''.join(said.values()): print(f'{a.name:40} good: {said["good"]:60} bad: {said["bad"]}')
    print(f'{n} attacks, {wrong} not as they should be'); sys.exit(wrong > 0)
if __name__ == '__main__': main()
