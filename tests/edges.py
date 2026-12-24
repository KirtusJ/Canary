#!/usr/bin/env python3
"""The edges of ordinary use: numbers at the ends of their range, misspelled words, headers, exit statuses. Nothing here is an attack.
usage: edges.py CANARY     needs gcc; uses g++ and clang where they are there. --list names every check"""
import json, os, shutil, subprocess, sys, tempfile
C = os.path.abspath(sys.argv[1]); d = tempfile.mkdtemp(); count = 0; wrong = []; here = os.path.dirname(os.path.abspath(__file__))
FLAGS = '-O2 -ffreestanding -ffunction-sections -fno-stack-protector -fno-jump-tables -fno-ipa-ra -fno-tree-loop-distribute-patterns'.split() + (['-fcf-protection=none', '-mno-red-zone'] if os.uname().machine == 'x86_64' else ['-ffixed-x18'])
def ok(x, what, seen=''):
    global count
    count += 1
    if '--list' in sys.argv: print('right' if x else 'WRONG', what)
    if not x: wrong.append(what); print('WRONG:', what, '|', str(seen)[:300])
def run(*a, **k):
    p = subprocess.run([C, *a], capture_output=True, text=True, timeout=120, **k)
    return p.returncode, p.stdout, p.stderr
def no_constant(x): raise ValueError(x)
def strict(t):
    try: return json.loads(t, parse_constant=no_constant)
    except ValueError: return t
def file(name, text): open(f'{d}/{name}', 'w').write(text if isinstance(text, str) else json.dumps(text)); return f'{d}/{name}'
def contracts(*f): return {'functions': list(f)}

T = {'u8': 'uint8_t', 'u16': 'uint16_t', 'u32': 'uint32_t', 'u64': 'uint64_t', 'i8': 'int8_t', 'i16': 'int16_t', 'i32': 'int32_t', 'i64': 'int64_t', 'f32': 'float', 'f64': 'double'}
source = '#include <stdint.h>\n#include <stddef.h>\n'
for t, c in T.items(): source += f'{c} same_{t}({c} x) {{ return x; }}\nvoid copy_{t}({c} *a, const {c} *b, size_t n) {{ for (size_t i = 0; i < n; i++) a[i] = b[i]; }}\n'
source += '''double over(double a, double b) { return a / b; }
void clear(uint32_t *a, size_t n) { for (size_t i = 0; i < n; i++) a[i] = 0; }
void past(uint32_t *a, size_t n) { for (size_t i = 0; i <= n; i++) a[i] = 0; }
uint32_t last(const uint32_t *a, size_t n) { return a[n - 1]; }
uint32_t next(const uint32_t *a, size_t n) { return a[n]; }
void forever(uint32_t n) { while (n) __asm__ volatile(""); }
uint32_t many(uint32_t a, uint32_t b, uint32_t c, uint32_t e, uint32_t f, uint32_t g, uint32_t h, uint32_t i, uint32_t j) { return a + j; }
void scale(uint32_t *a, size_t n, uint32_t scale) { for (size_t i = 0; i < n; i++) a[i] *= scale; }
void words(uint32_t *a, size_t n, uint32_t b, uint32_t c) { for (size_t i = 0; i < n; i++) a[i] = b + c; }
'''
file('f.c', source); subprocess.run(['gcc', *FLAGS, '-c', f'{d}/f.c', '-o', f'{d}/f.o'], check=True); O = f'{d}/f.o'
memory = [['a', 'write u32[n]'], ['n', 'size']]
all_ = contracts(*[{'name': f'same_{t}', 'in': [['x', t]], 'out': t} for t in T], *[{'name': f'copy_{t}', 'in': [['a', f'write {t}[n]'], ['b', f'read {t}[n]'], ['n', 'size']]} for t in T],
    {'name': 'over', 'in': [['a', 'f64'], ['b', 'f64']], 'out': 'f64'}, {'name': 'clear', 'in': memory})
J = file('all.json', all_); M = f'{d}/all.canary'
s, o, e = run('adopt', O, J, '-o', M); ok(s == 0, 'everything for this test is accepted', o + e)
def call(name, args, m=M, said=J):
    s, o, e = run('call', m, name, args if isinstance(args, str) else json.dumps(args), *(['--contracts', said] if said else []))
    return s, strict(o) if s == 0 else o, e

