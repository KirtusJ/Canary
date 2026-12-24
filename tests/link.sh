#!/bin/sh
# Links the checked library into programs of other languages and runs them. usage: tests/link.sh CANARY
# Uses what is there of: gcc, clang, rustc, aarch64-linux-gnu-gcc with qemu-aarch64, x86_64-w64-mingw32-gcc with wine.
set -e
canary=$1; here=$(cd "$(dirname "$0")/.." && pwd); d=$(mktemp -d)
have() { command -v "$1" >/dev/null 2>&1; }
say() { printf '%-52s %s\n' "$1" "$2"; }
"$canary" header "$here/std/std.json" > "$d/canary.h"
cat > "$d/use.c" <<'C'
#include "canary.h"
#include <stdio.h>
#include <string.h>
int main(void) {
    uint32_t a[1000], w[1000]; char t[64]; uint8_t h[32]; uint32_t s[8];
    for (int i = 0; i < 1000; i++) a[i] = (uint32_t)i * 2654435761u;
    canary_sort_u32(a, 1000, w);
    for (int i = 1; i < 1000; i++) if (a[i - 1] > a[i]) return 1;
    if (canary_sum_u32(a, 3) != (uint64_t)a[0] + a[1] + a[2]) return 2;
    size_t n = canary_number_write(18446744073709551615u, (uint8_t *)t);
    if (n != 20 || memcmp(t, "18446744073709551615", 20)) return 3;
    if (canary_crc32c(0, (const uint8_t *)"123456789", 9) != 0xe3069283u) return 4;
    double x[5] = {1, 2, 3, 4, 5}, y[5] = {5, 4, 3, 2, 1};
    if (canary_dot_f64(x, y, 5) != 35) return 5;
    memset(t, 7, 64); canary_set((uint8_t *)t + 1, 9, 62);
    if (t[0] != 7 || t[1] != 9 || t[62] != 9 || t[63] != 7) return 6;
    (void)h; (void)s;
    puts("linked and right");
    return 0;
}
C
cat > "$d/one.c" <<'C'
#include "canary.h"
static const uint32_t a[4] = {1, 2, 3, 4};
void _start(void) {
    long r = canary_sum_u32(a, 4) == 10 ? 0 : 1;
#ifdef __aarch64__
    register long x8 __asm__("x8") = 93; register long x0 __asm__("x0") = r; __asm__ volatile("svc 0" : : "r"(x8), "r"(x0));
#else
    __asm__ volatile("syscall" : : "a"(60), "D"(r) : "rcx", "r11");
#endif
    for (;;) {}
}
C
machine=$(uname -m)
[ "$machine" = aarch64 ] && own=std-arm64 || own=std-x86-64
"$canary" object $own -o "$d/std.o"
for cc in gcc clang; do have $cc || continue
  $cc -O2 -I"$d" "$d/use.c" "$d/std.o" -o "$d/use"; say "$cc, object file" "$("$d/use")"
  "$canary" object $own -o "$d/std.s"; $cc -O2 -I"$d" "$d/use.c" "$d/std.s" -o "$d/use"; say "$cc, lines for an assembler" "$("$d/use")"
  $cc -O2 -nostdlib -static -ffreestanding -Wl,--gc-sections -Wl,--build-id=none -I"$d" "$d/one.c" "$d/std.o" -o "$d/one"; "$d/one"
  size=$(size -A "$d/one" | awk '$1 ~ /^\.text/ { print $2 }'); names=$(nm "$d/one" | grep -c canary_)
  say "$cc, no runtime, no C library" "$size bytes of code, $names function of the library"
  [ "$names" = 1 ]
  $cc -O2 -I"$here/include" -I"$d" "$here/tests/workers.c" "$d/std.o" -o "$d/workers" -lpthread; say "$cc, threads against each other" "$("$d/workers" 5 | tail -1)"
