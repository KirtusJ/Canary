#!/usr/bin/env python3
"""Every attack through the finished `canary` command, as a text with a head and machine code: a good function has to be accepted, a bad one not.
usage: command.py CANARY BOOK [NAME...]"""
import os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import book
def machine_of(path): return 'arm64' if 'arm64' in os.path.basename(path) else 'x86-64'
def text(machine, a, which):
    t = []
    if a.doors: t += ['doors theirs'] + [f'  door {re.sub(r" *ends", "", d.text)} stack 256 ends many' for d in a.doors]
    for f in [x for x in (a.first, getattr(a, which)) if x]:
        h = re.sub(r'\bends\b', '', f.head.text); h = re.sub(r':\s*doors [\w ]+', ': theirs', h); b = b''.join(l[0] for l in f.lines).hex()
        t += ['fn ' + h.strip()] + [f'  on {machine} {b[i:i + 80]}' for i in range(0, len(b), 80)]
    for i, (at, n) in enumerate(a.tables): t.append(f'table t{i}: u8 = ' + ' '.join(map(str, a.data[at:at + n])))
    return '\n'.join(t) + '\n'
def make(canary, machine, t, out='-'):
    """The module, or None, and what was said"""
    r = subprocess.run([canary, 'make', '-', '--for', machine, '-o', out, '--steps', '30000000000'], input=t.encode(), capture_output=True); return (r.stdout if r.returncode == 0 else None), r.stderr.decode(errors='replace').strip()
def ends(canary, m):
    """What the module says about its last function"""
    r = subprocess.run([canary, 'show', '-'], input=m, capture_output=True, text=False); return b'always ends' in [l for l in r.stdout.split(b'\n') if l.startswith(b'  # ')][-1]
def main():
    canary, path = sys.argv[1:3]; only = sys.argv[3:]; machine = machine_of(path); n = wrong = unknown = 0
    for a in book.read(path):
        if only and a.name not in only: continue
        n += 1
        for which in ('good', 'bad'):
            m, said = make(canary, machine, text(machine, a, which)); f = getattr(a, which); ok = m is not None and (not f.head.ends or ends(canary, m))
            if only: print(text(machine, a, which), said or 'accepted')
            if which == 'bad' and ok and not a.open: wrong += 1; print(f'{a.name}: THE BAD ONE IS ACCEPTED')
            if which == 'good' and not ok: unknown += 1; print(f'{a.name}: the good one is refused: {said.splitlines()[0] if said else "may never end"}')
    print(f'{machine}: {n} attacks, {wrong} bad ones accepted, {unknown} good ones not explained'); sys.exit(wrong > 0)
if __name__ == '__main__': main()
