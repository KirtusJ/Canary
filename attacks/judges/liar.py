#!/usr/bin/env python3
"""Modules for the bad functions of the books, with a false reason in the one place where there is no true one.
usage: liar.py FOLDER [x86-64|arm64]          writes NAME.canary for each bad function that can be explained this way
My maker gives up on a bad function where something cannot be shown. Here it writes "the last fact shows it" there and goes on as if it did.
So every other rule is kept, and a checker has to refuse the module at this very place. If it does not look there, it accepts.
Some rules are not about showing: a register that is not given back, a jump to nowhere. There it closes one eye, and only once: the module
is what somebody would write who does not know this rule. An instruction that is on no list is passed over like one that does nothing.
For a few functions none of this works. They are named at the end.
Then it takes the good functions and says something false at each of their links, or about their result: a sum one larger, a range too
narrow, a fact that is none."""
import copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import book, both, modules, processors, rules, walk; from rules import Refused, Sum
truth, can, precise = walk.Search.reason, walk.Search.can, walk.Search.exact; begin_ = walk.Search.__init__; lies = []; told = []; quiet = [0]; forced = [0]
def reason(s, st, g, why):
    try: return truth(s, st, g, why)
    except Refused as e:
        if e.rule != '1.6' or quiet[0]: raise
        if forced[0] or (why, g) in lies or ('1.6', why) in lies: s.out += b'\0'; told.append((why, g)); return
        e.goal = g; raise
def exact(s, st, x, w, lo, hi, sure=0):
    """As in walk.py. But where that finds that a sum may go around, this one can say that it does not"""
    before, k = st.keep(), len(s.out); r = precise(s, st, x, w, lo, hi)
    if s.out[k] or not over(s, sure): return r
    st.back(before); s.out[k:] = b'\1'; forced[0] = 1
    try: return st.exact_by(x, w, lo, hi, 1, None)
    finally: forced[0] = 0
def blind(old):
    def refuse(rule, what='', *a):
        if (rule, what) in lies and not quiet[0]: told.append((rule, what)); return None
        return old(rule, what, *a)
    return refuse
EYES = [(m, getattr(m, 'refuse')) for m in (rules, processors, walk) if hasattr(m, 'refuse')]
def careful(s, st, g):
    quiet[0] += 1
    try: return can(s, st, g)
    finally: quiet[0] -= 1