# --- numbers go in and come out as they are
for t in T:
    if t[0] == 'f': continue
    w = int(t[1:]); low, high = (0, 2 ** w - 1) if t[0] == 'u' else (-2 ** (w - 1), 2 ** (w - 1) - 1)
    say = lambda v: str(v) if abs(v) >= 2 ** 53 else v
    for v in {low, high, 0, 1, low + 1, high - 1}:
        s, r, e = call(f'same_{t}', [say(v)]); ok(s == 0 and r == {'result': say(v)}, f'{t}: {v} comes back as a result', (r, e))
    for v in (low - 1, high + 1):
        s, r, e = call(f'same_{t}', [say(v)]); ok(s == 2 and str(low) in e and str(high) in e, f'{t}: {v} does not fit and is refused with the range', (s, r, e))
        s, r, e = call(f'copy_{t}', [{'zero': 1}, [say(v)], 1]); ok(s == 2 and 'b: element 0' in e, f'{t}: {v} in memory does not fit and is refused with its place', (s, r, e))
    l = [say(v) for v in (low, high, 0, 1)]
    s, r, e = call(f'copy_{t}', [{'zero': 4}, l, 4]); ok(s == 0 and r == {'a0': l}, f'{t}: the ends of the range come back from memory', (r, e))
    s, r, e = call(f'copy_{t}', [{'zero': 1}, [1.5], 1]); ok(s == 2 and 'no whole number' in e, f'{t}: 1.5 is refused', (s, r, e))
for t in ('f32', 'f64'):
    for l in ([1, 2, 3], [1, 2.5], [2.5, 1], [-1, 0.5], [0.0, -0.0], ['NaN', 'Infinity', '-Infinity', 1], []):
        s, r, e = call(f'copy_{t}', [{'zero': len(l)}, l, len(l)]); ok(s == 0 and isinstance(r, dict) and repr(r['a0']) == repr([float(x) if not isinstance(x, str) else x for x in l]), f'{t}: {l} comes back from memory', (r, e))
    s, r, e = call(f'copy_{t}', [{'zero': 2}, {'fractions': [1, 2]}, 2]); ok(s == 0 and r == {'a0': [1, 2]}, f'{t}: fractions can be named', (r, e))
s, r, e = call('copy_u32', [{'zero': 2}, {'fractions': [1, 2]}, 2]); ok(s == 2 and 'no fractions' in e, 'fractions where the contract has none', (s, r, e))
for v in (0.1, 5e-324, 1.7976931348623157e308, 1e16, 123456789.125): s, r, e = call('same_f64', [v]); ok(s == 0 and r == {'result': v} and len(run('call', M, 'same_f64', json.dumps([v]))[1]) < 48, f'f64: {v} comes back, and short', (r, e))
s, r, e = call('same_f64', '[1e400]'); ok(s == 2 and 'too large' in e, 'f64: 1e400 is not infinity', (s, r, e))
s, r, e = call('same_f32', [1e300]); ok(s == 2 and 'too large for f32' in e, 'f32: 1e300 is refused', (s, r, e))
for a, b, x in ((1, 0, 'Infinity'), (-1, 0, '-Infinity'), (0, 0, 'NaN')): s, r, e = call('over', [a, b]); ok(s == 0 and r == {'result': x}, f'{a} / {b} is JSON', (r, e))
s, r, e = call('same_u64', '[9007199254740993]'); ok(s == 2 and 'as texts' in e, 'a number JSON may have rounded is refused', (s, r, e))
s, r, e = call('same_u64', '["9007199254740993"]'); ok(s == 0 and r == {'result': '9007199254740993'}, 'the same number as a text is exact', (r, e))
# --- the library brings its own contracts
for f, a, x in (('canary_sum_f64', [[1, 2, 3], 3], {'result': 6}), ('canary_sum_f64', [[1.5, 2, 3], 3], {'result': 6.5}), ('canary_dot_f32', [[1, 2], [3, 4], 2], {'result': 11}), ('canary_range_i32', [[-5, 3], 2, [0, 0]], {'a2': [-5, 3]}), ('canary_add_f32', [[1, 2], [1, 1], 2, 0.5], {'a0': [1.5, 2.5]})):
    s, r, e = call(f, a, 'std', None); ok(s == 0 and r == x and not e, f'std: {f} {a}', (r, e))
