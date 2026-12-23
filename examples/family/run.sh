#!/bin/sh
# Emperor, Humboldt and Canary in one program. x86-64 Linux; needs cc, cargo and clones of the other two.
# usage: examples/family/run.sh CANARY EMPEROR_FOLDER HUMBOLDT_FOLDER
set -e
canary=$1 emperor=$2 humboldt=$3; here=$(dirname "$0"); d=$(mktemp -d)
cp "$emperor/languages/x86-64/borrow.bin" "$d/borrow.bin"
"$canary" adopt "$d/borrow.bin" "$here/borrow.json" -o "$d/borrow.canary"
"$canary" object "$d/borrow.canary" -o "$d/borrow.o"
"$canary" header "$here/borrow.json" > "$d/borrow.h"
"$canary" object std -o "$d/std.o"
"$canary" header "$here/../../std/std.json" > "$d/canary.h"
"$humboldt/humboldt" make "$here/rule.hn" "$d/rule.hb"
CARGO_TARGET_DIR="$d/target" cargo build -q --release --manifest-path "$humboldt/device/Cargo.toml"
cc -O2 -Wall -I"$d" -I"$humboldt/device" "$here/host.c" "$d/borrow.o" "$d/std.o" "$d/target/release/libhumboldt_device.a" -o "$d/host"
"$d/host" "$d/rule.hb"
