#!/usr/bin/env python3
"""Writes the tables in library/README.md from the texts, from what `canary show` says of the modules, and from the output of the speed program.
usage: table.py CANARY DIRECTORY-x86-64 DIRECTORY-arm64 SPEEDS"""
import os, re, subprocess, sys
canary, x86, arm, speeds = sys.argv[1:5]; here = os.path.dirname(os.path.abspath(__file__)); lib = here + "/.."
def shown(d, n):
    r = {}; name = None
    for l in subprocess.check_output([canary, "show", f"{d}/{n}.canary"], text=True).splitlines():
        if l.startswith("fn "): name = l[3:].split("(")[0]; r[name] = {"notes": []}
        q = re.match(r"  # (\d+) bytes, (.*)", l)
        if q: s = re.search(r"up to (\d+) bytes of stack", l); m = re.search(r"needs (.*)", q[2]); r[name].update(bytes=int(q[1]), ends="always ends" in q[2], stack=int(s[1]) if s else 0, needs=m[1] if m else "")
    return r
FILES = ["memory", "search", "numbers", "text", "json", "hash", "sort", "tables", "graph", "threads", "given"]
ABOUT = {"canary_hex_write": "Writes each byte as two hexadecimal digits.", "canary_dot_f32": "The sum of a[i] * b[i], added in the order of `canary_sum_f64`.", "canary_sum_f64": "The sum, always added in the same order: eight rows, then the rows.",
    "canary_try_lock": "1 if the lock is ours now, else 0.", "canary_queue_put": "Into a queue from any number of threads to any number. 1: done. 0: full. −1: others were faster `tries` times.", "canary_queue_take": "Out of it. 1: done. 0: empty. −1: others were faster `tries` times.",
    "canary_queue_start": "Before the first use of a queue, once. c is a power of two.", "canary_ring_put": "Into a ring from one thread to one other. 1: done. 0: full. c is a power of two.", "canary_ring_take": "Out of it. 1: done. 0: empty.", "canary_next": "Shares out 0 to n in pieces: where the next one begins, or n.",
    "canary_json": "Reads JSON into a flat list of entries: kind, from, to, the entry after all inside.", "canary_map_put": "Puts a key into a map in two columns. Its place, or c if there is no room.", "canary_sha256_end": "The end of a text with the closing 1 and the length, in one or two blocks. Gives how many.",
    "canary_crc32c": "CRC-32C. Start with 0; the result of one part is the start of the next.", "canary_layers": "An order in which every node comes after all that lead to it, and the longest way to each.", "canary_reach": "How far every node is from those whose distance is 0 at the start.",
    "canary_number_read": "Reads digits from the start. How many, 0 if there is no number or it does not fit.", "canary_same": "1 if all bytes are the same, else 0. No branch and no place depends on them: for secrets.", "canary_sum_f64_v": "The sum in 16 rows: the order and the results of 0.1.", "canary_dot_f64_v": "The same with products.", "canary_dot_f32_v": "The same with 32 rows.",
    "canary_crc32c_ni": "As `canary_crc32c`, with the instruction for it.", "canary_sha256_blocks_ni": "As `canary_sha256_blocks`, with the instructions for it.", "canary_add_f32_v": "As `canary_add_f32`, four at a time.", "canary_range_i32_v": "As `canary_range_i32`, four at a time.",
    "canary_base64_read": "Reads base64. The length, or −1 if it is not in the one way that `canary_base64_write` has.", "canary_place": "A place for each node by its layer: side by side in x, layers in y, groups in z.", "canary_links": "Groups links by where they start. 1 if all nodes exist, else 0.", "canary_find_text": "The first place of the text b in a, or n.",
    "canary_sort_u32": "Sorts, the smallest first. work is for working.", "canary_sort_u64": "The same with 64 bits.", "canary_sha256_blocks": "SHA-256 of whole blocks of 64 bytes.", "canary_utf8": "How many bytes from the start are valid UTF-8: n if all are.", "canary_hash": "A number for a table. Not for secrets."}
rows = [re.match(r"(\S+) +(.*?) {2,}(.*)", l) for l in open(speeds).read().splitlines()[1:]]; fast = {}
for q in rows:
    if q: fast.setdefault("canary_" + q[1], []).append((q[2].strip(), q[3].split()))
out = []; count = {"all": 0, "parts": 0}; total = [0, 0]
for f in FILES:
    t = open(f"{lib}/{f}.txt").read(); a, b = shown(x86, f), shown(arm, f); assert list(a) == list(b)
    out.append(f"\n### {f}.txt\n\n| | | Bytes | Stack | Speed |\n|---|---|---:|---:|---|")
    for m in re.finditer(r"((?:^#.*\n)*)^fn (\w+)(\(.*)$", t, re.M):
        name = m[2]; total[0] += a[name]["bytes"]; total[1] += b[name]["bytes"]; assert a[name]["ends"] and b[name]["ends"], name
        if name.startswith("canary_part_"): count["parts"] += 1; continue
        count["all"] += 1; about = ABOUT.get(name) or re.split(r"(?<=[a-z0-9])\. ", " ".join(l[2:] for l in m[1].splitlines()))[0].rstrip(".") + "."
        needs = "; ".join(x for x in (a[name]["needs"] and "x86-64: " + a[name]["needs"], b[name]["needs"] and "ARM64: " + b[name]["needs"]) if x)
        s = ""
        if name in fast: w, v = fast[name][min(1, len(fast[name]) - 1)] if name not in ("canary_utf8",) else fast[name][0]; s = f"{w}: {v[0]}" + (f" ({v[2]})" if len(v) > 3 else "")
        c = (name + m[3]).replace("|", "\\|"); out.append(f"| `{c}` | {about}{' Needs ' + needs + '.' if needs else ''} | {a[name]['bytes']} / {b[name]['bytes']} | {a[name]['stack']} / {b[name]['stack']} | {s} |")
slow = sorted(((float(v[4]), n, w, v) for n, l in fast.items() for w, v in l if len(v) == 5), reverse=True)
table = ["| | | Rows | 0.1, every x86-64 | 0.1, x86-64-v3 | gcc -O2 | Rows / best |", "|---|---|---:|---:|---:|---:|---:|"] + [f"| `{n[7:]}` | {w} | {v[0]} | {v[1]} | {v[2]} | {v[3]} | {v[4]} |" for n, l in fast.items() for w, v in l if len(v) == 5]
p = lib + "/README.md"; r = open(p).read()
def put(r, mark, text): return re.sub(rf"(<!-- {mark} -->\n).*?(<!-- end -->)", lambda q: q[1] + text + "\n" + q[2], r, flags=re.S)
r = put(r, "functions", "\n".join(out).strip() + "\n"); r = put(r, "speed", "\n".join(table)); open(p, "w").write(r)
print(count, "bytes:", total); print("more than twice:", [(n, w, x) for x, n, w, _ in slow if x > 2]); print("against 0.1 v2 and gcc:", [(n, w, round(float(v[0]) / min(float(v[1]), float(v[3])), 2)) for x, n, w, v in slow if float(v[0]) > 1.5 * min(float(v[1]), float(v[3]))])