def make(machine, a):
    """The module, and what is said falsely in it. Or raises Refused"""
    code, places, data_at = book.image(machine, a, 'bad')
    try: return with_lies(machine, a, code, places, data_at)
    except Refused as e:
        if e.rule != '6': raise
        why = e
    # the instruction that is on no list: does the rest hold if it does nothing?
    at = places[-1][0]
    for bs, text, _ in a.bad.lines:
        n = len(bs)
        if n:
            idle = code[:at] + (b'\x90' * n if machine == 'x86-64' else b'\x1f\x20\x03\xd5' * (n // 4)) + code[at + n:]
            try: m, said = with_lies(machine, a, idle, places, data_at)
            except Refused: m = None
            if m:
                p = both.Parts(m); p.bodies[0][at:at + n] = bs; return p.write(), said + [('6', text)]
        at += n
    raise why
def with_lies(machine, a, code, places, data_at, sure=0):
    def begin(s): begin_(s); count[0] = 0
    walk.Search.reason, walk.Search.can = reason, lambda s, st, g: careful(s, st, g) or over(s, sure); walk.Search.exact = lambda *x: exact(*x, sure); walk.Search.__init__ = begin; lies.clear()
    for m, old in EYES: m.refuse = blind(old)
    try:
        while True:
            told.clear()
            try: return modules.explain(machine, a, code, places, data_at)[0], list(told)
            except Refused as e:
                new = (e.what, e.goal) if e.rule == '1.6' and getattr(e, 'goal', None) is not None else (e.rule, e.what)
                if len(lies) > 3 or new in lies: raise
                lies.append(new)
            except (IndexError, TypeError, AttributeError, KeyError, ValueError): raise Refused('making', f'cannot go on after {lies}')
    finally:
        walk.Search.reason, walk.Search.can, walk.Search.exact, walk.Search.__init__ = truth, can, precise, begin_
        for m, old in EYES: m.refuse = old
def untrue(l, F):
    """Copies of a link with one false claim in each"""
    def put(f): n = copy.deepcopy(l); f(n); return n
    for i, (g, w, c, v) in enumerate(l.regs):
        if v is None: continue
        yield 'a register one larger', put(lambda n: n.regs.__setitem__(i, (g, w, c, v.add(1))))
        if v.t: yield 'a register that is 0', put(lambda n: n.regs.__setitem__(i, (g, w, c, Sum(0))))
        if w < 64 and not c: yield 'a register that is clear', put(lambda n: n.regs.__setitem__(i, (g, w, True, v)))
        if w == 64: yield 'the lowest half, and clear', put(lambda n: n.regs.__setitem__(i, (g, 32, True, v)))
    for i, (d, size, w, c, v) in enumerate(l.stack): yield 'a value on the stack one larger', put(lambda n: n.stack.__setitem__(i, (d, size, w, c, v.add(1))))
    for i, (lo, hi) in enumerate(l.names):
        yield 'a name that is not that large', put(lambda n: n.names.__setitem__(i, (lo, lo + (hi - lo) // 4096))); yield 'a name that is not that small', put(lambda n: n.names.__setitem__(i, (lo + (hi - lo) // 4096 + 1, hi)))
        yield 'a fact about a name', put(lambda n: n.facts.append(Sum(-lo - 5, ((F + i, 1),))))
    for i, f in enumerate(l.facts): yield 'a fact one stronger', put(lambda n: n.facts.__setitem__(i, f.add(-1)))
    for i, o in enumerate(l.order):
        yield 'an order one larger', put(lambda n: n.order.__setitem__(i, o.add(1))); yield 'an order below 0', put(lambda n: n.order.__setitem__(i, o.add(-1 << 20)))
        for n, _ in o.t: yield 'an order that grows', put(lambda m: m.order.__setitem__(i, Sum(1 << 62, ((n, -1),))))
def lying_links(machine, a):
    """For a good function: (what is false, the module)"""
    calls = []; built = []; make_, build_ = walk.make_function, walk.build
    def make2(*x, **k): r = make_(*x, **k); calls.append((x, k, r)); return r
    def build2(*x): built.append(x); return build_(*x)
    walk.make_function, walk.build = make2, build2
    try: modules.make(machine, a, 'good')
    finally: walk.make_function, walk.build = make_, build_
    head = list(built[-1]); functions = head[4]; done = {}
    for x, k, r in calls: done[(x[2], bytes(r[1][2]))] = (x, r)
    def again(contracts={}, links={}, sure=0):
        """The same module with other contracts and links. sure: the place, counted from 1, where something false is taken for shown. None if nothing is false"""
        lies.clear(); walk.Search.reason, walk.Search.can = reason, lambda s, st, g: careful(s, st, g) or over(s, sure); walk.Search.exact = lambda *x: exact(*x, sure)
        for m, old in EYES: m.refuse = blind(old)
        try:
            while True:
                told.clear(); made = []; new = []; count[0] = 0
                try:
                    for i, (place, contract, claims, l, answers) in enumerate(functions):
                        x, r = done[(place, bytes(answers))]; contract = contracts.get(i, contract); l = {**l, **links.get(i, {})}; ans = walk.Search()
                        w = walk.Maker(x[0], x[1], x[2], x[3], contract, made, x[6], x[7], x[8], claims, l, ans); w.targets, w.loose, w.was, w.orders_at = set(l), set(), {}, {}
                        first = 1 + len(walk.KEPT[x[0]]); w.numbers = ans.numbers = [first + n for n in contract.numbers()]
                        made.append(w.go()); new.append((place, contract, claims, l, bytes(ans.out)))
                except Refused as e:
                    why = (e.what, e.goal) if e.rule == '1.6' and getattr(e, 'goal', None) is not None else (e.rule, e.what)
                    if len(lies) > 7 or why in lies or quiet[0]: return None
                    lies.append(why); continue
                except (IndexError, TypeError, AttributeError, KeyError, ValueError): return None
                h = list(head); h[4] = new; m = build_(*h)
                if not told: return None
                try: walk.check(m)
                except Refused as e: return None if e.rule in ('2.3', '2.4', '2.5') else m
                return m
        finally:
            walk.Search.reason, walk.Search.can, walk.Search.exact = truth, can, precise
            for m, old in EYES: m.refuse = old
    for i, (place, contract, claims, links, answers) in enumerate(functions):
        F = 1 + len(walk.KEPT[head[0]]) + len(contract.inputs) + len(claims[1])
        for p, l in sorted(links.items()):
            for what, n in untrue(l, F): m = again({}, {i: {p: n}}); m and (yield f'{what} at {p:#x}', m)
        for what, c in other(contract): m = again({i: c}); m and (yield what, m)
    for k in range(1, 40):
        m = again(sure=k); m and (yield f'taken for shown, place {k}', m)
        if count[0] < k: break
count = [0]
def over(s, sure):
    if quiet[0]: return False
    count[0] += 1; return count[0] == sure
def other(contract):
    """Contracts that say something else"""
    def put(f): c = copy.deepcopy(contract); f(c); return c
    k = len(contract.inputs)
    if 1 <= contract.result <= 8: yield 'a result below 0', put(lambda c: setattr(c, 'gives', [*c.gives, Sum(-1, ((k, -1),))]))
    for i, x in enumerate(contract.inputs):
        def at(*new): return put(lambda c: c.inputs.__setitem__(i, new))
        if 16 <= x[0] <= 18:
            for d in (1, -1, 100): yield f'memory {i} with a length {d} larger', at(x[0], x[1], x[2].add(d), x[3])
            if x[0] < 18: yield f'memory {i} lent in another way', at(33 - x[0], *x[1:])
            if x[3] is None and x[1] < 5 and x[0] < 18: yield f'a promise about memory {i}', at(*x[:3], Sum(7))
            if x[3] is not None:
                yield f'no promise about memory {i}', at(*x[:3], None)
                for d in (1, -1): yield f'a promise about memory {i} {d} larger', at(*x[:3], x[3].add(d))
        elif x[0] <= 8: yield f'a need that input {i} is small', put(lambda c: c.needs.append(Sum(1000, ((i, -1),))))
def bolder(machine, a):
    """The same bad function, and something else that is false is taken for shown"""
    code, places, data_at = book.image(machine, a, 'bad')
    for k in range(1, 9):
        try: m, said = with_lies(machine, a, code, places, data_at, k)
        except Refused: m = None
        if count[0] < k: break
        if m:
            try: walk.check(m)
            except Refused as e:
                if e.rule not in ('2.3', '2.4', '2.5'): yield f'taken for shown in the bad one, place {k}', m
def main():
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); here = os.path.dirname(os.path.abspath(__file__)); n = 0; other = []; wrong = 0
    for machine in sys.argv[2:] or ('x86-64', 'arm64'):
        for a in book.read(os.path.join(here, '..', machine + '.txt')):
            if a.open: continue
            try: m, said = make(machine, a)
            except Refused as e: other.append(f'{machine} {a.name}: {e}'); continue
            open(os.path.join(out, f'{machine}-{a.name}.canary'), 'wb').write(m); n += 1
            try: walk.check(m); wrong += 1; print('ACCEPTED by my own reading:', machine, a.name)
            except Refused as e:
                if os.environ.get('SAY'): print(f'{machine} {a.name}: {len(said)} false, {e}')
    k = 0
    for machine in sys.argv[2:] or ('x86-64', 'arm64'):
        for a in book.read(os.path.join(here, '..', machine + '.txt')):
            for j, (what, m) in enumerate([*lying_links(machine, a), *bolder(machine, a)]):
                k += 1; open(os.path.join(out, f'{machine}-{a.name}-{j}.canary'), 'wb').write(m)
                try: walk.check(m); wrong += 1; print('ACCEPTED by my own reading:', machine, a.name, what, j)
                except Refused: pass
    print(f'{n} modules that break one rule and {k} that say something false, {wrong} accepted. {len(other)} bad functions cannot be written down this way:'); print('\n'.join(other))
if __name__ == '__main__': main()
