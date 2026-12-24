#!/usr/bin/env python3
"""Assembles x86-64.s and arm64.s and writes library/given.txt. With --check: only says whether the bytes there are those of the sources."""
import os, re, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); target = os.path.join(here, "../../given.txt")
TOOLS = {"x86-64": ("as", "objcopy", "nm"), "arm64": ("aarch64-linux-gnu-as", "aarch64-linux-gnu-objcopy", "aarch64-linux-gnu-nm")}
def code(processor):
    a, copy, nm = TOOLS[processor]
    with tempfile.TemporaryDirectory() as d:
        subprocess.check_call([a, os.path.join(here, processor + ".s"), "-o", d + "/o"]); subprocess.check_call([copy, "-O", "binary", "-j", ".text", d + "/o", d + "/b"])
        b = open(d + "/b", "rb").read(); names = sorted((int(l.split()[0], 16), l.split()[2]) for l in subprocess.check_output([nm, d + "/o"], text=True).splitlines() if l.split()[1] == "T")
    ends = [p for p, _ in names[1:]] + [len(b)]
    return {n: b[p:e] for (p, n), e in zip(names, ends)}
HEAD = """# The same as in the other files, with instructions that rows do not have: given as bytes, written in assembly (judge/given), checked like everything.
# What each needs of the processor, `canary check` says.
"""
K = re.search(r"table sha: u32 =\n(.*?)\n\n", open(os.path.join(here, "../../hash.txt")).read(), re.S).group(1)
FUNCTIONS = [
    ("canary_crc32c_ni(start: u32, a: read u8[n], n) -> u32", "CRC-32C, eight bytes at a time with crc32 or crc32cx. The same numbers as canary_crc32c."),
    ("canary_part_sha_ni(state: write u32[8], a: read u8[64*blocks], blocks, k: read u32[64])", "SHA-256 of whole blocks with sha256rnds2 and its like, or sha256h and its like. k: the 64 constants."),
    None,
    ("canary_sum_f64_v(a: read f64[n], n) -> f64", "The sum in 16 rows, eight vectors of two: (p + q) + (r + s), then these four one after the other, then what is left. The order and the result of 0.1, not of canary_sum_f64."),
    ("canary_dot_f64_v(a: read f64[n], b: read f64[n], n) -> f64", "The sum of the products a[i] * b[i], in the same order."),
    ("canary_dot_f32_v(a: read f32[n], b: read f32[n], n) -> f32", "The same with 32 rows, eight vectors of four."),
    ("canary_add_f32_v(a: write f32[n], b: read f32[n], n, k: f32)", "a[i] := a[i] + k * b[i], four at a time. The same results as canary_add_f32."),
    ("canary_range_i32_v(a: read i32[n], n, out: write i32[2]) needs n >= 1", "out[0]: the smallest, out[1]: the largest, four at a time."),
]
def lines(processor, b):
    h = b.hex(); per = 96
    return "\n".join(f"    on {processor} " + h[i:i + per] for i in range(0, len(h), per))
def text():
    codes = {p: code(p) for p in TOOLS}; out = [HEAD]
    for f in FUNCTIONS:
        if f is None:
            out.append(f"table sha: u32 =\n{K}\n\n# SHA-256 (FIPS 180-4) of whole blocks of 64 bytes, with the instructions of newer processors.\nfn canary_sha256_blocks_ni(state: write u32[8], a: read u8[64*blocks], blocks)\n    k = sha\n    canary_part_sha_ni(state, a, blocks, k)\n    return\n"); continue
        name = f[0].split("(")[0]; out.append(f"# {f[1]}\nfn {f[0]}\n" + "\n".join(lines(p, codes[p][name]) for p in TOOLS) + "\n")
    return "\n".join(out)
t = text()
if "--check" in sys.argv: same = open(target).read() == t; print("given.txt holds the bytes of the sources" if same else "given.txt differs from the sources"); sys.exit(not same)
open(target, "w").write(t)
