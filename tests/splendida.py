#!/usr/bin/env python3
"""A second opinion on Canary's reasons, from Splendida (https://github.com/KirtusJ/Splendida). Every reason in the modules is written as a
claim about whole numbers, with its proof, and Splendida's own rules for inequalities judge it. The two programs share no code, and
Splendida's was written by another model. This is about the arithmetic only: whether the claim is the right one to ask is Canary's part.
usage: splendida.py REASONS SPLENDIDA MODULE...     REASONS: target/release/examples/reasons, SPLENDIDA: splendida-order    needs z3-solver"""
import collections, json, random, struct, subprocess, sys
import z3
reasons, splendida, modules = sys.argv[1], sys.argv[2], sys.argv[3:]
plus = lambda a, b, k=1: {x: v for x in {**a, **b} if (v := a.get(x, 0) + k * b.get(x, 0)) or x == 0}
def poly(s): return {0: s[0], **{-1 - x: k for x, k in s[1:]}}          # 0 is the number, -1-x the name x
def words(p, names): return ' '.join([str(p.get(0, 0))] + [f'{k} {names[x]} * +' for x, k in sorted(p.items()) if x and k])
def claim(r):
    """Premises that are not negative, and a goal that is above 0: g is not negative exactly if g + 1 is above 0."""
    facts = [(k, poly(f)) for k, f in r['facts'] if k]; g = poly(r['goal']); one = {0: 1}
    if len(g) == 1:
        # The facts exclude each other. So the last one is below 0 if the others hold.
        k, f = facts.pop(); goal, times = {x: -v for x, v in f.items()}, k
    else: goal, times = plus(g, one), r['times']
    rest = {x: v * times for x, v in goal.items()}
    for k, f in facts: rest = plus(rest, f, -k)
    assert not any(v for x, v in rest.items() if x), 'names are left over'
    return facts, goal, times, rest[0]
def point(facts, names):
    """Splendida wants to see numbers for which the premises hold, so that the claim is not empty."""
    s = z3.Solver(); s.set('timeout', 5000); v = {x: z3.Int(n) for x, n in names.items()}
    for _, f in facts: s.add(z3.Sum([z3.IntVal(f.get(0, 0))] + [k * v[x] for x, k in f.items() if x]) >= 0)
    c = s.check()
    if c != z3.sat: return str(c)
    m = s.model(); return [m.eval(v[x], model_completion=True).as_long() for x in names]
def document(facts, goal, times, rest, names, at):
    statement = '\n'.join(['SPO1 Z ' + ' '.join(names.values())] + ['ge ' + words(f, names) for _, f in facts] + ['goal gt ' + words(goal, names)]) + '\n'
    return statement.encode(), ('SPE1\n' + statement + 'at ' + ' '.join(map(str, at)) + f'\nscale {times}\nterm {rest}\n' + ''.join(f'term {k} {i}\n' for i, (k, _) in enumerate(facts))).encode()
def judge(jobs):
    out = []
    for i in range(0, len(jobs), 16384):
        part = jobs[i:i + 16384]
        packet = b'SPB1' + struct.pack('<I', len(part)) + b''.join(struct.pack('<II', len(s), len(e)) + s + e for s, e in part)
        p = subprocess.run([splendida, 'batch', '2'], input=packet, capture_output=True)
        rows = [l.split() for l in p.stdout.decode().splitlines() if l[:1].isdigit()]
        assert len(rows) == len(part) and [int(r[0]) for r in rows] == list(range(len(part))), (p.returncode, p.stderr[:300], len(rows), len(part))
        out += [r[1] == 'PROVED' for r in rows]
    return out
R = random.Random(1); bad = 0; total = {'confirmed': set(), 'refused': set(), 'left out': set()}
for m in modules:
    all_ = [json.loads(l) for l in subprocess.check_output([reasons, m]).splitlines()]
    seen = collections.Counter(json.dumps([r['goal'], r['times'], r['facts']]) for r in all_)
    jobs, broken, skipped, asked = [], [], collections.Counter(), []
    for t in seen:
        r = dict(zip(('goal', 'times', 'facts'), json.loads(t))); facts, goal, times, rest = claim(r)
        names = {x: 'abcdefghijklmnopqrstuvwxyz'[i] for i, x in enumerate(sorted({x for p in [goal] + [f for _, f in facts] for x in p if x}))}
        if not names or len(names) > 8 or len(facts) > 8: skipped['too large for Splendida'] += 1; total['left out'].add(t); continue
        at = point(facts, names)
        if at == 'unsat': skipped['about places no run gets to, where the facts exclude each other'] += 1; total['left out'].add(t); continue
        if at == 'unknown': skipped['without numbers for which the facts hold'] += 1; total['left out'].add(t); continue
        jobs.append(document(facts, goal, times, rest, names, at)); asked.append(t)
        # The same with one thing wrong: a claim one larger than the reason shows, or a fact taken once more.
        w = R.randrange(3)
        if w == 0 or not facts: broken.append(document(facts, plus(goal, {0: -1 - (rest - 1) // times}), times, max(rest, 1), names, at))
        elif w == 1: i = R.randrange(len(facts)); broken.append(document([(k + (j == i), f) for j, (k, f) in enumerate(facts)], goal, times, rest, names, at))
        else: broken.append(document(facts, goal, times + 1, rest, names, at))
    good, wrong = judge(jobs), judge(broken); [total['confirmed' if g else 'refused'].add(t) for g, t in zip(good, asked)]; bad += good.count(False) + wrong.count(True)
    print(f'{m}: {len(all_)} reasons, {len(seen)} different: Splendida confirms {sum(good)} of {len(jobs)}, refuses {wrong.count(False)} of {len(broken)} damaged ones' + ''.join(f'; {n} {what}' for what, n in skipped.items()), flush=True)
if len(modules) > 1: print(f"all together, those that several modules share counted once: {len(set.union(*total.values()))} different, {len(total['confirmed'])} confirmed, {len(total['refused'])} not confirmed, {len(total['left out'])} not asked")
sys.exit(bad > 0)
