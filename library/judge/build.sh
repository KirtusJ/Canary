#!/bin/sh
# Makes the library and the judges for one processor. usage: build.sh CANARY x86-64|arm64 DIRECTORY [MODULE of 0.1  the command of 0.1]
# DIRECTORY gets a module and an object file for each text, and the programs judge and speed.
set -e
canary=$1 for=$2 d=$3 old=$4 command=$5
here=$(cd "$(dirname "$0")" && pwd)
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
$cc -std=gnu11 -O1 -ffp-contract=off -c "$here/plain.c" -o "$d/plain.o"
if [ -n "$old" ]; then
  "$command" object "$old" -o "$d/old.o" > /dev/null
  $copy --prefix-symbols=old_ "$d/old.o"
  with="-DOLD"; objects="$objects $d/old.o"
fi
$cc -std=gnu11 -O1 -ffp-contract=off -Wall -Wextra -Wno-parentheses -Wno-misleading-indentation $static $with "$here/judge.c" "$d/plain.o" $objects -lm -o "$d/judge"
