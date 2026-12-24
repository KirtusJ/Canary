#!/usr/bin/env python3
"""Rules put to sleep: takes one refusal after the other out of the checker in tools/, and asks whether any module notices.
usage: asleep.py HUMBOLDT TOOLS WORK [HOWMANY] [PART/OF]     WORK is an empty folder. PART/OF: only this part of the work, to share it
A refusal is noticed if the checker without it accepts a module that both checkers refuse. What nobody notices needs an attack, or is
said twice. The modules are those of the books and the *.canary in the folder MODULES (from the environment), whole and damaged (both.py), and those in the
folder BAD: the bad ones of forms.py, and those of liar.py. With SHOWN in the environment only where something has to be shown.
There the reason is still read, and then believed."""
import os, random, re, shutil, struct, subprocess, sys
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
SEEN = """
fn seen(s) { w = s[0] shrink(w, A) if by_ranges(w, A) { return 1 } y = get8(w, WHY) because(s, 1) set8(w, WHY, y) return 1 }
fn seen_gap(s, a, b, n) { w = s[0] gap(w, A, a, b) add(w, A, A, n) return seen(s) }
"""
def asked(tools):
    """The places where something has to be shown"""
    for f in FILES:
        t = open(os.path.join(tools, f + '.txt')).read()
        for m in re.finditer(r'\bshow(_gap)?\(s\b', t):
            line = t[t.rfind('\n', 0, m.start()) + 1:t.find('\n', m.start())]
            if not line.startswith('fn show'): yield f, m.start(), m.group(0), 'shown', t.count('\n', 0, m.start()) + 1
def main():
    humboldt, tools, work = sys.argv[1:4]; want = int(sys.argv[4]) if len(sys.argv) > 4 else 6000; part, of = map(int, (sys.argv[5] if len(sys.argv) > 5 else '1/1').split('/'))
    here = os.path.dirname(os.path.abspath(__file__)); lists = os.path.join(here, '..', '..', 'rules'); r = random.Random(7)
    def build(folder): return subprocess.run([humboldt, 'make', 'many.txt'], cwd=folder, capture_output=True, text=True).returncode == 0
    base = os.path.join(work, 'whole'); shutil.copytree(tools, base); build(base) or sys.exit('the checker cannot be made')
    table = os.path.join(work, 'table.bin'); subprocess.run([humboldt, 'run', 'table.txt', os.path.abspath(lists + '/x86-64.txt'), os.path.abspath(lists + '/arm64.txt'), '--output', table], cwd=base, check=True)
    def ask(folder, ms):
        """For each module whether it is accepted, or None if the checker does not come to an end"""
        name = os.path.join(work, f'modules{part}'); open(name, 'wb').write(struct.pack('<I', len(ms)) + b''.join(struct.pack('<I', len(m)) + m for m in ms))
        o = subprocess.run([humboldt, 'run', os.path.join(folder, 'many.hb'), table, name, '--steps', '4000000000', '--memory', '1000000000'], capture_output=True).stdout
        if len(o) == len(ms): return [x > 0 for x in o]
        return [None] if len(ms) == 1 else ask(folder, ms[:len(ms) // 2]) + ask(folder, ms[len(ms) // 2:])
    folder_of = lambda name: [open(os.path.join(name, f), 'rb').read() for f in sorted(os.listdir(name)) if f.endswith('.canary') and not f.endswith('.good.canary')]
    whole = folder_of(os.environ['MODULES']) if 'MODULES' in os.environ else []
    if 'ONLY' not in os.environ: whole += [modules.make(m, a, 'good') for m in ('x86-64', 'arm64') for a in book.read(os.path.join(here, '..', m + '.txt'))]
    bad = folder_of(os.environ['BAD']) if 'BAD' in os.environ else []
    for i in range(want):
        try: how, m = both.damage(r, r.choice(whole))
        except (ValueError, IndexError): continue
        if both.mine(m)[0] is False: bad.append(m)
    said = ask(base, bad); print(len(bad), 'modules that my reading refuses,', sum(x is not False for x in said), 'of them accepted by the checker', flush=True); bad = [m for m, x in zip(bad, said) if x is False]
    asleep = seen = 0; folder = os.path.join(work, f'one{part}')
    for i, (f, at, old, number, line) in enumerate([*asked(tools), *refusals(tools)]):
        if i % of != part - 1 or 'SHOWN' in os.environ and number != 'shown': continue
        shutil.rmtree(folder, ignore_errors=True); shutil.copytree(base, folder); p = os.path.join(folder, f + '.txt'); t = open(p).read(); open(p, 'w').write(t[:at] + ('{ }' if number != 'shown' else old.replace('show', 'seen')) + t[at + len(old):])
        if number == 'shown': open(os.path.join(folder, 'state.txt'), 'a').write(SEEN)
        if not build(folder): print(f'{f}.txt:{line} cannot be made without it'); continue
        found = sum(x is True for x in ask(folder, bad)); seen += 1; asleep += not found
        if not found: print(f'{f}.txt:{line} nobody notices: {t.splitlines()[line - 1].strip()[:150]}', flush=True)
    print(f'{seen} refusals put to sleep, {asleep} without anybody noticing')
if __name__ == '__main__': main()
