#!/usr/bin/env python3
"""The lines of the two lists that truth.py leaves out: vectors, and words that no processor has.
usage: lists.py x86-64|arm64 [TRIES]
x86-64, on this processor: an operand in memory is as wide as the list says (it stands at the very end of a page), may stand where the list says, changes no other
byte, and no register but the one the line names. ARM64, in unicorn: every word a line allows exists, and changes no general register but the one it names."""
import collections, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import processors, truth; from rules import *
def x86(tries):
    cpu = truth.Native(); r = random.Random(4); page = cpu.page; bad = collections.OrderedDict(); n = 0; absent = collections.Counter(); needs = collections.OrderedDict()
    class Watch(State):
        def touch(s, x, n, write, z=1): s.seen = (n, write, z)
        def load(s, d, x, n, sign=0, z=1): s.seen = (n, False, z)
        def some(s, d, m): s.wrote.add(d)
    todo = [(k, l) for k, ls in processors.table().items() for l in ls if l[6] in ('VEC', 'VECL', 'EXTRACT', 'CVT', 'MASK1', 'MASK4', 'MASK8', 'NOP') and k[0] > 0 and 'rm' in l[3]]
    for (m, op), l in todo:
        p, k, conds, ops, width, need, kind = l
        for _ in range(tries):
            vex = 'v' in conds or '*' in conds and r.random() < .5; mem = 'm' in conds or 'r' not in conds and r.random() < .8; W = int(next((c[1] for c in conds if c[0] == 'W'), r.getrandbits(1))); L = int(next((c[1] for c in conds if c[0] == 'L'), r.getrandbits(1))); g = k[1] if k and k[1] is not None else r.randrange(4); rm = 7 if mem else r.randrange(4)
            pre = {'-': 0, 'o': 0, '66': 1, 'f3': 2, 'f2': 3}[p]; modrm = bytes([(0 if mem else 0xc0) | g << 3 | rm]); imm = bytes([r.choice([0, 1, 3, 7, r.randrange(256)])]); v = r.randrange(4) if 'v3' in conds else 0
            if vex: code = bytes([0xc4, 0xe0 | m, W << 7 | (~v & 15) << 3 | L << 2 | pre, op]) + modrm + imm
            else: code = {'66': b'\x66', 'f3': b'\xf3', 'f2': b'\xf2'}.get(p, b'') + (b'\x48' if W and 'norex' not in conds else b'') + {1: b'\x0f', 2: b'\x0f\x38', 3: b'\x0f\x3a'}[m] + bytes([op]) + modrm + imm
            st = Watch(1, truth.Quick()); st.wrote = set(); st.seen = None; st.areas = {}
            try: size, e, need_ = processors.X86(code).do(st, 0, len(code), [], 0)
            except Refused: continue
            code = code[:size]; key = f'{m}:{p}:{op:02x} {" ".join(conds)} {kind}{" with VEX" if vex else ""}'
            if vex and not need_ & 2: needs[key] = 1
            for where in ('end', 'odd') if mem and st.seen else ('none',):
                size_, write, z = st.seen or (0, False, 1); at = page + 4096 - size_ if where == 'end' else page + 1024 + (z if z > 1 else r.choice([1, 3, 5, 9])); memory = r.randbytes(4096); regs = {i: r.getrandbits(64) for i in range(16)}; regs[7] = at
                import ctypes
                b = (ctypes.c_uint64 * 49)(*[regs[i] for i in range(16)], 0x202, *([0x3ff0000000000001] * 32)); ctypes.memmove(page, memory, 4096); f = cpu.l.run(b, code, len(code)); after = ctypes.string_at(page, 4096); n += 1
                if f == 4: absent[key] += 1; break
                if f: bad[key] = f'{code.hex()}: signal {f} with {size_} bytes at {"the end of a page" if where == "end" else "an address that is no multiple of 16"}'; break
                changed = [i for i in range(4096) if after[i] != memory[i]]
                if changed and (not write or changed[0] < at - page or changed[-1] >= at - page + size_): bad[key] = f'{code.hex()}: writes at {changed[0]} to {changed[-1]}, said to be {at - page} and {size_} bytes, written: {write}'
                w = [i for i in range(16) if b[i] != regs[i] and i != 4 and i not in st.wrote]
                if w: bad[key] = f'{code.hex()}: changes register {w}, which the state does not know'
    print(f'{len(todo)} lines, {n} runs, {len(bad)} lines say something untrue, {len(absent)} not known to this processor'); [print('  ' + a + ': ' + b) for a, b in bad.items()]
    print(f'{len(needs)} lines use VEX without saying that the processor needs v3' + (': ' + '; '.join(list(needs)[:3]) + ' ...' if needs else '')); return bad