small = f'{d}/small one.canary'; run('pick', 'std', 'canary_sum_f64', '-o', small); s, r, e = call('canary_sum_f64', [[1, 2, 3], 3], small, None); ok(s == 0 and r == {'result': 6} and not e, 'a function of the library in another file', (s, r, e))
file('mine.c', '#include <stdint.h>\n#include <stddef.h>\nuint32_t canary_sum_u32(uint32_t a) { return a + 1; }\n'); subprocess.run(['gcc', *FLAGS, '-c', f'{d}/mine.c', '-o', f'{d}/mine.o'], check=True); mine = f'{d}/stdlike.canary'
run('adopt', f'{d}/mine.o', file('mine.json', contracts({'name': 'canary_sum_u32', 'in': [['a', 'u32']], 'out': 'u32'})), '-o', mine); s, r, e = call('canary_sum_u32', [6], mine, None); ok(s == 0 and r == {'result': 7}, 'your own function with a name of the library', (s, r, e))
# --- a module alone does not know what its memory holds, and says so
s, r, e = call('copy_f64', [{'zero': 2}, [1, 2], 2], said=None); ok(s == 0 and '--contracts' in e, 'whole numbers for a module without contracts: a note', (r, e))
s, r, e = call('copy_f64', [{'zero': 2}, [1, 2.5], 2], said=None); ok(s == 0 and '--contracts' in e, 'the note names what is open', (r, e))
for t, b in (('i8', -5), ('i16', -300), ('i32', -70000), ('i64', -5)):
    s, r, e = call(f'copy_{t}', [{'zero': 2}, [b, 3], 2], said=None); ok(s == 0 and '--contracts' in e and 'a0' in e, f'{t}: an array shown without its sign: a note', (r, e))
s, r, e = call('copy_u8', [{'zero': 2}, [5, 3], 2], said=None); ok(s == 0 and not e, 'bytes without a sign in sight: no note', (r, e))
s, r, e = call('over', [1, 2], said=None); ok(s == 0 and not e, 'no note where nothing is open', (r, e))
s, r, e = call('clear', [[1], 1], said=file('other.json', contracts({'name': 'clear', 'in': [['a', 'write u32[2*n]'], ['n', 'size']]}))); ok(s == 2 and 'not the one in the module' in e, 'a contract that is not the one in the module', (s, r, e))
s, r, e = call('clear', [[1]]); ok(s == 2 and '(a, n)' in e, 'the message names the arguments', (s, r, e))
s, r, e = call('clear', [[1], 2]); ok(s == 1 and 'contract' in e, 'too little memory is refused, status 1', (s, r, e))

# --- a word that means nothing is a mistake
good = {'name': 'clear', 'in': memory}
for more, near in (({'end': True}, 'ends'), ({'need': ['n <= 5']}, 'needs'), ({'Needs': ['n <= 5']}, 'needs'), ({'gives ': []}, 'gives'), ({'fact': []}, 'facts'), ({'piece': 'n'}, 'pieces'), ({'Out': 'size'}, 'out'), ({'args': []}, 'about'),
                   ({'ends': 'true'}, 'without quotes'), ({'ends': 1}, 'true or false'), ({'given': 'true'}, 'true or false'), ({'out': 64}, 'out is a text'), ({'pieces': True}, 'pieces is a text'), ({'facts': 'r7 >= 1'}, 'facts is a list'), ({'facts': [{'at': 0, 'fact': 'r7 >= 1', 'when': 1}]}, 'no "when"'), ({'facts': [{'at': 0, 'fact': 'r99 >= 1'}]}, 'r99'), ({'gives': ['result >= 0']}, 'no "out"')):
    s, o, e = run('adopt', O, file('x.json', contracts({**good, **more}))); ok(s == 2 and near in e and 'clear' in e, f'contract with {json.dumps(more)}', (s, o, e))
s, o, e = run('adopt', O, file('x.json', {**contracts(good), 'needs': ['n <= 5']})); ok(s == 2 and '"needs"' in e, 'needs beside functions', (s, o, e))
s, o, e = run('adopt', O, file('x.json', contracts({**good, 'out': None, 'needs': None}))); ok(s == 0, 'null is the same as nothing', (s, o, e))
s, o, e = run('adopt', O, file('x.json', contracts())); ok(s == 2 and 'no function' in e, 'contracts without a function', (s, o, e))
for n in ('', '2nd', 'my factor', 'a-b', 'result', 'n'): s, o, e = run('adopt', O, file('x.json', contracts({'name': 'clear', 'in': memory + [[n, 'u32']]}))); ok(s == 2 and 'clear' in e and json.dumps(n)[1:-1] in e, f'an input called {n!r}', (s, o, e))
for n in ('scale.part.0', 'größe', 'x' * 65): s, o, e = run('adopt', O, file('x.json', contracts(good, {'name': n, 'in': []}))); ok(s == 2 and '64 letters' in e and 'accepted' not in o, f'a function called {n[:12]}', (s, o, e))
for t, near in (('{"functions":[{"name":"clear",}]}', 'column 31'), ('{"functions":[\n{"name":"clear" // the loop\n}]}', 'line 2'), ('{"functions":[]', 'too early'), ('{"functions":[{"name":"x","name":"y"}]}', 'stands here twice'), ('{"functions":[{"name"}]}', 'a value is missing')): s, o, e = run('adopt', O, file('x.json', t)); ok(s == 2 and near in e, f'broken JSON: {near}', (s, o, e))
for n, near in (('1 <= n <= 5', 'one comparison'), ('n <= 0x10', '0x10 cannot stand'), ('2*(n+1) <= 8', 'cannot stand')): s, o, e = run('adopt', O, file('x.json', contracts({**good, 'needs': [n]}))); ok(s == 2 and near in e, f'needs {n}', (s, o, e))

