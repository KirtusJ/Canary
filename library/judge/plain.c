#include "plain.h"
/* ---- memory */
void plain_move(u8 *d, const u8 *s, size_t n) {
    if ((uintptr_t)d < (uintptr_t)s) for (size_t i = 0; i < n; i++) d[i] = s[i];
    else for (size_t i = n; i > 0; i--) d[i - 1] = s[i - 1];
}
void plain_set(u8 *d, i32 v, size_t n) { for (size_t i = 0; i < n; i++) d[i] = (u8)v; }
i32 plain_compare(const u8 *a, const u8 *b, size_t n) { for (size_t i = 0; i < n; i++) if (a[i] != b[i]) return a[i] < b[i] ? -1 : 1; return 0; }
i32 plain_same(const u8 *a, const u8 *b, size_t n) { for (size_t i = 0; i < n; i++) if (a[i] != b[i]) return 0; return 1; }
/* ---- search */
size_t plain_find_u8(const u8 *a, size_t n, u8 x) { for (size_t i = 0; i < n; i++) if (a[i] == x) return i; return n; }
size_t plain_count_u8(const u8 *a, size_t n, u8 x) { size_t c = 0; for (size_t i = 0; i < n; i++) c += a[i] == x; return c; }
size_t plain_find_text(const u8 *a, size_t n, const u8 *b, size_t m) {
    for (size_t i = 0; i + m <= n; i++) { size_t j = 0; while (j < m && a[i + j] == b[j]) j++; if (j == m) return i; }
    return n;
}
size_t plain_below_u32(const u32 *a, size_t n, u32 x) { size_t c = 0; while (c < n && a[c] < x) c++; return c; }
size_t plain_below_u64(const u64 *a, size_t n, u64 x) { size_t c = 0; while (c < n && a[c] < x) c++; return c; }
/* ---- numbers */
u64 plain_sum_u32(const u32 *a, size_t n) { u64 s = 0; for (size_t i = 0; i < n; i++) s += a[i]; return s; }
/* Eight sums of the places k, k + 8, … of the first n / 8 * 8, then ((0 + 1) + (2 + 3)) + ((4 + 5) + (6 + 7)), then the rest */
#define EIGHT(T, term) T s[8] = {0}; size_t i = 0; for (; i < n / 8 * 8; i++) s[i % 8] += term; T t = ((s[0] + s[1]) + (s[2] + s[3])) + ((s[4] + s[5]) + (s[6] + s[7])); for (; i < n; i++) t += term; return t;
f64 plain_sum_f64(const f64 *a, size_t n) { EIGHT(f64, a[i]) }
f64 plain_dot_f64(const f64 *a, const f64 *b, size_t n) { EIGHT(f64, a[i] * b[i]) }
f32 plain_dot_f32(const f32 *a, const f32 *b, size_t n) { EIGHT(f32, a[i] * b[i]) }
void plain_add_f32(f32 *a, const f32 *b, size_t n, f32 k) { for (size_t i = 0; i < n; i++) { f32 p = k * b[i]; a[i] = a[i] + p; } }
void plain_range_i32(const i32 *a, size_t n, i32 *out) { out[0] = out[1] = a[0]; for (size_t i = 1; i < n; i++) { if (a[i] < out[0]) out[0] = a[i]; if (a[i] > out[1]) out[1] = a[i]; } }
/* xoshiro256** 1.0 by David Blackman and Sebastiano Vigna, as published */
static u64 rotl(u64 x, int k) { return x << k | x >> (64 - k); }
u64 plain_random(u64 *s) {
    const u64 result = rotl(s[1] * 5, 7) * 9, t = s[1] << 17;
    s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = rotl(s[3], 45);
    return result;
}