def arm(tries):
    import unicorn, unicorn.arm64_const as c, emulate; cpu = truth.Unicorn(); u = cpu.u; r = random.Random(4); u.mem_map(0x300000, 0x10000); bad = collections.OrderedDict(); n = 0; words = []
    for number, (mask, want, cond, needs, kind) in enumerate(processors.patterns()):
        if kind in ('B', 'BL', 'BCOND', 'CBZ', 'TBZ', 'RET', 'BLR', 'ADR', 'LITERAL'): continue
        for _ in range(tries):
            x = r.getrandbits(32) & ~mask | want
            if not processors.COND[cond](x): continue
            words.append((x, kind, number))
    for x, kind, number in words:
        line = processors.pattern_line(x); d, rn, m, t2 = x & 31, x >> 5 & 31, x >> 16 & 31, x >> 10 & 31
        class St(State): pass
        st = St(2, truth.Quick()); st.ans.numbers = []; wrote = set(); st.write = lambda d, v, what='': wrote.add(d)
        for nm in ('load', 'store', 'touch', 'share'): setattr(st, nm, (lambda nm: lambda a, *q, **k: wrote.add(a) if nm == 'load' else None)(nm))
        try: processors.Arm(x.to_bytes(4, 'little')).do(st, 0, 4, [], 0)
        except Refused: continue
        regs = {i: 0x300000 + 0x4000 + 64 * r.randrange(8) for i in range(31)}
        for i, q in enumerate(cpu.ids): u.reg_write(q, regs[i])
        for i in range(32): u.reg_write(getattr(c, f'UC_ARM64_REG_V{i}'), r.getrandbits(128))
        u.reg_write(c.UC_ARM64_REG_SP, 0x308000); u.reg_write(c.UC_ARM64_REG_CPACR_EL1, 3 << 20); before8 = [u.reg_read(getattr(c, f'UC_ARM64_REG_D{i}')) for i in range(8, 16)]; u.mem_write(0x10000, x.to_bytes(4, 'little')); u.ctl_remove_cache(0x10000, 0x10010); n += 1; key = f'line {number}, {kind}'
        try: u.emu_start(0x10000, 0x10004)
        except unicorn.UcError as e:
            if e.errno == unicorn.UC_ERR_EXCEPTION or e.errno == unicorn.UC_ERR_INSN_INVALID: bad.setdefault(key, []).append(f'{x:08x} does not exist')
            continue
        w = [i for i, q in enumerate(cpu.ids) if u.reg_read(q) != regs[i] and i not in wrote]; v = [i + 8 for i in range(8) if u.reg_read(getattr(c, f'UC_ARM64_REG_D{i + 8}')) != before8[i]]
        if w: bad.setdefault(key, []).append(f'{x:08x} changes register {w}')
        if v: bad.setdefault(key, []).append(f'{x:08x} changes the lower half of v{v}')
    print(f'{n} words, {len(bad)} lines with something untrue'); [print(f'  {a}: {len(b)} words, such as {b[0]}') for a, b in bad.items()]; return bad
if __name__ == '__main__': sys.exit(bool((x86 if sys.argv[1] == 'x86-64' else arm)(int(sys.argv[2]) if len(sys.argv) > 2 else 40)))
