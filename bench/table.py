#!/usr/bin/env python3
"""Turns the measurements of run.sh into a table. usage: table.py FILE.jsonl"""
import json, sys, collections, statistics
rows = collections.OrderedDict()
for l in open(sys.argv[1]): r = json.loads(l); rows.setdefault(r["name"], []).append(r)
print(f"{'function':14} {'best of gcc and clang / Canary, by size':40} against gcc  against clang")
faster = same = 0
for n, l in rows.items():
    q = [min(r["gcc"], r["clang"]) / r["canary"] for r in l]
    m = statistics.geometric_mean(q); faster += m > 1.05; same += .95 <= m <= 1.05
    print(f"{n:14} {'  '.join(f'{x:6.2f}' for x in q):40} {statistics.geometric_mean(r['gcc'] / r['canary'] for r in l):9.2f} {statistics.geometric_mean(r['clang'] / r['canary'] for r in l):12.2f}")
print(f"{len(rows)} functions; {faster} more than 5 % faster than the better compiler, {same} the same, {len(rows) - faster - same} slower")
