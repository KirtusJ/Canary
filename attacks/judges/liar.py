#!/usr/bin/env python3
"""Modules for the bad functions of the books, with a false reason in the one place where there is no true one.
usage: liar.py FOLDER          writes NAME.canary for each bad function that can be explained this way
My maker gives up on a bad function where something cannot be shown. Here it writes "the last fact shows it" there and goes on as if it did.
So every other rule is kept, and a checker has to refuse the module at this very place. If it does not look there, it accepts.
Some rules are not about showing: a flag nobody set, a register nobody kept. Their functions are named at the end."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import book, modules, walk; from rules import Refused, Sum
truth, can = walk.Search.reason, walk.Search.can; lies = []; told = []; quiet = [0]
def reason(s, st, g, why):
    try: return truth(s, st, g, why)
    except Refused as e:
        if e.rule != '1.6' or quiet[0]: raise
        if (why, g) in lies: s.out += b'\0'; told.append((why, g)); return
        e.goal = g; raise
def careful(s, st, g):
    quiet[0] += 1
    try: return can(s, st, g)
    finally: quiet[0] -= 1
def make(machine, a):
    """The module, and what is said falsely in it. Or raises Refused"""
    walk.Search.reason, walk.Search.can = reason, careful; lies.clear()
    try:
        while True:
            told.clear()
            try: return modules.make(machine, a, 'bad'), list(told)
            except Refused as e:
                if e.rule != '1.6' or e.goal is None or len(lies) > 3 or (e.what, e.goal) in lies: raise
                lies.append((e.what, e.goal))
    finally: walk.Search.reason, walk.Search.can = truth, can
def main():
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); here = os.path.dirname(os.path.abspath(__file__)); n = 0; other = []; wrong = 0
    for machine in ('x86-64', 'arm64'):
        for a in book.read(os.path.join(here, '..', machine + '.txt')):
            if a.open: continue
            try: m, said = make(machine, a)
            except IndexError: other.append(f'{machine} {a.name}: a door that is not there, which this program cannot write down'); continue
            except Refused as e: other.append(f'{machine} {a.name}: {e}'); continue
            open(os.path.join(out, f'{machine}-{a.name}.canary'), 'wb').write(m); n += 1
            try: walk.check(m); wrong += 1; print('ACCEPTED by my own reading:', machine, a.name)
            except Refused as e:
                if os.environ.get('SAY'): print(f'{machine} {a.name}: {len(said)} false, {e}')
    print(f'{n} modules with false reasons, {wrong} accepted. The other {len(other)} bad functions break a rule that nothing has to be shown for:'); print('\n'.join(other))
if __name__ == '__main__': main()
