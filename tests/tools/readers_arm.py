#!/usr/bin/env python3
"""Compare Canary's reader of ARM64 instructions with LLVM's: whatever Canary takes must exist on the processors it says.
usage: readers_arm.py NUMBER [SEED]    needs: llvm-mc, cargo build --release --examples"""
import random, re, subprocess, sys, collections
n, seed = int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 1
R = random.Random(seed)
words = [R.getrandbits(32) for _ in range(n)]
def llvm(ws, attr):
    t = ''.join('0x%02x 0x%02x 0x%02x 0x%02x\n' % tuple(w.to_bytes(4, 'little')) for w in ws)
    p = subprocess.run(['llvm-mc', '-disassemble', '-triple=aarch64', '-mattr=' + attr, '--show-encoding'], input=t, capture_output=True, text=True)
    # What the manual leaves open, LLVM shows with a warning. That does not count as existing.
    open_ = {ws[int(l) - 1] for l in re.findall(r'^<stdin>:(\d+):', p.stderr, re.M)}
    d = {}
    for l in p.stdout.splitlines():
        m = re.search(r'^\s*(.*?)\s*// encoding: \[(.*?)\]', l)
        if m: d[int.from_bytes(bytes(int(x, 16) for x in m[2].split(',')), 'little')] = m[1]
    return {w: v for w, v in d.items() if w not in open_}
ours = subprocess.run(['target/release/examples/ops', '2'], input=''.join(w.to_bytes(4, 'little').hex() + '\n' for w in words), capture_output=True, text=True).stdout.splitlines()
ours = dict(zip(words, ours))
need = lambda o: sum(int(x) for x in re.findall(r'Needs\((\d+)\)', o))
sets = {0: '+neon', 1: '+neon,+lse', 2: '+neon,+crc', 4: '+neon,+aes', 8: '+neon,+sha2'}
bad = taken = 0
for k, attr in sets.items():
    mine = [w for w in words if ours[w] != '-' and need(ours[w]) == k]
    d = llvm(mine, attr)
    taken += len(mine)
    for w in mine:
        if w not in d:
            bad += 1
            if bad <= 20: print('%08x does not exist with %s, but is read as %s' % (w, attr, ours[w]))
known = llvm([w for w in words if ours[w] == '-'], '+neon,+crc,+aes,+sha2,+lse')
c = collections.Counter(re.split(r'[\s]', v)[0] for v in known.values())
print(f'{n} words, {taken} taken by Canary, {bad} of them wrong; {len(known)} more exist that Canary does not take')
print(' '.join(f'{a}:{b}' for a, b in c.most_common(70)))
sys.exit(bad > 0)
