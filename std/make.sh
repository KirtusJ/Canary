#!/bin/sh
# Builds the library: compiles it with every compiler that is here, and lets Canary take each function from the first object
# in which it is accepted. usage: std/make.sh CANARY [x86-64|x86-64-v3|arm64]...
set -e
canary=$1; shift
here=$(dirname "$0"); d=$(mktemp -d)
for level in ${@:-x86-64 x86-64-v3 arm64}; do
  case $level in x86-64) l="v2";; x86-64-v3) l="v3 v2";; arm64) l="a64";; esac
  list=""
  for v in $l; do for c in gcc clang; do
    if [ $v = a64 ]; then [ $c = gcc ] && cc=aarch64-linux-gnu-gcc || cc="clang --target=aarch64-linux-gnu"; else cc=$c; fi
    CC=$cc "$here"/build.sh $v "$d/$v$c.o" && list="$list $d/$v$c.o"
  done; done
  echo "== $level"
  "$canary" adopt $list "$here/std.json" -o "$here/$level.canary"
done