for n in (['1 <= 0'], ['n >= 5', 'n <= 4'], ['n < 0'], ['n > 18446744073709551615']): s, o, e = run('adopt', O, file('x.json', contracts({**good, 'needs': n}))); ok(s == 2 and 'no input can keep' in e, f'a contract nobody can keep: {n}', (s, o, e))
for n in (['n >= 5', 'n <= 6'], ['n >= 1', 'n <= 18446744073709551615']): s, o, e = run('adopt', O, file('x.json', contracts({**good, 'needs': n}))); ok(s == 0, f'a contract that is only narrow: {n}', (s, o, e))

# --- a refusal says what to do, and takes nothing away
for f, near in (({'name': 'past', 'in': memory}, '1 >= 0'), ({'name': 'last', 'in': [['a', 'read u32[n]'], ['n', 'size']], 'out': 'u32'}, 'n >= 1'), ({'name': 'next', 'in': [['a', 'read u32[n]'], ['n', 'size']], 'out': 'u32'}, 'beyond'),
                ({'name': 'many', 'in': [[x, 'u32'] for x in 'abcefghij'], 'out': 'u32'}, 'at most'), ({'name': 'forever', 'in': [['n', 'u32']], 'ends': True}, 'always ends')):
    s, o, e = run('adopt', O, file('x.json', contracts(f))); ok(s == 1 and near in o, f'{f["name"]} is refused with "{near}"', (s, o, e))
s, o, e = run('adopt', O, file('x.json', contracts({'name': 'past', 'in': memory, 'facts': [{'at': '0x1', 'fact': 'n >= 1'}]}))); ok(s == 1 and 'The fact at 0x1 was not used' in o, 'a fact at a place where no jump arrives', (s, o, e))
s, o, e = run('adopt', O, file('x.json', contracts({'name': 'absent', 'in': [], 'optional': True})), '-o', f'{d}/absent.canary'); ok(s == 0 and 'was not written' in o and not os.path.exists(f'{d}/absent.canary'), 'nothing to adopt, nothing written, and it is said', (s, o, e))
keep = f'{d}/keep.canary'; shutil.copy(M, keep); before = open(keep, 'rb').read()
s, o, e = run('adopt', O, file('x.json', contracts({'name': 'past', 'in': memory})), '-o', keep); ok(s == 1 and open(keep, 'rb').read() == before and 'not written' in e, 'a refusal leaves the module that was there', (s, o, e))
for a, near in ((['adopt', '/nowhere.o', J], 'nowhere'), (['check'], 'needs a module'), (['check', '/nowhere'], 'nowhere'), (['call', 'std', 'nothing'], 'no function'), (['call', 'std', 'canary_sum_u32', '[[1],1]', '7'], 'too many'), (['header', J, J], 'too many'), (['nothing'], 'no such command'), (['object', M, '-o', f'{d}/x.asm'], '.s')):
    s, o, e = run(*a); ok(s == 2 and near in e, f'{" ".join(a[:1] + a[2:])[:40]}: status 2', (s, o, e))
for a in ('version', '--version', '-V'): s, o, e = run(a); ok(s == 0 and o.startswith('canary '), a, (s, o, e))
for a in (['--help'], ['adopt', '--help'], ['header', '-h']): s, o, e = run(*a); ok(s == 0 and 'canary adopt' in o, ' '.join(a), (s, o, e))
if os.path.exists('/dev/full'):
    for a in (['version'], ['header', 'std'], ['show', 'std']): p = subprocess.run([C, *a], stdout=open('/dev/full', 'w'), stderr=subprocess.PIPE, text=True); ok(p.returncode == 2 and 'cannot be written' in p.stderr and 'panicked' not in p.stderr, f'{a[0]} on a full disk', (p.returncode, p.stderr))
