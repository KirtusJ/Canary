#!/usr/bin/env python3
"""Does the standard library do what it says? Every function against an independent answer from Python.
usage: library.py CANARY MODULE [ROUNDS]     needs cc for linking.
For a module of another processor: FAR="qemu-aarch64" CC=aarch64-linux-gnu-gcc library.py ... The module is made into an object file and that into a shared library.
That the functions touch only their own memory is not tested here: it is what the checker shows."""
import base64, binascii, ctypes, hashlib, json, math, os, random, struct, subprocess, sys, tempfile
from ctypes import c_double, c_float, c_int32, c_int64, c_size_t, c_uint8, c_uint32, c_uint64, c_void_p
canary, module, rounds = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 300
d = tempfile.mkdtemp()
cc = os.environ.get("CC", "cc")
subprocess.check_call([canary, "object", module, "-o", f"{d}/std.o"])
if "SPOIL" in os.environ:  # changes one instruction of one function, to see whether this test would notice
    name, k = os.environ["SPOIL"].split(":"); b = bytearray(open(f"{d}/std.o", "rb").read()); code = bytes.fromhex(json.loads(subprocess.check_output([canary, "show", module, name]))["bytes"]); at = b.find(code); q = random.Random(int(k)); b[at + q.randrange(len(code))] ^= 1 << q.randrange(8); open(f"{d}/std.o", "wb").write(b)
far = os.environ.get("FAR")
if far is None:
    subprocess.check_call([cc, "-shared", "-o", f"{d}/std.so", f"{d}/std.o"])
    lib = ctypes.CDLL(f"{d}/std.so")
