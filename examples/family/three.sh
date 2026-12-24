#!/bin/sh
# One small function, three questions. x86-64 Linux; needs rustc and clones of the other two. No C.
# usage: examples/family/three.sh CANARY EMPEROR_FOLDER HUMBOLDT_FOLDER [NUMBER]
set -e
[ $# -ge 3 ] || { sed -n 2,3p "$0" >&2; exit 2; }
canary=$1 emperor=$2 humboldt=$3 n=${4:-25}; here=$(dirname "$0"); d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
rustc --edition 2021 -O "$emperor/languages/x86-64/check.rs" -o "$d/check" 2>/dev/null

echo "Humboldt writes it: 1 for a number up to $n, else 0"
"$humboldt/humboldt" run "$humboldt/programs/limit.hb" "=$n" --output "$d/borrow.bin"
od -An -tx1 "$d/borrow.bin"

echo "Emperor says whether it is right"
"$d/check" "$n" < "$d/borrow.bin" && echo "  for $n: yes"
"$d/check" $((n + 1)) < "$d/borrow.bin" || echo "  for $((n + 1)): no"

echo "Canary says whether it can do harm"
"$canary" adopt "$d/borrow.bin" "$here/borrow.json" -o "$d/borrow.canary" | sed -n '1s/, found in.*//; 1s/^/  /p'

echo "and runs it"
for x in 0 "$n" $((n + 1)) 4294967295; do echo "  $x -> $("$canary" call "$d/borrow.canary" borrow "[$x]")"; done
