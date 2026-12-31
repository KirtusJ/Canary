# A judge from outside: do GNU's and LLVM's tools make the same file from gate.s as Humboldt does?   python3 judge.py gate.s gate
# Needs llvm-mc and binutils for aarch64. Nothing here is part of the gate.
import struct, subprocess, sys, tempfile, os
text, made = sys.argv[1:3]
HERE, START = 0x400000, 176
def run(*w): subprocess.run(w, check=True, stderr=subprocess.DEVNULL)
ours = open(made, 'rb').read(); wrong = 0
with tempfile.TemporaryDirectory() as d:
    f = lambda n: os.path.join(d, n)
    open(f('place'), 'w').write('SECTIONS { . = %d; .text : { *(.text) } /DISCARD/ : { *(*) } }' % (HERE + START))
    for name, tool in (('LLVM', ['llvm-mc', '-filetype=obj', '-triple=aarch64-linux-gnu']), ('GNU', ['aarch64-linux-gnu-as'])):
        run(*tool, text, '-o', f('o'))
        run('aarch64-linux-gnu-ld', '-T', f('place'), '-o', f('e'), f('o'))
        run('aarch64-linux-gnu-objcopy', '-O', 'binary', '-j', '.text', f('e'), f('b'))
        code = open(f('b'), 'rb').read(); n = START + len(code)
        head = b'\x7fELF\2\1\1' + bytes(9) + struct.pack('<HHIQQQIHHHHHH', 2, 183, 1, HERE + START, 64, 0, 0, 64, 56, 2, 0, 0, 0)
        head += struct.pack('<IIQQQQQQ', 1, 5, 0, HERE, HERE, n, n, 0x10000) + struct.pack('<IIQQQQQQ', 1, 6, 0, 0x500000, 0x500000, 0, 0x20000, 0x10000)
        same = head + code == ours; wrong += not same
        print(name, 'makes the same', n, 'bytes' if same else 'bytes, but not: the first difference is at %d' % next((i for i, (a, b) in enumerate(zip(head + code, ours)) if a != b), min(n, len(ours))))
sys.exit(wrong > 0)
