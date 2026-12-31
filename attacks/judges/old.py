#!/usr/bin/env python3
"""What the checker of 0.1 says about the attacks, and which attack notices which missing rule.
usage: old.py CANARY BOOK                      the command of 0.1 judges every pair it can be asked about
       old.py rules REPOSITORY WORK [WORD]     builds the command once for each mistake of tests/mutants.py and asks both books each time (long)
0.1 has no doors, no promises about elements and no stack given as memory, so it is not asked about those."""
import ast, json, os, re, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import book
def describe(h, last, ends):
    t = lambda i: f'{i.mode} {i.type}[{total(i.length)}]' if i.mode else i.type
    d = {'name': h.name, 'in': [[i.name, t(i)] for i in h.inputs]}
    if h.result: d['out'] = h.result
    if h.needs: d['needs'] = [c.text for c in h.needs]
    if h.gives: d['gives'] = [c.text for c in h.gives]
    if h.ends or ends: d['ends'] = True
    return d
def total(s): return ' + '.join([(f'{k}*' if k != 1 else '') + n for n, k in s.t.items()] + ([str(s.c)] if s.c or not s.t else []))
def files(machine, a, which, d):
    """An object file with one section for each function, as compilers make them, and the contracts"""
    t = ['.intel_syntax noprefix'] if machine == 'x86-64' else ['.arch armv8.2-a+lse+crc+crypto']; fs = [x for x in (a.first, getattr(a, which)) if x]
    for f in fs: t += [f'.section .text.{f.head.name},"ax",@progbits', f'.globl {f.head.name}', f'.type {f.head.name},@function', f'{f.head.name}:'] + [l[1] for l in f.lines] + [f'.size {f.head.name}, .-{f.head.name}']
    if a.data: t += ['.section .rodata,"a",@progbits', '.p2align 6', 'data:', '.byte ' + ', '.join(map(str, a.data))]
    open(d + '/a.s', 'w').write('\n'.join(t) + '\n'); r = subprocess.run(['llvm-mc', '-filetype=obj', '-triple=' + ('x86_64' if machine == 'x86-64' else 'aarch64') + '-linux-gnu', d + '/a.s', '-o', d + '/a.o'], capture_output=True, text=True)
    if r.returncode: return False
    json.dump({'functions': [describe(f.head, f is fs[-1], False) for f in fs]}, open(d + '/a.json', 'w')); return True
def can_ask(a): return not a.doors and not a.open and all(not i.below for f in (a.first, a.good, a.bad) if f for i in f.head.inputs)
def ask(canary, machine, a, which):
    with tempfile.TemporaryDirectory() as d:
        if not files(machine, a, which, d): return None
        try: r = subprocess.run([canary, 'adopt', d + '/a.o', d + '/a.json'], capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired: return False
        return r.returncode == 0 if r.returncode in (0, 1) else f'{r.returncode}: {r.stderr[:200]}'
def all_of(canary, path, bad_only=False):
    machine = 'arm64' if 'arm64' in os.path.basename(path) else 'x86-64'; out = {}
    for a in book.read(path):
        if can_ask(a): out[a.name] = (None if bad_only else ask(canary, machine, a, 'good'), ask(canary, machine, a, 'bad'))
    return out
def main():
    # The rules' own text goes from file to file here and is never shown, because whoever writes the new checker must not see it.
    if sys.argv[1] != 'rules':
        got = all_of(sys.argv[1], sys.argv[2]); odd = {n: v for n, v in got.items() if v != (True, False)}
        print(f'{len(got)} pairs asked, {len(got) - len(odd)} good ones accepted and their bad ones refused')
        for n, (g, b) in odd.items(): print(f'  {n:40} good: {g}   bad: {b}')
        return
    repo, work, word = sys.argv[2], sys.argv[3], (sys.argv[4:] or [''])[0]; here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.makedirs(work, exist_ok=True)
    asked = 0; found = [n.value for n in ast.walk(ast.parse(open(repo + '/tests/mutants.py').read())) if isinstance(n, ast.Assign) and isinstance(n.value, ast.List) and len(n.value.elts) > 10]
    files_ = {n.targets[0].elts[k].id: n.value.elts[k].value for n in ast.walk(ast.parse(open(repo + '/tests/mutants.py').read())) if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Tuple) and isinstance(n.value, ast.Tuple) for k in range(len(n.value.elts)) if isinstance(n.value.elts[k], ast.Constant)}
    for e in [e for l in found for e in l.elts if isinstance(e, ast.Tuple)]:
        texts = [x.value for x in e.elts if isinstance(x, ast.Constant) and isinstance(x.value, str)]
        if len(texts) < 3 or not isinstance(e.elts[0], ast.Name): continue
        old, new, what = texts[:3]; file = files_[e.elts[0].id]
        if word not in what: continue
        if open(f'{repo}/{file}').read().count(old) < 1: print(f'?          {what}: its text is not there', flush=True); continue
        d = tempfile.mkdtemp(dir=work)
        for x in ('src', 'std', 'include', 'tests', 'Cargo.toml', 'Cargo.lock'): (shutil.copytree if os.path.isdir(f'{repo}/{x}') else shutil.copy)(f'{repo}/{x}', f'{d}/{x}')
        p = f'{d}/{file}'; s = open(p).read(); open(p, 'w').write(s.replace(old, new, 1))
        r = subprocess.run(['cargo', 'build', '--release', '--quiet', '--bin', 'canary', '--manifest-path', d + '/Cargo.toml', '--target-dir', work + '/target'], capture_output=True, text=True)
        if r.returncode: print(f'?          {what}: does not build', flush=True); continue
        hit = [f'{n}' for b in ('x86-64', 'arm64') for n, v in all_of(work + '/target/release/canary', f'{here}/{b}.txt', True).items() if v[1] is True]; asked += 1
        print(f'{"noticed   " if hit else "nobody    "} {what}: {", ".join(hit)}', flush=True)
if __name__ == '__main__': main()
