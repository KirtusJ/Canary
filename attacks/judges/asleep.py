#!/usr/bin/env python3
"""Rules put to sleep: takes one refusal after the other out of the checker in tools/, and asks whether any module notices.
usage: asleep.py HUMBOLDT TOOLS WORK [HOWMANY] [PART/OF]     WORK is an empty folder. PART/OF: only this part of the work, to share it
A refusal is noticed if the checker without it accepts a module that both checkers refuse. What nobody notices needs an attack, or is
said twice. The modules are those of the books and the *.canary in the folder MODULES (from the environment), whole and damaged (both.py). The bad ones of forms.py
and others that are refused can stand in the folder BAD."""
import collections, os, random, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import book, both, modules
FILES = ('number', 'state', 'steps', 'walk', 'x86', 'arm')
def refusals(tools):
    """(file, where, what stands there, its number or None)"""
    for f in FILES:
        t = open(os.path.join(tools, f + '.txt')).read()
        for m in re.finditer(r'\{ return no\(s, (\d+)\) \}|\{ no\(s, (\d+)\) return -1 \}' + (r'|\{ return 0 \}' if f in ('x86', 'arm') else ''), t):
            if m.group(0) == '{ return 0 }' and t[t.rfind('if ', 0, m.start()):].startswith('if not '): continue      # only hands on what somebody else has refused
            yield f, m.start(), m.group(0), m.group(1) or m.group(2), t.count('\n', 0, m.start()) + 1
def main():
    humboldt, tools, work = sys.argv[1:4]; want = int(sys.argv[4]) if len(sys.argv) > 4 else 6000; part, of = map(int, (sys.argv[5] if len(sys.argv) > 5 else '1/1').split('/'))
    here = os.path.dirname(os.path.abspath(__file__)); lists = os.path.join(here, '..', '..', 'rules'); r = random.Random(7)
    def build(folder):
        t = subprocess.run([humboldt, 'make', 'check.txt'], cwd=folder, capture_output=True, text=True); return t.returncode == 0
    base = os.path.join(work, 'whole'); shutil.copytree(tools, base); build(base) or sys.exit('the checker cannot be made')
    table = os.path.join(work, 'table.bin'); subprocess.run([humboldt, 'run', 'table.txt', os.path.abspath(lists + '/x86-64.txt'), os.path.abspath(lists + '/arm64.txt'), '--output', table], cwd=base, check=True)
    def ask(folder, name): t = subprocess.run([humboldt, 'run', os.path.join(folder, 'check.hb'), table, name, '--steps', '2000000000'], capture_output=True, text=True); return t.returncode, t.stdout + t.stderr
    more = os.environ.get('MODULES'); whole = [open(os.path.join(more, f), 'rb').read() for f in sorted(os.listdir(more))] if more else []
    if 'ONLY' not in os.environ: whole += [modules.make(m, a, 'good') for m in ('x86-64', 'arm64') for a in book.read(os.path.join(here, '..', m + '.txt'))]
    groups = collections.defaultdict(list)
    for i in range(want):
        try: how, m = both.damage(r, r.choice(whole))
        except (ValueError, IndexError): continue
        if both.mine(m)[0] is not False: continue
        name = os.path.join(work, f'{i}.canary'); open(name, 'wb').write(m); status, said = ask(base, name); n = re.search(r'refused: rule (\d+)', said)
        if status == 1 and n: groups[n.group(1)].append(name)
        else: print('they do not say the same:', name, said[:200], flush=True)
    bad = os.environ.get('BAD')
    for f in sorted(os.listdir(bad)) if bad else []:
        if f.endswith('.good.canary') or not f.endswith('.canary'): continue
        name = os.path.join(bad, f); status, said = ask(base, name); n = re.search(r'refused: rule (\d+)', said)
        if n: groups[n.group(1)].insert(0, name)
    print('modules that are refused, by number:', {k: len(v) for k, v in sorted(groups.items(), key=lambda x: int(x[0]))}, flush=True)
    everything = [x for v in groups.values() for x in v]; asleep = seen = 0; folder = os.path.join(work, f'one{part}')
    for i, (f, at, old, number, line) in enumerate(refusals(tools)):
        if i % of != part - 1: continue
        shutil.rmtree(folder, ignore_errors=True); shutil.copytree(base, folder); p = os.path.join(folder, f + '.txt'); t = open(p).read(); open(p, 'w').write(t[:at] + '{ }' + t[at + len(old):])
        if not build(folder): print(f'{f}.txt:{line} cannot be made without it'); continue
        names = groups.get(number, []) if number else r.sample(everything, min(400, len(everything))); found = 0
        for name in names[:400]:
            if ask(folder, name)[0] == 0: found = 1; break
        seen += 1; asleep += not found
        if not found: print(f'{f}.txt:{line} nobody notices, of {len(names)}: {t.splitlines()[line - 1].strip()[:150]}', flush=True)
    print(f'{seen} refusals put to sleep, {asleep} without anybody noticing')
if __name__ == '__main__': main()
