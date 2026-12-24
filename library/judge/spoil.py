#!/usr/bin/env python3
"""Would the judge notice? Turns one bit of one function in the object files that build.sh made, links the judge again and lets it run.
usage: spoil.py DIRECTORY x86-64|arm64 HOW_MANY [SEED]     Prints what was not noticed, with the instruction before and after."""
import os, random, re, subprocess, sys, tempfile
d, processor, many = sys.argv[1], sys.argv[2], int(sys.argv[3]); r = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
here = os.path.dirname(os.path.abspath(__file__)); arm = processor == "arm64"; pre = "aarch64-linux-gnu-" if arm else ""
names = sorted(f[:-4] for f in os.listdir(here + "/..") if f.endswith(".txt")); old = os.path.exists(d + "/old.o")
def functions(o):
    s = [l.split() for l in subprocess.check_output([pre + "readelf", "-SW", o], text=True).replace("[ ", "[").splitlines() if " .text " in l][0]
    at, size = int(s[4], 16), int(s[5], 16); y = sorted((int(l.split()[0], 16), l.split()[2]) for l in subprocess.check_output([pre + "nm", o], text=True).splitlines() if l.split()[1] in "Tt")
    return at, [(n, p, e) for (p, n), e in zip(y, [p for p, _ in y[1:]] + [size])]
where = {n: functions(f"{d}/{n}.o") for n in names}; every = [(n, f) for n in names for f in where[n][1]]
def instruction(b, at):
    with tempfile.NamedTemporaryFile() as f:
        f.write(b); f.flush(); m = ["-m", "aarch64"] if arm else ["-m", "i386:x86-64", "-M", "intel"]
        last = "?"
        for l in subprocess.check_output([pre + "objdump", "-D", "-b", "binary", *m, f.name], text=True).splitlines():
            q = re.match(r"\s*([0-9a-f]+):\s+(.*)", l)
            if q and int(q[1], 16) <= at: last = q[2].split("\t")[-2] + " " + q[2].split("\t")[-1] if "\t" in q[2] else q[2]
            elif q: break
        return " ".join(last.split())
with tempfile.TemporaryDirectory() as t:
    cc = [pre + "gcc", "-std=gnu11", "-O1", "-ffp-contract=off", "-w"] + (["-static"] if arm else []); subprocess.check_call(cc + (["-DOLD"] if old else []) + ["-c", here + "/judge.c", "-o", t + "/judge.o"])
    missed = 0
    for k in range(many):
        n, (name, p, e) = r.choices(every, [f[2] - f[1] for _, f in every])[0]; b = bytearray(open(f"{d}/{n}.o", "rb").read()); at = r.randrange(p, e); bit = r.randrange(8); base = where[n][0]
        before = bytes(b[base + p:base + e]); b[base + at] ^= 1 << bit; after = bytes(b[base + p:base + e]); open(f"{t}/{n}.o", "wb").write(b)
        subprocess.check_call(cc + [t + "/judge.o", d + "/plain.o"] + [f"{t}/{x}.o" if x == n else f"{d}/{x}.o" for x in names] + ([d + "/old.o"] if old else []) + ["-lm", "-o", t + "/judge"])
        try: noticed = subprocess.run((["qemu-aarch64"] if arm else []) + [t + "/judge", "600", str(k + 1)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60).returncode != 0
        except subprocess.TimeoutExpired: noticed = True
        if not noticed: missed += 1; print(f"not noticed: {name} byte {at - p}: {instruction(before, at - p)}  ->  {instruction(after, at - p)}", flush=True)
    print(f"{processor}: {many - missed} of {many} noticed")
