#!/bin/sh
# usage: bench/run.sh CANARY OUT.jsonl [MILLISECONDS]     x86-64-v3 with gcc and clang
set -e
here=$(dirname "$0"); d=$(mktemp -d)
"$1" object std-x86-64-v3 -o "$d/std.o"; "$1" header std > "$d/canary_std.h"
for c in gcc clang; do $c -DWHO=$c -std=gnu11 -O3 -march=x86-64-v3 -w -c "$here/plain.c" -o "$d/$c.o"; done
gcc -O2 -march=x86-64-v3 -w -I"$d" "$here/bench.c" "$d/std.o" "$d/gcc.o" "$d/clang.o" -o "$d/bench"
"$d/bench" ${3:-60} > "$2"