s, o, e = run('filter', 'std', 'canary_sort_u32', input=''); ok(s == 2 and '"' not in e, 'filter with a function that is none', (s, o, e))
same = {run('adopt', O, J, '-o', f'{d}/{i}.canary')[0] or open(f'{d}/{i}.canary', 'rb').read() for i in range(3)}; ok(len(same) == 1 and 0 not in same, 'three times the same input, the same module')

# --- whatever adopt takes, C and C++ take the header
odd = contracts({'name': 'words', 'about': 'sum */ of int /* and\nmore', 'in': [['int', 'write u32[to]'], ['to', 'size'], ['new', 'u32'], ['uint32_t', 'u32']], 'pieces': 'to'}, {'name': 'clear', 'in': [['bool', 'write u32[from]'], ['from', 'size']], 'pieces': 'from'},
    {'name': 'copy_u32', 'in': [['to', 'write u32[n]'], ['from', 'read u32[n]'], ['n', 'size']], 'pieces': 'n'}, {'name': 'scale', 'in': [['a', 'write u32[n]'], ['n', 'size'], ['scale', 'u32']], 'pieces': 'n'}, {'name': 'same_u8', 'in': [['linux', 'u8']], 'out': 'u8'}, {'name': 'same_f64', 'in': [['NULL', 'f64']], 'out': 'f64'}, {'name': 'same_f32', 'in': [['offsetof', 'f32']], 'out': 'f32'}, {'name': 'past', 'in': [['größe', 'write u32[n+1]'], ['n', 'size']], 'needs': ['n <= 1000']})
X = file('odd.json', odd); s, o, e = run('adopt', O, X, '-o', f'{d}/odd.canary'); ok(s == 0, 'odd names are accepted', (o, e))
s, o, e = run('header', X, '-o', f'{d}/odd.h'); ok(s == 0 and not o and os.path.exists(f'{d}/odd.h'), 'header -o writes a file', (s, o[:80], e)); run('object', f'{d}/odd.canary', '-o', f'{d}/odd.o')
if not os.path.exists(f'{d}/odd.h'): open(f'{d}/odd.h', 'w').write(o)
s, o, e = run('header', 'std'); file('std.h', o)
use = '#include "odd.h"\n#include "std.h"\nint main(void) { uint32_t a[8] = {9, 9, 9, 9, 9, 9, 9, 9}; words_part(a, 2, 3, 2, 6); clear_part(a, 3, 5); uint32_t b[8]; copy_u32_part(b, a, 1, 7); uint32_t c[2] = {2, 3}; scale_part(c, 5, 1, 2); return c[0] == 2 && c[1] == 15 && b[2] == 5 &&  a[1] == 9 && a[2] == 5 && a[3] == 0 && a[4] == 0 && a[5] == 5 && a[6] == 9 && same_u8(200) == 200 && same_f64(0.5) == 0.5 ? 0 : 1; }\n'
file('use.c', use); file('use.cpp', use)
for cc, std, f in (('gcc', 'c11', 'use.c'), ('gcc', 'gnu17', 'use.c'), ('gcc', 'c2x', 'use.c'), ('clang', 'c11', 'use.c'), ('clang', 'c2x', 'use.c'), ('g++', 'c++11', 'use.cpp'), ('g++', 'gnu++20', 'use.cpp'), ('clang++', 'c++20', 'use.cpp')):
    if not shutil.which(cc): continue
    p = subprocess.run([cc, f'-std={std}', '-Wall', '-Wextra', '-Werror', f'-I{d}', f'{d}/{f}', f'{d}/odd.o', '-o', f'{d}/use'], capture_output=True, text=True)
    ok(p.returncode == 0 and subprocess.run([f'{d}/use']).returncode == 0, f'the header with {cc} -std={std}', p.stderr)