TYPES = {"u8": c_uint8, "u32": c_uint32, "u64": c_uint64, "i32": c_int32, "i64": c_int64, "size": c_size_t, "f32": c_float, "f64": c_double}
contracts = {f["name"]: f for f in json.load(open(os.path.join(os.path.dirname(__file__), "../std/std.json")))["functions"]}
names = {f["name"] for f in json.loads(subprocess.check_output([canary, "show", module]))["functions"]}
r = random.Random(20261223)
if far is not None:
    order = sorted(names)
    open(f"{d}/names.h", "w").write("".join(f"X({n})\n" for n in order))
    subprocess.check_call([cc, "-O2", "-static", "-I", d, os.path.join(os.path.dirname(__file__), "tools/far.c"), f"{d}/std.o", "-o", f"{d}/far"])
    there = subprocess.Popen(far.split() + [f"{d}/far"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
set_ = set  # one of the tests is called set
class Memory:
    """An array with a forbidden pattern on both sides; the pattern must survive."""
    def __init__(self, t, values):
        self.t, self.n = TYPES[t], len(values)
        size = ctypes.sizeof(self.t)
        self.raw = ctypes.create_string_buffer(b"\xa5" * (self.n * size + 128), self.n * size + 128)
        self.a = (self.t * self.n).from_buffer(self.raw, 64)
        if values: self.a[:] = values
    def list(self): return list(self.a)
    def bytes(self): return bytes(self.a)
    def ok(self): return self.raw.raw[:64] == b"\xa5" * 64 and self.raw.raw[-64:] == b"\xa5" * 64
class Inside:
    """A place in memory that can be used for two arguments at once"""
    def __init__(self, m, at): self.m, self.at = m, at
def call_far(name, c, args):
    out = c.get("out", ""); inside = [a.m for a in args if isinstance(a, Inside)][:1]; m = struct.pack("<QQQ", order.index(name), out in ("f32", "f64"), len(args) + len(inside))
    for a in inside: m += struct.pack("<QQ", 2, len(a.raw)) + a.raw.raw
    for (_, t), a in zip(c["in"], args):
        if isinstance(a, Memory): m += struct.pack("<QQ", 3, len(a.raw)) + a.raw.raw
        elif isinstance(a, Inside): m += struct.pack("<QQ", 4, a.at)
        elif t == "f32": m += struct.pack("<QfI", 1, a, 0)
        elif t == "f64": m += struct.pack("<Qd", 1, a)
        else: m += struct.pack("<QQ", 0, a % 2**64)
    there.stdin.write(m); there.stdin.flush()
    back = there.stdout.read(8)
    for a in [*inside, *args]:
        if isinstance(a, Memory): a.raw.raw = there.stdout.read(len(a.raw)) if len(a.raw) else b""
    assert len(back) == 8, name + " did not come back"
    if out == "f32": return struct.unpack("<f", back[:4])[0]
    if out == "f64": return struct.unpack("<d", back)[0]
    t = TYPES.get(out)
    return t.from_buffer_copy(back).value if t else None
def call(name, *args):
    c = contracts[name]
    if far is not None:
        out = call_far(name, c, args)
        assert all(a.ok() for a in args if isinstance(a, Memory)), name
        return out
    f = getattr(lib, name)
    f.restype = TYPES.get(c.get("out"), c_void_p)
    f.argtypes = [TYPES.get(t, c_void_p) for _, t in c["in"]]
    out = f(*[ctypes.addressof(a.a) if isinstance(a, Memory) else ctypes.addressof(a.m.a) + a.at if isinstance(a, Inside) else a for a in args])
    assert all(a.ok() for a in args if isinstance(a, Memory)), name
    return out
def u8(n, few=None): return [r.choice(few) for _ in range(n)] if few else list(r.randbytes(n))
def u32(n, most=2**32): return [r.randrange(most) for _ in range(n)]
def size(): return r.choice([r.randrange(4), r.randrange(40), r.randrange(300), r.randrange(3000)])
seen = set()
def test(f):
    name = "canary_" + f.__name__.rstrip("_")
    if name not in names: return
    seen.add(name)
    for i in range(rounds): f()
@test
def move():
    n = size(); b = u8(2 * n + 9); m = Memory("u8", b); s, t = r.randrange(n + 9), r.randrange(n + 9)
    out = call("canary_move", Inside(m, t), Inside(m, s), n)
    assert far is not None or out == ctypes.addressof(m.a) + t
    b[t:t + n] = b[s:s + n]
    assert m.list() == b and m.ok()
@test
def set():
    n = size(); v = r.randrange(-1000, 1000); m = Memory("u8", u8(n)); call("canary_set", m, v, n); assert m.list() == [v & 255] * n
@test
def compare():
    n = size(); a = u8(n, [1, 200]); b = list(a) if r.random() < .5 else u8(n, [1, 200])
    if n and r.random() < .5: b = list(a); b[r.randrange(n)] ^= 0x81
    v = call("canary_compare", Memory("u8", a), Memory("u8", b), n); w = (bytes(a) > bytes(b)) - (bytes(a) < bytes(b)); assert (v > 0) - (v < 0) == w
@test
def same():
    n = size(); a = u8(n); b = list(a)
    if n and r.random() < .7: b[r.randrange(n)] ^= 1 << r.randrange(8)
    assert call("canary_same", Memory("u8", a), Memory("u8", b), n) == (a == b)
@test
def find_u8():
    n = size(); a = u8(n, r.choice([[1, 2], [7], range(256), [3] * 500 + [9]])); x = r.choice([1, 9, 200, 7]); assert call("canary_find_u8", Memory("u8", a), n, x) == (a.index(x) if x in a else n)
@test
def count_u8():
    n = size() * r.choice([1, 1, 9]); a = u8(n, r.choice([[1, 2], [7], None])); x = r.choice([1, 7]); assert call("canary_count_u8", Memory("u8", a), n, x) == a.count(x)
@test
def find_text():
    n = size(); few = r.choice([[97, 98], [97], [97, 98, 99, 100]]); a = bytes(u8(n, few)); m = r.choice([0, 1, 2, 3, 5, 9, 40]); b = bytes(u8(m, few))
    if n > m and r.random() < .4: k = r.randrange(n - m); b = a[k:k + m]
    p = a.find(b); assert call("canary_find_text", Memory("u8", list(a)), n, Memory("u8", list(b)), m) == (n if p < 0 else p)
def below(t, bits):
    def f():
        import bisect
        n = size(); a = sorted(r.randrange(2 ** r.choice([4, bits])) for _ in range(n)); x = r.choice(a) if a and r.random() < .5 else r.randrange(2 ** bits); assert call("canary_below_" + t, Memory(t, a), n, x) == bisect.bisect_left(a, x)
    f.__name__ = "below_" + t; return f
test(below("u32", 32)); test(below("u64", 64))
@test
def sum_u32():
    n = size(); a = u32(n); assert call("canary_sum_u32", Memory("u32", a), n) == sum(a)
def close(x, y, scale): return abs(x - y) <= 1e-9 * (scale + 1)
@test
def sum_f64():
    n = size(); a = [r.uniform(-9, 9) for _ in range(n)]; assert close(call("canary_sum_f64", Memory("f64", a), n), math.fsum(a), n * 9)
@test
def dot_f64():
    n = size(); a = [r.uniform(-9, 9) for _ in range(n)]; b = [r.uniform(-9, 9) for _ in range(n)]; assert close(call("canary_dot_f64", Memory("f64", a), Memory("f64", b), n), math.fsum(x * y for x, y in zip(a, b)), n * 81)
@test
def dot_f32():
    n = size(); a = [float(r.randrange(-9, 9)) for _ in range(n)]; b = [float(r.randrange(-9, 9)) for _ in range(n)]; assert call("canary_dot_f32", Memory("f32", a), Memory("f32", b), n) == sum(x * y for x, y in zip(a, b))
@test
def add_f32():
    n = size(); a = [float(r.randrange(-99, 99)) for _ in range(n)]; b = [float(r.randrange(-99, 99)) for _ in range(n)]; m = Memory("f32", a); call("canary_add_f32", m, Memory("f32", b), n, 3.0); assert m.list() == [x + 3 * y for x, y in zip(a, b)]
@test
def range_i32():
    n = size() + 1; a = [r.randrange(-2**31, 2**31) for _ in range(n)]; m = Memory("i32", [0, 0]); call("canary_range_i32", Memory("i32", a), n, m); assert m.list() == [min(a), max(a)]
@test
def random():
    s = [r.randrange(2**64) for _ in range(4)]; m = Memory("u64", s); M = 2**64 - 1; rot = lambda x, k: (x << k | x >> 64 - k) & M
    v = call("canary_random", m); w = rot(s[1] * 5 & M, 7) * 9 & M; t = s[1] << 17 & M
    s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = rot(s[3], 45)
    assert v == w and m.list() == s
@test
def utf8():
    b = "".join(chr(r.choice([r.randrange(128), r.randrange(0x80, 0x800), r.randrange(0x800, 0xd800), r.randrange(0xe000, 0x10000), r.randrange(0x10000, 0x110000)] if r.random() < .3 else [65])) for _ in range(size() // 3)).encode()
    b = bytearray(b)
    if b and r.random() < .7: b[r.randrange(len(b))] = r.choice([0x80, 0xc0, 0xe0, 0xed, 0xa0, 0xf4, 0x90, 0xff, r.randrange(256)])
    if r.random() < .3: b = b[:r.randrange(len(b) + 1)]
    try: bytes(b).decode(); want = len(b)
    except UnicodeDecodeError as e: want = e.start
    assert call("canary_utf8", Memory("u8", list(b)), len(b)) == want
@test
def hex_write():
    n = size(); a = u8(n); m = Memory("u8", [0] * 2 * n); call("canary_hex_write", Memory("u8", a), n, m); assert m.bytes() == binascii.hexlify(bytes(a))
@test
def hex_read():
    n = size(); a = u8(n); t = bytearray(binascii.hexlify(bytes(a)));  t = bytearray(bytes(t).upper()) if r.random() < .3 else t; good = True
    if n and r.random() < .5: c = r.randrange(256); k = r.randrange(2 * n); t[k] = c; good = chr(c) in "0123456789abcdefABCDEF" and c < 128
    m = Memory("u8", [0] * n); assert call("canary_hex_read", Memory("u8", list(t)), n, m) == good
    if good: assert m.bytes() == bytes.fromhex(t.decode())
@test
def base64_write():
    n = size(); a = u8(n); k = (4 * n + 8 + 2) // 3 + r.randrange(3); m = Memory("u8", [0] * k); v = call("canary_base64_write", Memory("u8", a), n, m, k); assert m.bytes()[:v] == base64.b64encode(bytes(a))
@test
def base64_read():
    a = bytes(u8(size())); t = bytearray(base64.b64encode(a))
    if t and r.random() < .6: t[r.randrange(len(t))] = r.choice(b"=+/A9z- \n\x80\xff")
    if r.random() < .2: t = t[:r.randrange(len(t) + 1)]
    n = len(t); k = (3 * n + 3) // 4; m = Memory("u8", [0] * k); v = call("canary_base64_read", Memory("u8", list(t)), n, m, k)
    try: w = base64.b64decode(bytes(t), validate=True); w = w if base64.b64encode(w) == t else None
    except binascii.Error: w = None
    assert (v == -1) if w is None else (v == len(w) and m.bytes()[:v] == w), (t, v, w)
@test
def number_read():
    v = r.choice([r.randrange(10), r.randrange(2**64), 2**64 - 1, 2**64, 2**64 + r.randrange(9), r.randrange(10**21)]); t = b"0" * r.randrange(3) + str(v).encode() + r.choice([b"", b" ", b"x9", b"/"]) if r.random() < .9 else r.choice([b"", b"-1", b"a"])
    m = Memory("u64", [77]); k = call("canary_number_read", Memory("u8", list(t)), len(t), m); d = len(t) - len(t.lstrip(b"0123456789"))
    if d == 0 or int(t[:d]) >= 2**64: assert k == 0 and m.list() == [77]
    else: assert k == d and m.list() == [int(t[:d])]
@test
def number_write():
    v = r.choice([0, 9, 10, 2**64 - 1, r.randrange(2**64), r.randrange(10 ** r.randrange(1, 20))]); m = Memory("u8", [0] * 20); k = call("canary_number_write", v, m); assert m.bytes()[:k] == str(v).encode()
def value(deep):
    k = r.randrange(7 if deep < 5 else 5)
    if k == 0: return r.choice([True, False, None])
    if k == 1: return r.randrange(-10**r.randrange(1, 17), 10**9)
    if k == 2: return r.uniform(-1, 1) * 10 ** r.randrange(-30, 30)
    if k < 5: return "".join(r.choice('ab"\\\n/ é😀\x01') for _ in range(r.randrange(6)))
    if k == 5: return [value(deep + 1) for _ in range(r.randrange(5))]
    return {str(i) + r.choice(['', '"', 'é']): value(deep + 1) for i in range(r.randrange(5))}
@test
def json_():
    v = value(0); t = json.dumps(v, ensure_ascii=r.random() < .5, indent=r.choice([None, None, 1])).encode(); t = bytearray(t)
    if r.random() < .5 and t:
        for _ in range(r.randrange(1, 3)):
            k = r.randrange(len(t)); w = r.randrange(3)
            if w == 0: t[k] = r.choice(b'{}[],:"\\ue0-+.1tfn \x00\x1f')
            elif w == 1: del t[k]
            else: t.insert(k, r.choice(b'{}[],:"\\u0-1 '))
            if not t: break
    def strict(s):
        def no(x): raise ValueError(x)
        return json.loads(s, parse_constant=no)
    try: want = strict(bytes(t).decode("utf-8", "surrogateescape")); good = True
    except (ValueError, RecursionError): good = False
    # Duplicate names are allowed by the grammar and kept here, so compare with pairs.
    room = len(t) + 1; m = Memory("u32", [0] * 4 * room); k = call("canary_json", Memory("u8", list(t)), len(t), m, room)
    assert (k > 0) == good, (bytes(t), k, good)
    if not good: return
    e = m.list(); s = bytes(t)
    pairs = json.loads(s.decode("utf-8", "surrogateescape"), object_pairs_hook=lambda p: ("object", p))
    def read(i):
        kind, a, b, after = e[4 * i:4 * i + 4]
        if kind > 2: return {3: lambda: json.loads('"' + s[a:b].decode("utf-8", "surrogateescape") + '"'), 4: lambda: json.loads(s[a:b]), 5: lambda: True, 6: lambda: False, 7: lambda: None}[kind](), after
        j = i + 1; items = []
        while j < after: x, j = read(j); items.append(x)
        assert s[a] == b"\0{["[kind] and s[b - 1] == b"\0}]"[kind]
        return (("object", list(zip(items[::2], items[1::2]))) if kind == 1 else items), after
    x, after = read(0)
    assert after == k and x == pairs, (s, x, pairs)
    small = Memory("u32", [0] * 4 * (k - 1)); assert call("canary_json", Memory("u8", list(t)), len(t), small, k - 1) == -len(t) - 2
@test
def sha256_blocks():
    n = size(); a = bytes(u8(n)); s = Memory("u32", [0] * 8); call("canary_sha256_start", s); whole = n // 64
    f = r.choice([x for x in ("canary_sha256_blocks", "canary_sha256_blocks_ni") if x in names and ("ni" not in x or "sha_ni" in open("/proc/cpuinfo").read())])
    call(f, s, Memory("u8", list(a[:64 * whole])), whole); out = Memory("u8", [1] * 128)
    k = call("canary_sha256_end", Memory("u8", list(a[64 * whole:])), n % 64, n, out); call(f, s, Memory("u8", out.list()[:64 * k]), k); seen.update([f, "canary_sha256_start", "canary_sha256_end"])
    assert b"".join(struct.pack(">I", x) for x in s.list()) == hashlib.sha256(a).digest()
def crc(c, b):
    c ^= 0xffffffff
    for x in b:
        c ^= x
        for _ in range(8): c = c >> 1 ^ (0x82f63b78 if c & 1 else 0)
    return c ^ 0xffffffff
assert crc(0, b"123456789") == 0xe3069283
@test
def crc32c():
    a = u8(size() % 300); k = r.randrange(len(a) + 1); v = call("canary_crc32c", 0, Memory("u8", a[:k]), k); assert call("canary_crc32c", v, Memory("u8", a[k:]), len(a) - k) == crc(0, a)
hashes = {}
@test
def hash_():
    a = u8(r.randrange(40)); s = r.randrange(3); v = call("canary_hash", Memory("u8", a), len(a), s); k = (bytes(a), s); assert hashes.setdefault(v, k) == k, "two texts, one number"
    assert v == call("canary_hash", Memory("u8", a), len(a), s)
def sort(t, bits):
    def f():
        n = size(); w = r.choice([4, 9, 17, bits]); a = [r.randrange(2**w) for _ in range(n)]; m = Memory(t, a); call("canary_sort_" + t, m, n, Memory(t, [0] * n)); assert m.list() == sorted(a)
    f.__name__ = "sort_" + t; return f
test(sort("u32", 32)); test(sort("u64", 64))
@test
def order_u32():
    n = size(); a = u32(n, r.choice([5, 2**32])); m = Memory("u32", [0] * n); call("canary_order_u32", Memory("u32", a), n, m, Memory("u64", [0] * 2 * n)); assert m.list() == sorted(range(n), key=lambda i: a[i])
@test
def map_put():
    c = r.choice([0, 1, 2, 7, 64, 100]); E = 2**64 - 1; keys, values = Memory("u64", [E] * c), Memory("u64", [0] * c); want = {}; few = [r.randrange(2**64 - 1) for _ in range(c + 3)] + [E]
    seen.update(["canary_map_find", "canary_map_drop"])
    for _ in range(3 * c + 5):
        k = r.choice(few); p = call("canary_map_find", keys, c, k); assert (p < c) == (k in want)
        if p < c: assert keys.list()[p] == k and values.list()[p] == want[k]
        if p < c and r.random() < .5: call("canary_map_drop", keys, values, c, p); del want[k]; continue
        v = r.randrange(2**64); q = call("canary_map_put", keys, values, c, k, v)
        if k == E or (k not in want and len(want) == c): assert q == c
        else: want[k] = v; assert keys.list()[q] == k and values.list()[q] == v
    assert sorted(k for k in keys.list() if k != E) == sorted(want)
@test
def where_u32():
    n = size(); a = u32(n, r.choice([9, 2**32])); l, h = r.choice([0, 3, 2**31, 2**32 - 1]), r.choice([0, 5, 2**31 + 5, 2**32 - 1]); m = Memory("u32", [0] * n); k = call("canary_where_u32", Memory("u32", a), n, l, h, m); assert m.list()[:k] == [i for i in range(n) if l <= a[i] < h]
@test
def take_u32():
    n, k = size(), size(); a = u32(n); w = u32(k, max(n, 1) + r.choice([0, 0, 1])); m = Memory("u32", [0] * k); v = call("canary_take_u32", Memory("u32", a), n, Memory("u32", w), k, m); good = next((i for i, x in enumerate(w) if x >= n), k); assert v == good and m.list()[:v] == [a[i] for i in w[:v]]
@test
def sum_by_u32():
    n, g = size(), r.randrange(1, 20); a = u32(n); w = u32(n, g + r.choice([0, 0, 1])); s = [r.randrange(99) for _ in range(g)]; m = Memory("u64", s); v = call("canary_sum_by_u32", Memory("u32", a), Memory("u32", w), n, m, g); good = next((i for i, x in enumerate(w) if x >= g), n)
    for i in range(good): s[w[i]] += a[i]
    assert v == good and m.list() == s
@test
def join_u32():
    n, k = size() % 60, size() % 60; few = r.choice([5, 99]); a, b = sorted(u32(n, few)), sorted(u32(k, few)); want = [(i, j) for i in range(n) for j in range(k) if a[i] == b[j]]; room = r.choice([len(want), len(want) + 3, len(want) // 2]); m = Memory("u32", [0] * 2 * room)
    v = call("canary_join_u32", Memory("u32", a), n, Memory("u32", b), k, m, room); l = m.list(); assert v == min(room, len(want)) and list(zip(l[::2], l[1::2]))[:v] == want[:v]
def lives(n): return [x for _ in range(n) for a in [r.randrange(-9, 9)] for x in (a, a + r.randrange(9))]
@test
def alive():
    n = size(); l = lives(n); t = r.randrange(-9, 18); m = Memory("u32", [0] * n); k = call("canary_alive", Memory("i64", l), n, t, m); assert m.list()[:k] == [i for i in range(n) if l[2 * i] <= t < l[2 * i + 1]]
@test
def within():
    n = size() % 300; l = lives(n); t = r.randrange(-9, 18); p = [float(x) for _ in range(n) for x in [r.randrange(9) for _ in range(3)] + [r.randrange(1, 4) for _ in range(3)]]; b = [float(x) for x in [r.randrange(9) for _ in range(3)] + [r.randrange(1, 9) for _ in range(3)]]; m = Memory("u32", [0] * n)
    k = call("canary_within", Memory("f32", p), Memory("i64", l), n, Memory("f32", b), t, m); assert m.list()[:k] == [i for i in range(n) if l[2 * i] <= t < l[2 * i + 1] and all(p[6 * i + j] < b[j] + b[j + 3] and b[j] < p[6 * i + j] + p[6 * i + j + 3] for j in range(3))]
@test
def links():
    seen.update(["canary_layers", "canary_reach"]); n = r.choice([1, 2, 7, 60]); m = r.randrange(3 * n); down = r.random() < .6
    e = [(a, b) for a, b in ((r.randrange(n), r.randrange(n)) for _ in range(m)) if a < b or not down]; m = len(e)
    first, to = Memory("u32", [9] * (n + 1)), Memory("u32", [0] * m); src, dst = [a for a, _ in e], [b for _, b in e]
    if m and r.random() < .1: assert call("canary_links", Memory("u32", src), Memory("u32", dst[:-1] + [n]), m, first, n, to) == 0; return
    assert call("canary_links", Memory("u32", src), Memory("u32", dst), m, first, n, to) == 1; f, l = first.list(), to.list(); assert [l[f[i]:f[i + 1]] for i in range(n)] == [[b for a, b in e if a == i] for i in range(n)]
    layer, order = Memory("u32", [7] * n), Memory("u32", [7] * n); k = call("canary_layers", first, n, to, m, layer, order)
    want = {}; left = set_(range(n)); k_ = 0
    while True:
        now = [v for v in left if not any(b == v and a in left for a, b in e)]
        if not now: break
        for v in now: want[v] = k_
        left -= set_(now); k_ += 1
    assert k == len(want) and layer.list() == [want.get(v, 2**32 - 1) for v in range(n)], (e, layer.list(), want)
    o = order.list()[:k]; place = {v: i for i, v in enumerate(o)}; assert sorted(o) == sorted(want) and all(place[a] < place[b] for a, b in e if a in place and b in place)
    start = r.randrange(n); D = 2**32 - 1; dist = Memory("u32", [0 if v == start else D for v in range(n)]); k = call("canary_reach", first, n, to, m, dist, Memory("u32", [0] * n)); w = {start: 0}; edge = [start]
    while edge: edge = [b for a in edge for x, b in e if x == a and b not in w and not w.update({b: w[a] + 1})]
    assert k == len(w) and dist.list() == [w.get(v, D) for v in range(n)]
@test
def place():
    n = size() % 200; la, g = u32(n, 9), u32(n, 3); m = Memory("f32", [0.] * 6 * n); call("canary_place", Memory("u32", la), Memory("u32", g), n, Memory("u32", [0] * n), m); p = m.list(); p = [tuple(p[6 * i:6 * i + 3]) for i in range(n)]
    assert all(p[i][1] == 2 * la[i] and p[i][2] == 2 * g[i] for i in range(n)) and (n < 10 or len(set_(p)) == n)
@test
def add():
    seen.update("canary_" + x for x in ("next", "try_lock", "unlock", "ring_put", "ring_take", "queue_start", "queue_put", "queue_take"))
    m = Memory("u64", [5]); assert call("canary_add", m, 2**64 - 3) == 5 and m.list() == [2]
    m = Memory("u64", [0]); n, s = r.randrange(30), r.randrange(1, 9); got = [call("canary_next", m, s, n) for _ in range(40)]; assert got == [min(i * s, n) if i * s < n else n for i in range(40)]
    m = Memory("u64", [5]); assert [call("canary_next", m, 2**64 - 3, 10) for _ in range(3)] == [5, 10, 10], "the count went around, and a piece was given out twice"
    m = Memory("u32", [0]); assert [call("canary_try_lock", m) for _ in range(3)] == [1, 0, 0]; call("canary_unlock", m); assert call("canary_try_lock", m) == 1
    for put, take, w, more in (("ring_put", "ring_take", 1, ()), ("queue_put", "queue_take", 2, (3,))):
        c = r.choice([1, 2, 8]) if w == 1 else r.choice([2, 8]); at, cells, out, want = Memory("u64", [0] * 9), Memory("u64", [0] * w * c), Memory("u64", [0]), []
        if w == 2: call("canary_queue_start", at, cells, c)
        for _ in range(60):
            if r.random() < .5: v = r.randrange(2**64); assert call("canary_" + put, at, cells, c, v, *more) == (len(want) < c); want += [v] if len(want) < c else []
            else:
                k = call("canary_" + take, at, cells, c, out, *more); assert k == bool(want)
                if k: assert out.list() == [want.pop(0)]
# What a function cannot do right its contract has to refuse: a queue with one cell loses what is in it, a step of 0 gives the
# same piece to everybody, and after a whole block there is no room for the closing 1.
if far is None:
    for name, args in (("canary_queue_start", [{"zero": 9}, {"zero": 2}, 1]), ("canary_queue_put", [{"zero": 9}, {"zero": 2}, 1, 5, 3]), ("canary_queue_take", [{"zero": 9}, {"zero": 2}, 1, {"zero": 1}, 3]), ("canary_next", [[0], 0, 9]), ("canary_sha256_end", [{"zero": 64}, 64, 64, {"zero": 128}]), ("canary_sha256_end", [{"zero": 1}, 1, str(2**61), {"zero": 128}])):
        p = subprocess.run([canary, "call", module, name, json.dumps(args)], capture_output=True, text=True); assert p.returncode and "what the contract needs" in p.stderr, (name, args, p.stdout, p.stderr)
missing = names - seen
print(f"{len(seen & names)} functions, {rounds} rounds each: all answers right" + (f"; without a test: {sorted(missing)}" if missing else ""))
sys.exit(bool(missing))
