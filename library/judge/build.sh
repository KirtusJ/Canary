#!/bin/sh
# Makes the library and its judges for one processor. usage: build.sh CANARY x86-64|arm64 DIRECTORY [the command of 0.1]
# DIRECTORY gets for each text a module and an object file, and the programs judge, threads and, for x86-64 and with 0.1, speed.
# Only for the judges: gcc, objcopy. For ARM64 aarch64-linux-gnu-gcc; the programs then run with qemu-aarch64.
set -e
canary=$1 for=$2 d=$3 command=$4
here=$(cd "$(dirname "$0")" && pwd); old=$here/../../std
mkdir -p "$d"
case $for in x86-64) cc=${CC:-gcc}; copy=objcopy; static=;; arm64) cc=${CC:-aarch64-linux-gnu-gcc}; copy=aarch64-linux-gnu-objcopy; static=-static;; *) echo "x86-64 or arm64" >&2; exit 2;; esac
objects=
for t in "$here"/../*.txt; do
  name=$(basename "$t" .txt)
  "$canary" make "$t" --for $for -o "$d/$name.canary" > /dev/null
  "$canary" check "$d/$name.canary" > /dev/null
  "$canary" object "$d/$name.canary" -o "$d/$name.o"
  objects="$objects $d/$name.o"
done
flags="-std=gnu11 -O1 -ffp-contract=off -Wall -Wextra -Wno-parentheses -Wno-misleading-indentation $static"
$cc $flags -c "$here/plain.c" -o "$d/plain.o"
$cc $flags -pthread "$here/threads.c" "$d/threads.o" -o "$d/threads"
# A function of 0.1 as old_canary_..., so that both can stand in one program
from() { "$command" object "$old/$1.canary" -o "$d/$2.o" > /dev/null; $copy --prefix-symbols=$2_ "$d/$2.o"; }
if [ -n "$command" ]; then with=-DOLD; from $for old; also=$d/old.o; fi
$cc $flags $with "$here/judge.c" "$d/plain.o" $objects $also -lm -o "$d/judge"
if [ -n "$command" ] && [ $for = x86-64 ]; then
  from x86-64 old2; from x86-64-v3 old3; list=
  for c in "$old"/*.c; do $cc -std=gnu11 -O2 -ffp-contract=off -w -I"$old" -c "$c" -o "$d/gcc_$(basename "$c" .c).o"; list="$list $d/gcc_$(basename "$c" .c).o"; done
  for o in $list; do nm "$o" | sed -n 's/.* \(canary_[a-z0-9_]*\)$/\1 gcc_\1/p'; done | sort -u > "$d/names"
  for o in $list; do $copy --redefine-syms="$d/names" "$o"; done
  $cc -std=gnu11 -O2 -w -DGIVEN "$here/speed.c" $objects "$d/old2.o" "$d/old3.o" $list -o "$d/speed"
fi
