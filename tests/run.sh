#!/bin/bash
# All tests that take minutes, on the kind of processor this runs on. usage: tests/run.sh [quick]
# Needs cargo, gcc and python3. SPLENDIDA=.../splendida-order adds its opinion. More is used where it is there: clang, capstone, llvm-mc, lean, mcp, cross compilers, qemu, wine.
set -eo pipefail
cd "$(dirname "$0")/.."
have() { command -v "$1" >/dev/null 2>&1; }
module() { python3 -c "import $1" 2>/dev/null; }
title() { printf '\n== %s\n' "$1"; }
machine=$(uname -m); n=${N:-300000}; [ "$1" = quick ] && n=30000
# `processor` holds code for x86-64.
cargo build --release --bins --example ops --example attack --example hunt --example arm $([ "$machine" = x86_64 ] && echo --example processor) -q
canary=target/release/canary; x=target/release/examples; d=$(mktemp -d)
title "the checker has the hashes noted for the profile CN01 of Emperor (the job on GitHub compares with Emperor itself)"; (cd src && sha256sum -c ../tests/emperor.sha256)
title "the search for reasons"; cargo test --release -q --bins 2>&1 | grep "test result" | sed -n 1p
title "hostile modules and twisted functions"; $x/attack | tail -4
title "the library holds, on both kinds of processor"; for m in x86-64 x86-64-v3 arm64; do $canary check std/$m.canary; done
if [ "$machine" = x86_64 ]; then
  title "single instructions on this processor"; $x/processor $n 1 | tail -1
  if have qemu-aarch64 && have aarch64-linux-gnu-gcc; then title "single ARM64 instructions on qemu"; aarch64-linux-gnu-gcc -O2 -static tests/tools/runner.c -o "$d/runner"; $x/arm $n 1 qemu-aarch64 "$d/runner" | tail -1; fi
  if have qemu-aarch64 && have aarch64-linux-gnu-gcc; then title "the ARM64 tripwire on qemu"; (echo ".globl canary_enter"; sed -n '/^    stp x29,x30,\[sp,-176\]!/,/^"#);/p' src/native.rs | sed '1i canary_enter:' | sed '$d') > "$d/enter.s"; aarch64-linux-gnu-gcc -O1 -static tests/tools/tripwire.c "$d/enter.s" -o "$d/tripwire"; qemu-aarch64 "$d/tripwire"; fi
  if module capstone && have llvm-mc; then title "the reader for x86-64 against Capstone and LLVM"; python3 tests/tools/readers.py $n 1 | tail -2; fi
else
  title "single instructions on this processor"; gcc -O2 tests/tools/runner.c -o "$d/runner"; $x/arm $n 1 "$d/runner" | tail -1
fi
if have llvm-mc; then title "the reader for ARM64 against LLVM"; python3 tests/tools/readers_arm.py $n 1 | sed -n 1p; fi
title "the answers of the library"
if [ "$machine" = x86_64 ]; then
  python3 tests/library.py $canary std/x86-64.canary 100
  if grep -q avx2 /proc/cpuinfo; then python3 tests/library.py $canary std/x86-64-v3.canary 100; fi
  if have qemu-aarch64 && have aarch64-linux-gnu-gcc; then FAR=qemu-aarch64 CC=aarch64-linux-gnu-gcc python3 tests/library.py $canary std/arm64.canary 100; fi
else python3 tests/library.py $canary std/arm64.canary 100; fi
title "linked into other programs"; bash tests/link.sh $canary
title "blocks that jump back"
if [ "$machine" = x86_64 ]; then
  gcc -c tests/chain.s -o "$d/chain.o"; objcopy --redefine-sym endless=endless_promised "$d/chain.o" "$d/chain2.o"
  $canary adopt "$d/chain.o" "$d/chain2.o" tests/chain.json > "$d/chain.txt" 2>&1 || true
  cat "$d/chain.txt"; grep -q "^chain .*always ends" "$d/chain.txt"; grep -q "^endless .*no promise" "$d/chain.txt"; grep -q "^endless_promised .*refused" "$d/chain.txt"
fi
title "a bit search with a source of 0 leaves the whole register as it was"
if [ "$machine" = x86_64 ]; then
  # zero_source.canary was accepted by the checker before this rule was right. Both the search and the checker must refuse it now.
  gcc -c tests/zero_source.s -o "$d/zero.o"
  if $canary adopt "$d/zero.o" tests/zero_source.json -o "$d/zero.canary"; then echo "ACCEPTED: peek"; exit 1; fi
  if $canary check tests/zero_source.canary; then echo "ACCEPTED: the module made before"; exit 1; fi
  echo "refused, as written and as stored"
fi
title "what a call hands on: features, and whether it ends"
if [ "$machine" = x86_64 ]; then
  gcc -O2 -mpopcnt -ffreestanding -ffunction-sections -fcf-protection=none -fno-stack-protector -mno-red-zone -c tests/calls.c -o "$d/calls.o"
  $canary adopt "$d/calls.o" tests/calls.json -o "$d/calls.canary" > "$d/calls.txt" 2>&1 || true
  cat "$d/calls.txt"; $canary show "$d/calls.canary" more_bits | grep -q '"features":1,'; grep -q "^asks_host .*no promise" "$d/calls.txt"; grep -q "^asks_host_and_ends .*refused" "$d/calls.txt"
fi
title "functions of the corpus, as compilers write them"
flags="-std=gnu11 -O2 -ffreestanding -fno-stack-protector -fno-jump-tables -ffunction-sections -fno-ipa-ra -fno-ipa-stack-alignment -fno-tree-loop-distribute-patterns"
[ "$machine" = x86_64 ] && flags="$flags -fcf-protection=none"
gcc $flags -c tests/corpus/corpus.c -o "$d/corpus.o"
$canary adopt "$d/corpus.o" tests/corpus/corpus.json 2>/dev/null | tail -1
title "changed machine code, explained anew and run"; $x/hunt "$d/corpus.o" tests/corpus/corpus.json $((n / 200)) 5 | tail -1
title "the edges of ordinary use"; python3 tests/edges.py $canary | tail -5
title "hostile messages and damaged object files"; python3 tests/hostile.py $canary "$d/corpus.o" $((n / 600))
if module mcp; then title "the tool server with the official client"; python3 tests/mcp_client.py $canary; fi
if [ -n "$SPLENDIDA" ] && module z3; then title "the reasons before Splendida"; cargo build --release -q --example reasons; python3 tests/splendida.py $x/reasons "$SPLENDIDA" std/x86-64.canary std/x86-64-v3.canary std/arm64.canary; fi
if have lean; then title "the proof"; lean proof/Canary.lean && echo "holds"; fi
printf '\nall right\n'