done
# In a shared library a name can belong to a function of the program. What is checked still calls what is checked.
if have gcc; then
  cat > "$d/taker.c" <<'C'
#include "canary.h"
#include <stdio.h>
void canary_sort_u64(uint64_t *restrict a, size_t n, uint64_t *restrict work) { (void)a; (void)n; (void)work; puts("a function of the program stands in for a checked one"); }
int main(void) { uint32_t key[3] = {30, 10, 20}, order[3]; uint64_t work[6]; canary_order_u32(key, 3, order, work); if (order[0] != 1 || order[1] != 2 || order[2] != 0) return 1; puts("its calls stay inside"); return 0; }
C
  gcc -shared "$d/std.o" -o "$d/libstd.so"; gcc -O1 -I"$d" "$d/taker.c" "$d/libstd.so" -Wl,-rpath,"$d" -o "$d/taker"; say "a shared library, and a program with the same names" "$("$d/taker" | tail -1)"
  "$d/taker" | grep -q "stay inside"
fi
if have rustc; then
  cat > "$d/use.rs" <<'R'
extern "C" { fn canary_sum_u32(a: *const u32, n: usize) -> u64; fn canary_number_write(v: u64, out: *mut u8) -> usize; }
fn main() {
    let a: Vec<u32> = (0..100_000).map(|i| i * 7).collect();
    assert_eq!(unsafe { canary_sum_u32(a.as_ptr(), a.len()) }, a.iter().map(|x| *x as u64).sum::<u64>());
    let mut t = [0u8; 20];
    let n = unsafe { canary_number_write(1234567890, t.as_mut_ptr()) };
    assert_eq!(&t[..n], b"1234567890");
    println!("linked and right");
}
R
  rustc -O -C link-arg="$d/std.o" "$d/use.rs" -o "$d/users" 2>/dev/null; say "rustc" "$("$d/users")"
fi
if [ "$machine" != aarch64 ] && have aarch64-linux-gnu-gcc && have qemu-aarch64; then
  "$canary" object std-arm64 -o "$d/arm.o"
  aarch64-linux-gnu-gcc -O2 -static -I"$d" "$d/use.c" "$d/arm.o" -o "$d/arm"; say "ARM64, gcc, on qemu" "$(qemu-aarch64 "$d/arm")"
  aarch64-linux-gnu-gcc -O2 -nostdlib -static -ffreestanding -Wl,--gc-sections -I"$d" "$d/one.c" "$d/arm.o" -o "$d/arm1"; qemu-aarch64 "$d/arm1"; say "ARM64, no runtime, on qemu" "$(aarch64-linux-gnu-size -A "$d/arm1" | awk '$1 ~ /^\.text/ { print $2 }') bytes of code"
  aarch64-linux-gnu-gcc -O2 -static -I"$here/include" -I"$d" "$here/tests/workers.c" "$d/arm.o" -o "$d/armw" -lpthread; say "ARM64, workers, on qemu" "$(qemu-aarch64 "$d/armw" | tail -1)"
fi
if [ "$machine" = x86_64 ] && have x86_64-w64-mingw32-gcc; then
  "$canary" object std-x86-64 -o "$d/std.obj"
  x86_64-w64-mingw32-gcc -O2 -I"$d" "$d/use.c" "$d/std.obj" -o "$d/use.exe"
  x86_64-w64-mingw32-gcc -O2 -I"$here/include" -I"$d" "$here/tests/workers.c" "$d/std.obj" -o "$d/workers.exe"
  wine=$(command -v wine64 || ls /usr/lib/wine/wine64 2>/dev/null || true)
  if [ -n "$wine" ]; then for x in use workers; do say "Windows, $x, on wine" "$(env -i HOME=/root PATH=/usr/bin:/bin WINEDEBUG=-all WINEPREFIX=/tmp/wine "$wine" "$d/$x.exe" 2>/dev/null | tail -1 | tr -d '\r')"; done
  else say "Windows" "linked, not run"; fi
fi
