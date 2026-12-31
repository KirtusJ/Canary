#!/usr/bin/env python3
"""Attacks on the form of a module, pages 1 and 2 of the rules: a bad one and a good one beside it for each sentence.
usage: forms.py FOLDER      writes NAME.bad.canary and NAME.good.canary and says what my reading thinks of them
A good one goes as far as it may, a bad one goes one step further, or does what the sentence forbids. The function inside does nothing."""
import hashlib, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import book, modules, walk; from rules import Refused, Sum
from walk import wn, wz
u8, u16, u32, u64, i8, i16, i32, i64, f32, f64 = (bytes([k]) for k in range(1, 11))
def s(c, *terms): return bytes([len(terms) // 2]) + wz(c) + b''.join(bytes([n]) + wz(a) for n, a in zip(terms[::2], terms[1::2]))
def memory(kind, element, length, below=None): return bytes([kind, element]) + length + (b'\0' if below is None else b'\1' + below)
def contract(inputs=(), result=u64, needs=(), gives=(), example=()):
    return bytes([len(inputs)]) + b''.join(inputs) + result + bytes([len(needs)]) + b''.join(needs) + bytes([len(gives)]) + b''.join(gives) + b''.join(map(wz, example))
NOTHING = {1: '31c0c3', 2: '00008052c0035fd6'}          # return 0
JUMP = {1: '31c0eb00c3', 2: '0000805201000014c0035fd6'}; TO = {1: 4, 2: 8}   # the same with a link before the end
FIRST = {1: '4889f8c3', 2: 'c0035fd6'}                  # return the first input
def answers(machine, code, head):
    """What my maker writes behind the claims of this function, with its links"""
    a = book.Attack(); a.tables = []; a.doors = []; h = book.Head(head); b = bytes.fromhex(code)
    m = modules.explain({1: 'x86-64', 2: 'arm64'}[machine], a, b, [(0, len(b), h)], walk.up(len(b), 64))[0]
    D, F, T, L, nc, nd, nn, nm = struct.unpack('<8I', m[8:40]); at = 64 + 16 * F + 8 * L; row = struct.unpack_from('<4I', m, 64); links = [struct.unpack_from('<2I', m, 80 + 8 * i) for i in range(L)]
    notes = m[walk.up(walk.up(at, 64) + nc, 64):][:nn]; ends = [n for _, n in links[1:]]; read = walk.Bytes(notes, row[2]); return notes, row, links
class Module:
    """Everything can be said wrongly"""
    def __init__(m, machine=1, code=None, contracts=None, rest=None, names=None, doors=(), tables=(), data=b'', links=()):
        m.machine = machine; m.code = bytes.fromhex(code or NOTHING[machine]); m.contracts = contracts or [contract()]; m.places = [0]; m.rest = rest or [b'\0\0\0\0\0']; m.doors = list(doors); m.tables = list(tables); m.data = data
        m.names = names; m.links = [list(links)]; m.after = b''; m.layout = 0; m.six = b'\0\0'; m.forty = bytes(24); m.magic = b'CN02'; m.gap = {}; m.end = b''; m.first = None; m.off = {}; m.count = {}; m.more_names = b''
    def write(m):
        notes = b''; D, F, T = len(m.doors), len(m.contracts), len(m.tables); doors = []; cs = []; rows = []; links = []
        for d in m.doors: doors.append(len(notes)); notes += d
        for c in m.contracts: cs.append(len(notes)); notes += c
        for i in range(F):
            rows.append([m.places[i], cs[i], len(notes), len(links) if m.first is None else m.first[i]]); notes += m.rest[i]
            if i < len(m.links):
                for at, what, ans in m.links[i]: links.append([at, len(notes)]); notes += what
                notes += b''.join(a for _, _, a in m.links[i])
        notes += m.after; names = b''.join(m.names if m.names is not None else [bytes([1, 97 + i, 0]) for i in range(F)]) + m.more_names
        for (what, i, k), by in m.off.items(): {'row': rows, 'link': links}[what][i][k] += by
        n = [D, F, T, len(links), len(m.code), len(m.data), len(notes), len(names)]
        for k, v in m.count.items(): n[k] = v
        b = m.magic + bytes([m.machine, m.layout]) + m.six + struct.pack('<8I', *n) + m.forty + b''.join(struct.pack('<I', x) for x in doors) + b''.join(struct.pack('<4I', *r) for r in rows) + b''.join(struct.pack('<IIQII', *t) for t in m.tables) + b''.join(struct.pack('<2I', *l) for l in links)
        for k, part in enumerate((m.code, m.data, notes, names)):
            gap = bytearray(-len(b) % 64)
            if k in m.gap and gap: gap[m.gap[k]] = 1
            b += bytes(gap) + part
        b += m.end; return b + hashlib.sha256(b).digest()
PAIRS = []
def pair(rule, name, what, bad, good): PAIRS.append((rule, name, what, bad.write(), good.write()))
def change(m, **k):
    for a, v in k.items(): setattr(m, a, v)
    return m
def link(names=b'', depth=0, regs=(), stack=(), facts=(), order=(), count=None):
    n = len(names) if count is None else count
    return bytes([n]) + names + wn(depth) + bytes([len(regs)]) + b''.join(regs) + bytes([len(stack)]) + b''.join(stack) + bytes([len(facts)]) + b''.join(facts) + b''.join(order)
def with_link(machine=1, answer=b'\1', **k):          # one jump and one arrival from above: each says that names come from what is there
    raw = k.pop('raw', None); return Module(machine, JUMP[machine], links=[(TO[machine], raw if raw is not None else link(**k), answer)])
def all_pairs():
    M = lambda *a, **k: Module(contracts=[contract(*a, **k)])
    # ---- 2.1
    pair('2.1', 'another-name', 'The file begins with CN02.', change(Module(), magic=b'CN03'), Module())
    pair('2.1', 'no-such-machine', 'Machine is 1 or 2.', change(Module(), machine=3), Module(2))
    pair('2.1', 'no-such-layout', 'Layout is 0 or 1.', change(Module(), layout=2), change(Module(), layout=1))
    pair('2.1', 'something-in-byte-6', 'Bytes 6 and 7 are 0.', change(Module(), six=b'\0\1'), Module())
    pair('2.1', 'something-in-byte-63', 'Bytes 40 to 63 are 0.', change(Module(), forty=bytes(23) + b'\1'), Module())
    pair('2.1', 'no-function', 'There is at least one function.', change(Module(), contracts=[], rest=[], places=[], links=[], names=[], count={}), Module())
    pair('2.1', 'no-code', 'There is at least one byte of code.', change(Module(), code=b''), Module())
    K = lambda *t, data=b'\1\2\3\4', used=b'\1\0', **k: Module(tables=t, data=data, rest=[b'\0\0' + used + b'\0\0'], **k); four = (0, 4, 4, 1, 0)
    for k, w in enumerate(('code', 'data', 'notes', 'names')):
        pair('2.1', f'a-gap-before-the-{w}', 'The gaps hold 0.', change(K(four), gap={k: 0}), K(four)); pair('2.1', f'a-gap-just-before-the-{w}', 'The gaps hold 0.', change(K(four), gap={k: -1}), K(four))
    pair('2.1', 'more-behind-the-names', 'The SHA-256 stands directly behind the names, and the file ends there.', change(Module(), end=b'\0'), Module())
    pair('2.1', 'less-than-it-says', 'Code, data, notes and names stand one behind the other.', change(Module(), count={7: 67}), Module())
    # ---- 2.2, in a need, which is a sum
    N = lambda b: Module(contracts=[contract(needs=[b])])
    pair('2.2', 'not-the-shortest', 'The last byte of a number is not 0.', N(b'\0\x80\0'), N(b'\0\0'))
    pair('1.1', 'two-to-the-126', 'Every number lies below 2^126.', N(s(2**126)), N(s(2**126 - 1)))
    pair('1.1', 'a-long-number', 'A number outside is refused also in the middle of reading.', N(b'\0' + b'\x80' * 40 + b'\1'), N(s(2**125)))
    six = [u64] * 6; G = lambda *g, r=u64: Module(contracts=[contract(six, r, gives=g, example=[0] * 6)])
    pair('2.2', 'seven-terms', 'A sum has at most six terms.', G(s(0, 0, 1, 1, 1, 2, 1, 3, 1, 4, 1, 5, 1, 6, 1)), G(s(0, 0, 1, 1, 1, 2, 1, 3, 1, 4, 1, 5, 1)))
    two = lambda b: Module(contracts=[contract([u64, u64], needs=[b], example=[1, 1])])
    pair('2.2', 'a-term-of-nothing', 'No number before a name is zero.', two(s(0, 0, 0)), two(s(0, 0, 1)))
    pair('2.2', 'names-that-fall', 'Names are rising.', two(s(0, 1, 1, 0, 1)), two(s(0, 0, 1, 1, 1)))
    pair('2.2', 'one-name-twice', 'Names are different.', two(s(0, 0, 1, 0, 1)), two(s(0, 0, 2)))
    pair('2.3', 'a-name-that-nobody-has', 'Input i is name i.', two(s(0, 3, 1)), two(s(0, 1, 1)))
    # ---- 2.3
    pair('2.3', 'fifteen-inputs', 'At most 14 inputs.', M([f64] * 9 + six, example=[0] * 6), M([f64] * 8 + six, example=[0] * 6))
    pair('2.3', 'seven-numbers', 'At most six inputs are whole numbers, memory or doors.', M([u64] * 7, example=[0] * 7), M(six, example=[0] * 6))
    pair('2.3', 'nine-fractions', 'At most eight are fractions.', M([f64] * 9), M([f64] * 8))
    for k in (0, 11, 15, 19, 33): pair('2.3', f'an-input-of-kind-{k}', 'These kinds of inputs exist.', M([bytes([k])]), M([f64]))
    pair('2.3', 'an-input-that-is-a-result', 'An address given as an input is a kind of result.', M([memory(16, 1, s(0)), b'\x30']), M([memory(16, 1, s(0)), f32]))
    for e, g in ((0, 1), (14, 13)): pair('2.3', f'elements-of-kind-{e}', 'An element is 1 to 13.', M([memory(16, e, s(0))]), M([memory(16, g, s(0))]))
    pair('2.3', 'shared-fractions', 'An element of shared memory is a whole number.', M([memory(18, 9, s(0))]), M([memory(18, 8, s(0))]))
    pair('2.3', 'a-promise-about-signs', 'With a promise the element is of kind 1 to 4.', M([memory(16, 5, s(0), s(1))]), M([memory(16, 4, s(0), s(1))]))
    pair('2.3', 'a-promise-about-shared', 'With a promise the memory is not shared.', M([memory(18, 4, s(0), s(1))]), M([memory(17, 4, s(0), s(1))]))
    pair('2.3', 'a-promise-of-two', 'Promise: 0 or 1.', M([bytes([16, 1]) + s(0) + b'\2' + s(1)]), M([bytes([16, 1]) + s(0) + b'\1' + s(1)]))
    pair('2.3', 'a-length-from-a-fraction', 'Lengths may only use whole numbers.', M([f64, memory(16, 1, s(0, 0, 1))]), M([u64, memory(16, 1, s(0, 0, 1))], example=[0]))
    pair('2.3', 'a-length-from-an-address', 'Lengths may only use whole numbers.', M([memory(16, 1, s(0)), memory(16, 1, s(0, 0, 1))]), M([u64, memory(16, 1, s(0, 0, 1))], example=[0]))
    pair('2.3', 'a-length-from-the-result', 'Only gives may use the result.', M([memory(16, 1, s(0, 1, 1))]), M([memory(16, 1, s(0))]))
    pair('2.3', 'a-promise-from-an-address', 'Promises may only use whole numbers.', M([memory(16, 1, s(0), s(1, 0, 1))]), M([memory(16, 1, s(0), s(1, 1, 1)), u64], example=[0]))
    pair('2.3', 'a-need-of-the-result', 'Needs do not use the result.', M([u64], needs=[s(0, 1, 1)], example=[0]), M([u64], gives=[s(0, 1, 1)], example=[0]))
    pair('2.3', 'a-need-of-a-fraction', 'Needs may only use whole numbers.', M([f64], needs=[s(0, 0, 1)]), M([u64], needs=[s(0, 0, 1)], example=[0]))
    for k in (11, 47): pair('2.3', f'a-result-of-kind-{k}', 'These kinds of results exist.', M(result=bytes([k])), M(result=u8))
    P = lambda i, r: Module(1, FIRST[1], [contract(i, r, example=[0] * i.count(u64))])
    pair('2.3', 'a-number-given-back-as-an-address', 'The input whose address is the result is memory.', P([u64], b'\x30'), P([memory(16, 1, s(0))], b'\x30'))
    pair('2.3', 'the-address-of-no-input', '48 + i: the address given as input i.', P([memory(16, 1, s(0))], b'\x31'), P([memory(16, 1, s(0))], b'\x30'))
    pair('2.3', 'sixty-five-needs', 'At most 64 needs.', M(needs=[s(0)] * 65), M(needs=[s(0)] * 64))
    pair('2.3', 'sixty-five-gives', 'At most 64 gives.', M(gives=[s(0)] * 65), M(gives=[s(0)] * 64))
    pair('2.3', 'gives-about-nothing', 'If the result is not a whole number, there are no gives.', M(result=b'\0', gives=[s(0)]), M(result=b'\0'))
    pair('2.3', 'gives-about-a-fraction', 'If the result is not a whole number, there are no gives.', M(result=f64, gives=[s(0)]), M(result=f64))
    pair('2.3', 'gives-of-a-fraction', 'Gives may only use whole numbers.', M([f64], gives=[s(0, 0, 1)]), M([u64], gives=[s(0, 0, 1)], example=[0]))
    for t, w, lo, hi in ((u8, 'u8', 0, 255), (u16, 'u16', 0, 65535), (u32, 'u32', 0, 2**32 - 1), (u64, 'u64', 0, 2**64 - 1), (i8, 'i8', -128, 127), (i16, 'i16', -2**15, 2**15 - 1), (i32, 'i32', -2**31, 2**31 - 1), (i64, 'i64', -2**63, 2**63 - 1)):
        pair('2.3', f'an-example-above-{w}', 'Each number of the example lies in the range of its kind.', M([t], example=[hi + 1]), M([t], example=[hi])); pair('2.3', f'an-example-below-{w}', 'Each number of the example lies in the range of its kind.', M([t], example=[lo - 1]), M([t], example=[lo]))
    L = lambda e, n, c=0, k=1: M([u64, memory(16, e, s(c, 0, k))], example=[n])
    pair('2.3', 'an-example-of-length-minus-one', 'Every length is from 0 on.', L(1, 0, -1), L(1, 1, -1))
    pair('2.3', 'an-example-of-too-many-bytes', 'The bytes are at most 2^63 - 1.', L(1, 2**63), L(1, 2**63 - 1))
    pair('2.3', 'an-example-of-too-many-elements', 'The bytes are at most 2^63 - 1, and not the elements.', L(13, 2**57), L(13, 2**57 - 1))
    B = lambda n: M([u64, memory(16, 1, s(0), s(0, 0, 1))], example=[n])
    pair('2.3', 'an-example-with-a-promise-of-0', 'Every promise is at least 1.', B(0), B(1))
    pair('2.3', 'an-example-that-breaks-a-need', 'Every need is not negative.', M([u64], needs=[s(-5, 0, 1)], example=[4]), M([u64], needs=[s(-5, 0, 1)], example=[5]))
    pair('2.3', 'an-example-that-breaks-the-last-need', 'Every need is not negative.', M([u64], needs=[s(0)] * 3 + [s(5, 0, -1)], example=[6]), M([u64], needs=[s(0)] * 3 + [s(5, 0, -1)], example=[5]))
    # ---- 2.4
    def door(name=b'\1d', c=None, depth=0, marks=1): return name + (c or contract(result=b'\0')) + wn(depth) + bytes([marks])
    D = lambda *d, n=None: Module(doors=[bytes([len(d) if n is None else n]) + b''.join(d)])
    pair('2.4', 'a-table-without-doors', 'A door table has 1 to 64 doors.', D(n=0), D(door()))
    pair('2.4', 'sixty-five-doors', 'A door table has 1 to 64 doors.', D(*[door()] * 65), D(*[door()] * 64))
    pair('2.4', 'a-door-without-a-name', 'A name has 1 to 63 letters.', D(door(b'\0')), D(door(b'\1z')))
    pair('2.4', 'a-door-with-a-long-name', 'A name has 1 to 63 letters.', D(door(b'\x40' + b'a' * 64)), D(door(b'\x3f' + b'a' * 63)))
    for i, x in enumerate(b'-/:@[`{\0\x80'): pair('2.4', f'a-letter-that-is-none-{i}', 'Letters are a-z A-Z 0-9 _.', D(door(bytes([1, x]))), D(door(bytes([1, b'_09AZazbB'[i]]))))
    pair('2.4', 'a-door-with-a-crooked-stack', 'The stack of a door is a multiple of 16.', D(door(depth=8)), D(door(depth=16)))
    pair('2.4', 'a-door-with-too-much-stack', 'The stack of a door is at most 2^20.', D(door(depth=2**20 + 16)), D(door(depth=2**20)))
    pair('2.4', 'a-door-with-a-third-mark', 'Marks are 0 to 3.', D(door(marks=4)), D(door(marks=3)))
    pair('2.4', 'a-door-that-takes-doors', 'The contract of a door has no input of kind 32.', D(door(c=contract([b'\x20\0'], b'\0'))), D(door(c=contract([u64], b'\0', example=[0]))))
    T = lambda k: Module(contracts=[contract([b'\x20' + wn(k)])], doors=[b'\1' + door()])
    pair('2.3', 'a-table-of-doors-that-is-not-there', 'Which table: below D.', T(1), T(0))
    # ---- 2.5
    def two_functions(m=1): x = Module(m, NOTHING[m] * 2, [contract()] * 2, [b'\0\0\0\0\0'] * 2); x.places = [0, len(x.code) // 2]; return x
    pair('2.5', 'a-beginning-that-nobody-owns', 'The first function begins at 0.', change(Module(1, '90' + NOTHING[1]), places=[1]), change(Module(1, '90' + NOTHING[1]), places=[0]))
    pair('2.5', 'two-functions-in-one-place', 'Functions begin at rising places.', change(two_functions(), places=[0, 0]), two_functions())
    pair('2.5', 'a-function-behind-the-code', 'Functions begin in the code.', change(two_functions(), places=[0, 6]), two_functions())
    x = Module(2, NOTHING[2] * 2, [contract()] * 2, [b'\0\0\0\0\0'] * 2); x.places = [0, 6]
    pair('2.5', 'a-function-between-two-words', 'On ARM64 all places are multiples of 4.', x, two_functions(2))
    pair('2.5', 'half-a-word', 'On ARM64 the bytes of code are a multiple of 4.', Module(2, NOTHING[2] + '0000'), Module(2, NOTHING[2]))
    pair('2.5', 'a-contract-somewhere-else', 'The places in the tables say exactly where everything stands.', change(Module(contracts=[b'\0' + contract()]), off={('row', 0, 1): 1}), Module())
    pair('2.5', 'claims-somewhere-else', 'The places in the tables say exactly where everything stands.', change(Module(rest=[b'\0' * 6]), off={('row', 0, 2): 1}), Module())
    pair('2.5', 'notes-that-nobody-reads', 'The last answers end where the notes end.', change(Module(), after=b'\0'), Module())
    pair('2.5', 'the-first-link-is-the-second', "The first function's first link is 0.", change(with_link(), first=[1]), with_link())
    x = two_functions(); y = two_functions(); y.code = bytes.fromhex(JUMP[1] * 2); y.places = [0, 5]; y.links = [[(4, link(), b'\1')], [(9, link(), b'\1')]]
    z = two_functions(); z.code = y.code; z.places = [0, 5]; z.links = [[(4, link(), b'\1')], [(9, link(), b'\1')]]; z.first = [0, 3]
    pair('2.5', 'links-that-there-are-not', 'The links of a function reach to the first of the next, or to L.', z, y)
    # ---- links, 2.5 and 2.8
    for m in (1, 2):
        w = {1: '', 2: '-arm64'}[m]
        pair('2.5', 'a-link-outside' + w, 'A link lies in its function.', change(with_link(m), links=[[(TO[m], link(), b'\1'), (len(JUMP[m]) // 2, link(), b'')]]), with_link(m))
        pair('2.5', 'one-link-twice' + w, 'The places of links are rising.', change(with_link(m), links=[[(TO[m], link(), b'\1'), (TO[m], link(), b'')]]), with_link(m))
        pair('2.5', 'a-link-somewhere-else' + w, 'The places in the tables say exactly where everything stands.', change(with_link(m, raw=b'\0' + link()), off={('link', 0, 1): 1}), with_link(m))
    pair('2.5', 'a-link-between-two-words', 'On ARM64 the places of links are multiples of 4.', change(with_link(2), links=[[(6, link(), b''), (8, link(), b'\1')]]), with_link(2))
    pair('2.8', 'a-link-with-a-range-of-kind-9', 'A range is 0 or a kind of whole number.', with_link(names=b'\x09'), with_link(answer=b'\2' + s(0), names=b'\x08'))
    pair('2.8', 'a-range-upside-down', 'The lower end is not above the upper one.', with_link(answer=b'\2' + s(1), raw=b'\1\0' + wz(2) + wz(1) + b'\0\0\0\0'), with_link(answer=b'\2' + s(1), raw=b'\1\0' + wz(1) + wz(1) + b'\0\0\0\0'))
    any_ = lambda r: bytes([0x80 | r])
    pair('2.8', 'a-link-about-the-stack-pointer', 'The stack pointer is not in the list of registers.', with_link(regs=[any_(4)]), with_link(regs=[any_(6)]))
    pair('2.8', 'a-link-about-register-16', 'x86-64 has registers 0 to 15.', with_link(regs=[any_(16)]), with_link(regs=[b'\x0f' + s(0, 6, 1)]))
    pair('2.8', 'a-link-about-register-31', 'ARM64 has registers 0 to 30.', with_link(2, regs=[any_(31)]), with_link(2, regs=[b'\x1e' + s(0, 12, 1)]))
    pair('2.8', 'registers-that-fall', 'Registers are rising.', with_link(regs=[any_(2), any_(1)]), with_link(regs=[any_(1), any_(2)]))
    pair('2.8', 'one-register-twice', 'Registers are rising.', with_link(regs=[any_(1), any_(1)]), with_link(regs=[any_(1)]))
    # ---- constant tables, 2.5
    pair('2.5', 'a-table-at-32', 'Constant tables begin at multiples of 64.', K((32, 4, 4, 1, 0), data=bytes(32) + b'\1\2\3\4'), K((64, 4, 4, 1, 0), data=bytes(64) + b'\1\2\3\4'))
    pair('2.5', 'a-table-behind-the-data', 'Constant tables end inside the data.', K((0, 5, 4, 1, 0)), K(four))
    pair('2.5', 'elements-of-3-bytes', 'An element has 1, 2, 4 or 8 bytes.', K((0, 1, 0x030201, 3, 0), data=b'\1\2\3'), K((0, 1, 0x0201, 2, 0), data=b'\1\2'))
    pair('2.5', 'elements-of-16-bytes', 'An element has 1, 2, 4 or 8 bytes.', K((0, 1, 1, 16, 0), data=b'\1' + bytes(15)), K((0, 2, 1, 8, 0), data=b'\1' + bytes(15)))
    pair('2.5', 'a-table-without-elements', 'There is at least one element.', K((0, 0, 0, 1, 0), data=b''), K((0, 1, 0, 1, 0), data=b'\0'))
    pair('2.5', 'the-largest-is-larger', 'The largest element is really the largest.', K((0, 4, 3, 1, 0)), K(four))
    pair('2.5', 'the-largest-is-smaller', 'The largest element is really the largest.', K((0, 4, 5, 1, 0)), K(four))
    pair('2.5', 'the-largest-has-a-sign', 'Elements are read without a sign.', K((0, 2, 1, 1, 0), data=b'\xff\1'), K((0, 2, 255, 1, 0), data=b'\xff\1'))
    pair('2.5', 'something-behind-a-size', 'The last four bytes about a table are 0.', K((0, 4, 4, 1, 1)), K(four))
    pair('2.5', 'data-of-nobody', 'Bytes of the data that belong to no table are 0.', K((0, 3, 3, 1, 0)), K((0, 3, 3, 1, 0), data=b'\1\2\3\0'))
    pair('2.5', 'tables-that-overlap', 'Constant tables do not overlap.', K((0, 65, 1, 1, 0), (64, 1, 1, 1, 0), data=b'\1' * 65, used=b'\2\0\1'), K((0, 64, 1, 1, 0), (64, 1, 1, 1, 0), data=b'\1' * 65, used=b'\2\0\1'))
    pair('2.5', 'tables-that-fall', 'Constant tables stand in rising order.', K((64, 1, 1, 1, 0), (0, 64, 1, 1, 0), data=b'\1' * 65, used=b'\2\0\1'), K((0, 64, 1, 1, 0), (64, 1, 1, 1, 0), data=b'\1' * 65, used=b'\2\0\1'))
    # ---- names, 2.5
    A = lambda *n, **k: Module(names=list(n), **k)
    pair('2.5', 'a-function-without-a-name', 'A name has 1 to 63 letters.', A(b'\0\0'), A(b'\1a\0'))
    pair('2.5', 'a-long-name', 'A name has 1 to 63 letters.', A(b'\x40' + b'a' * 64 + b'\0'), A(b'\x3f' + b'a' * 63 + b'\0'))
    pair('2.5', 'a-name-with-a-space', 'Letters are a-z A-Z 0-9 _.', A(b'\3a b\0'), A(b'\3a_b\0'))
    pair('2.5', 'a-name-too-many', 'Names hold for each function.', A(b'\1a\0', b'\1b\0'), A(b'\1a\0'))
    pair('2.5', 'a-name-too-few', 'Names hold for each function.', change(two_functions(), names=[b'\1a\0']), two_functions())
    I = lambda n: Module(contracts=[contract([u64, u64], example=[0, 0])], names=[n])
    pair('2.5', 'one-of-two-inputs-has-a-name', 'One byte, 0 or how many inputs it has.', I(b'\1f\1\1a'), I(b'\1f\2\1a\1b'))
    pair('2.5', 'two-inputs-with-one-name', 'No two inputs have the same name.', I(b'\1f\2\1a\1a'), I(b'\1f\2\1a\2aa'))
    pair('2.5', 'an-input-with-an-empty-name', 'A name has 1 to 63 letters.', I(b'\1f\2\1a\0'), I(b'\1f\2\1a\1b'))
    # ---- claims, 2.6
    C = lambda b, **k: Module(rest=[b], **k)
    pair('2.6', 'a-block-of-8', 'e and b are multiples of 16.', C(b'\0\x08\0\0\0'), C(b'\0\x10\0\0\0'))
    pair('2.6', 'a-block-at-8', 'e and b are multiples of 16.', C(b'\x08\x10\0\0\0'), C(b'\x10\x10\0\0\0'))
    pair('2.6', 'a-block-of-nothing', 'If b is 0, e is 0.', C(b'\x10\0\0\0\0'), C(b'\0\0\0\0\0'))
    many = lambda n: K(*[(64 * i, 1, 1, 1, 0) for i in range(17)], data=(b'\1' + bytes(63)) * 17, used=bytes([n]) + bytes(range(n)))
    pair('2.6', 'seventeen-tables', 'At most 16 constant tables are used.', many(17), many(16))
    pair('2.6', 'a-table-twice', 'The numbers of the tables are rising.', K(four, used=b'\2\0\0'), K(four))
    pair('2.6', 'a-table-that-is-not-there', 'The numbers of the tables are below T.', K(four, used=b'\1\1'), K(four))
    parts = lambda n, k=1: Module(contracts=[contract([u64], example=[0])], rest=[b'\0\0\0' + bytes([n]) + b''.join(s(0, 0, 1) + bytes([k if n == 1 else i + 1]) for i in range(n)) + b'\0'])
    pair('2.6', 'seventeen-parts', 'At most 16 parts.', parts(17), parts(16)); pair('2.6', 'a-part-of-no-bits', 'k is 1 to 63.', parts(1, 0), parts(1, 1)); pair('2.6', 'a-part-of-64-bits', 'k is 1 to 63.', parts(1, 64), parts(1, 63))
    pair('2.6', 'five-numbers-to-show-an-end', 'An order has 0 to 4 numbers.', C(b'\0\0\0\0\5'), C(b'\0\0\0\0\4'))
    # ---- answers, 2.7
    pair('2.7', 'an-answer-that-does-not-exist', 'Every other value is refused.', with_link(answer=b'\3\0'), with_link())
    pair('2.7', 'an-answer-too-many', 'When the walk is over, all answers have been read.', with_link(answer=b'\1\0'), with_link())
    pair('2.7', 'an-answer-too-few', 'Every answer that is asked for is there.', with_link(answer=b''), with_link())
def main():
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); all_pairs(); wrong = 0; l = ['# rule | name | what the rule says']
    for rule, name, what, bad, good in PAIRS:
        l.append(f'{rule} | {name} | {what}')
        for kind, b in (('bad', bad), ('good', good)):
            open(os.path.join(out, f'{name}.{kind}.canary'), 'wb').write(b)
            try: walk.check(b); why = None
            except Refused as e: why = str(e)
            if (why is None) != (kind == 'good'): wrong += 1; print(f'{name}: the {kind} one is', 'accepted' if why is None else f'refused: {why}')
            elif kind == 'bad' and os.environ.get('SAY'): print(f'{rule} {name}: {why}')
    open(os.path.join(out, 'LIST.txt'), 'w').write('\n'.join(l) + '\n'); print(f'{len(PAIRS)} pairs, {wrong} modules not as they should be')
if __name__ == '__main__': main()
