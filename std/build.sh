#!/bin/sh
# Compiles the sources of the standard library to one object file. usage: std/build.sh LEVEL OUT.o   (CC may be set)
# LEVEL: v2 or v3 for x86-64, a64 for ARM64. Nothing here is trusted: Canary checks what comes out.
set -e
here=$(dirname "$0")
case $1 in
  v2) cc=${CC:-gcc}; m="-march=x86-64-v2";; v3) cc=${CC:-gcc}; m="-march=x86-64-v3 -msha";;
  a64) cc=${CC:-aarch64-linux-gnu-gcc}; m="-march=armv8-a+crc -mno-outline-atomics -ffixed-x18";; *) echo "v2, v3 or a64" >&2; exit 1;;
esac
flags="-std=gnu11 -O2 -ftree-vectorize -fno-math-errno -ffp-contract=off -ffreestanding -fno-stack-protector -fno-jump-tables -ffunction-sections -fomit-frame-pointer -fno-asynchronous-unwind-tables -Wall -Wextra"
case $($cc --version | head -1) in *clang*) ;; *) flags="$flags -fno-ipa-ra -fno-ipa-stack-alignment -fno-tree-loop-distribute-patterns -mno-stack-arg-probe"; flags=$(echo "$flags" | sed 's/ -mno-stack-arg-probe//');; esac
case $1 in v*) flags="$flags -fcf-protection=none -mno-red-zone";; esac
$cc $flags $m -I"$here" -r -nostdlib -o "$2" "$here"/*.c