for n in ('main', 'size_t', 'bool', 'int'): s, o, e = run('header', file('x.json', contracts({'name': n, 'in': []}))); ok(s == 2 and n in e, f'a function {n} has no header', (s, o[:80], e))
s, o, e = run('header', file('x.json', contracts({'name': 'clear', 'in': memory, 'pieces': 'n'}, {'name': 'clear_part', 'in': []}))); ok(s == 2 and 'clear_part' in e, 'a function with the name of a part', (s, o[:80], e))
os.makedirs(f'{d}/one'); os.makedirs(f'{d}/two')
for n, f in (('one', 'same_u8'), ('two', 'same_u16')): t = f[5:]; json.dump(contracts({'name': f, 'in': [['x', t]], 'out': t}), open(f'{d}/{n}/api.json', 'w')); open(f'{d}/{n}/api.h', 'w').write(run('header', f'{d}/{n}/api.json')[1])
file('both.c', '#include "one/api.h"\n#include "two/api.h"\nint main(void) { return same_u8(1) + same_u16(1); }\n')
p = subprocess.run(['gcc', '-Wall', '-Werror', f'-I{d}', '-c', f'{d}/both.c', '-o', f'{d}/both.o'], capture_output=True, text=True); ok(p.returncode == 0, 'two headers of the same name in one program', p.stderr)

# --- the same through the tool server, and code from Emperor
def ask(lines, *a):
    p = subprocess.run([C, 'mcp', *a], input='\n'.join(json.dumps({'jsonrpc': '2.0', 'id': i, 'method': 'tools/call', 'params': {'name': t, 'arguments': x}}) for i, (t, x) in enumerate(lines)) + '\n', capture_output=True, text=True, timeout=60)
    r = [strict(l) for l in p.stdout.splitlines()]; return [(x['result']['isError'], strict(x['result']['content'][0]['text'])) if isinstance(x, dict) and 'result' in x else (True, x) for x in r] or [(True, p.stderr)] * len(lines)
r = ask([('call', {'name': 'canary_sum_f64', 'arguments': [[10, 20, 30], 3]}), ('call', {'name': 'canary_sum_u32', 'arguments': [[4294967296, 1], 2]}), ('call', {'name': 'canary_dot_f64', 'arguments': [[1e308, 1], [10, 1], 2]})])
ok(r[0] == (False, {'result': 60}), 'mcp: the sum of 10, 20 and 30', r[0]); ok(r[1][0] and 'not between' in str(r[1][1]), 'mcp: a number that does not fit', r[1]); ok(r[2] == (False, {'result': 'Infinity'}), 'mcp: infinity is JSON', r[2])
if os.uname().machine == 'x86_64':
    at_most = {'name': 'at_most', 'in': [['x', 'u32']], 'out': 'u32'}
    r = ask([('adopt', {'code': '83ff0b19c0f7d8c3', 'contracts': contracts(at_most)}), ('call', {'name': 'at_most', 'arguments': [10]}), ('call', {'name': 'at_most', 'arguments': [11]}), ('adopt', {'code': '83ff0', 'contracts': contracts({**at_most, 'name': 'odd'})}), ('adopt', {'contracts': contracts(at_most)})])
    ok(not r[0][0] and r[0][1]['reports'][0]['accepted'] and r[1] == (False, {'result': 1}) and r[2] == (False, {'result': 0}), "mcp: Emperor's first program as hexadecimal", r[:3]); ok(r[3][0] and 'hexadecimal' in str(r[3][1]), 'mcp: half a byte', r[3]); ok(r[4][0] and 'object or code' in str(r[4][1]), 'mcp: neither object nor code', r[4])
r = ask([('functions', {'find': 'copy_f64'}), ('call', {'name': 'copy_f64', 'arguments': [{'zero': 2}, [1, 2], 2]})], M, '--contracts', J); ok(r[0][1]['functions'][0].get('in') == [['a', 'write f64[n]'], ['b', 'read f64[n]'], ['n', 'size']] if isinstance(r[0][1], dict) else False, 'mcp: names and types of your own module', r[0]); ok(r[-1] == (False, {'a0': [1, 2]}), 'mcp: fractions of your own module', r[-1])
r = ask([('functions', {})], small); ok(isinstance(r[0][1], dict) and r[0][1]['functions'][0].get('in') == [['a', 'read f64[n]'], ['n', 'size']], 'mcp: the library in another file has names and types', r[0])
r = ask([('call', {'name': 'canary_sum_u32', 'arguments': [6]})], mine); ok(r[0] == (False, {'result': 7}), 'mcp: your own function with a name of the library', r[0])
r = ask([('call', {'name': 'copy_f64', 'arguments': [{'zero': 2}, [1, 2], 2]})], M); ok(isinstance(r[0][1], dict) and 'note' in r[0][1], 'mcp: a note where the kind is not known', r[0])

print(f'{count - len(wrong)} of {count} right')
sys.exit(len(wrong) > 0)
