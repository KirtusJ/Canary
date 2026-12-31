#!/usr/bin/env python3
"""Is each contract as strong as in 0.1? Compares std/std.json with the heads of the texts: the same inputs in the same order with the same types, lengths
and rights, the same result, nothing needed that 0.1 does not need, and everything given that 0.1 gives.    usage: contracts.py"""
import json, os, re, sys
here = os.path.dirname(os.path.abspath(__file__)); lib = here + "/.."; heads = {}
for f in sorted(os.listdir(lib)):
    if f.endswith(".txt"):
        for m in re.finditer(r"^fn (canary_\w+)\((.*?)\)(?: -> (\w+))?(?: needs (.*?))?(?: gives (.*?))?$", open(f"{lib}/{f}").read(), re.M): heads[m[1]] = m
def split(s):
    out, deep, now = [], 0, ""
    for c in s:
        deep += (c == "[") - (c == "]")
        if c == "," and not deep: out.append(now.strip()); now = ""
        else: now += c
    return out + [now.strip()] if now.strip() else out
def sum_(s):      # "3*m >= 4*n + 8" as the numbers of what has to be 0 or more
    a, op, b = re.match(r"(.*?)\s*(<=|>=|<|>)\s*(.*)", s).groups(); r = {}
    for side, sign in ((a, 1), (b, -1)):
        for t in re.findall(r"[+-]?\s*[\w*]+", side):
            t = t.replace(" ", ""); k = -1 if t[0] == "-" else 1; q = re.fullmatch(r"(?:(\d+)\*)?([a-z]\w*)|(\d+)", t.lstrip("+-")); n = q[2] or ""; v = int(q[3]) if q[3] else int(q[1] or 1); r[n] = r.get(n, 0) + sign * k * v
    if op in ("<", "<="): r = {n: -v for n, v in r.items()}
    if op in ("<", ">"): r[""] = r.get("", 0) - 1
    return tuple(sorted((n, v) for n, v in r.items() if v))
word = lambda t: re.sub(r"\s", "", {"size": "u64"}.get(t, t)); bad = 0; stronger = []
old = json.load(open(here + "/../../std/std.json"))["functions"]
for f in old:
    m = heads.get(f["name"])
    if not m: print("missing:", f["name"]); bad += 1; continue
    mine = [(re.sub("^keep ", "", x.split(":")[0]).strip(), word(x.split(":")[1].strip()) if ":" in x else "u64") for x in split(m[2])]; his = [(a, word(b)) for a, b in f["in"]]
    if mine != his: print("inputs:", f["name"], mine, his); bad += 1
    if word(m[3] or "") != word(f.get("out") or ""): print("result:", f["name"], m[3], f.get("out")); bad += 1
    n, o = {sum_(x) for x in split(m[4] or "")}, {sum_(x) for x in f.get("needs", [])}; g, h = {sum_(x) for x in split(m[5] or "")}, {sum_(x) for x in f.get("gives", [])}
    if n - o: print("needs more:", f["name"], n - o); bad += 1
    if o - n: print("needs less:", f["name"])
    if h - g: print("gives less:", f["name"], h - g); bad += 1
    if g - h: stronger.append(f["name"])
print(f"{len(old)} functions of 0.1, {len(old) - bad} with a contract as strong or stronger. Stronger: {', '.join(stronger)}"); print("not in 0.1:", ", ".join(sorted(set(heads) - {f["name"] for f in old} - {n for n in heads if "_part_" in n}))); sys.exit(bool(bad))
