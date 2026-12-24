#!/bin/sh
# One small function, four relatives. x86-64 Linux; needs cargo and clones of the other three. No C.
# usage: examples/family/questions.sh CANARY EMPEROR_FOLDER SPLENDIDA_FOLDER HUMBOLDT_FOLDER [NUMBER]
set -e
[ $# -ge 4 ] || { sed -n 2,3p "$0" >&2; exit 2; }
canary=$1 emperor=$2 splendida=$3 humboldt=$4 n=${5:-25}; more=$((n + 1)); here=$(dirname "$0"); d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
rustc --edition 2021 -O "$emperor/languages/x86-64/check.rs" -o "$d/check" 2>/dev/null
CARGO_TARGET_DIR="$d/target" cargo build -q --release --offline --locked --manifest-path "$splendida/Cargo.toml" --bin splendida
number() { printf "\\$(printf %o $(($1 & 255)))\\$(printf %o $(($1 >> 8 & 255)))\\$(printf %o $(($1 >> 16 & 255)))\\$(printf %o $(($1 >> 24 & 255)))"; }

echo "Humboldt writes it: 1 for a number up to $n, else 0"
"$humboldt/humboldt" run "$humboldt/programs/limit.hb" "=$n" --output "$d/borrow.bin"
od -An -tx1 "$d/borrow.bin"

echo "Emperor: is it right?"
"$d/check" "$n" < "$d/borrow.bin" && echo "  for $n: yes"
"$d/check" $more < "$d/borrow.bin" || echo "  for $more: no"

echo "Splendida: where is it wrong?"
{ printf SP01; number $more; cat "$d/borrow.bin"; } > "$d/request"
"$d/target/release/splendida" < "$d/request" > "$d/answer" || [ $? = 1 ]
set -- $(od -An -tu1 "$d/answer")
echo "  for $more: at $(($1 + ($2 << 8) + ($3 << 16) + ($4 << 24))) it gives $5, and $6 is needed"

echo "Canary: can it do harm?"
"$canary" adopt "$d/borrow.bin" "$here/borrow.json" -o "$d/borrow.canary" | sed -n '1s/, found in.*//; 1s/^/  /p'

echo "and runs it"
for x in 0 "$n" $more 4294967295; do echo "  $x -> $("$canary" call "$d/borrow.canary" borrow "[$x]")"; done
