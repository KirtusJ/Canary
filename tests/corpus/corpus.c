/* Forty-four ordinary functions, written before the analyzer of Canary existed (23 December 2026).
   They are correct for their contracts in corpus.json, as far as their author can tell. Nobody has adapted them to the analyzer. */
#include <stdint.h>
#include <stddef.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64; typedef int32_t i32; typedef int64_t i64;

u64 sum_u32(const u32 *a, size_t n) { u64 s = 0; for (size_t i = 0; i < n; i++) s += a[i]; return s; }
u64 sum_bytes_pointer(const u8 *p, const size_t n) { const u8 *end = p + n; u64 s = 0; while (p != end) s += *p++; return s; }
i32 max_i32(const i32 *a, size_t n) { i32 m = a[0]; for (size_t i = 1; i < n; i++) if (a[i] > m) m = a[i]; return m; }
size_t count_lines(const u8 *a, size_t n) { size_t c = 0; for (size_t i = 0; i < n; i++) c += a[i] == '\n'; return c; }
size_t find_byte(const u8 *a, size_t n, u8 x) { for (size_t i = 0; i < n; i++) if (a[i] == x) return i; return n; }
int equal(const u8 *a, const u8 *b, size_t n) { for (size_t i = 0; i < n; i++) if (a[i] != b[i]) return 0; return 1; }
void copy(u8 *restrict d, const u8 *restrict s, size_t n) { for (size_t i = 0; i < n; i++) d[i] = s[i] ^ 0; }
void fill(u32 *d, size_t n, u32 v) { for (size_t i = 0; i < n; i++) d[i] = v; }
void reverse(u8 *a, size_t n) { if (n < 2) return; size_t i = 0, j = n - 1; while (i < j) { u8 t = a[i]; a[i++] = a[j]; a[j--] = t; } }
size_t lower_bound(const u32 *a, size_t n, u32 x) { size_t lo = 0, hi = n; while (lo < hi) { size_t m = lo + (hi - lo) / 2; if (a[m] < x) lo = m + 1; else hi = m; } return lo; }
void insertion_sort(u32 *a, size_t n) { for (size_t i = 1; i < n; i++) { u32 x = a[i]; size_t j = i; while (j > 0 && a[j - 1] > x) { a[j] = a[j - 1]; j--; } a[j] = x; } }
void prefix_sum(u32 *a, size_t n) { u32 s = 0; for (size_t i = 0; i < n; i++) { s += a[i]; a[i] = s; } }
void histogram(const u8 *a, size_t n, u32 *h) { for (int i = 0; i < 256; i++) h[i] = 0; for (size_t i = 0; i < n; i++) h[a[i]]++; }
u32 fnv1a(const u8 *a, size_t n) { u32 h = 2166136261u; for (size_t i = 0; i < n; i++) h = (h ^ a[i]) * 16777619u; return h; }
u32 crc_table(const u8 *a, size_t n, const u32 *t) { u32 c = ~0u; for (size_t i = 0; i < n; i++) c = t[(c ^ a[i]) & 255] ^ (c >> 8); return ~c; }
u32 adler32(const u8 *a, size_t n) { u32 x = 1, y = 0; for (size_t i = 0; i < n; i++) { x = (x + a[i]) % 65521; y = (y + x) % 65521; } return y << 16 | x; }
size_t hex_encode(const u8 *a, size_t n, u8 *out) { for (size_t i = 0; i < n; i++) { u8 h = a[i] >> 4, l = a[i] & 15; out[2 * i] = h < 10 ? '0' + h : 'a' + h - 10; out[2 * i + 1] = l < 10 ? '0' + l : 'a' + l - 10; } return 2 * n; }
size_t squeeze_spaces(u8 *a, size_t n) { size_t j = 0; for (size_t i = 0; i < n; i++) if (a[i] != ' ') a[j++] = a[i]; return j; }
size_t unique_sorted(u32 *a, size_t n) { if (n == 0) return 0; size_t j = 1; for (size_t i = 1; i < n; i++) if (a[i] != a[j - 1]) a[j++] = a[i]; return j; }
size_t merge(const u32 *a, size_t n, const u32 *b, size_t m, u32 *out) { size_t i = 0, j = 0, k = 0; while (i < n && j < m) out[k++] = a[i] <= b[j] ? a[i++] : b[j++]; while (i < n) out[k++] = a[i++]; while (j < m) out[k++] = b[j++]; return k; }
size_t find_text(const u8 *a, size_t n, const u8 *b, size_t m) { if (m > n) return n; for (size_t i = 0; i <= n - m; i++) { size_t j = 0; while (j < m && a[i + j] == b[j]) j++; if (j == m) return i; } return n; }
u64 parse_number(const u8 *a, size_t n) { u64 v = 0; for (size_t i = 0; i < n; i++) { if (a[i] < '0' || a[i] > '9') break; v = v * 10 + (a[i] - '0'); } return v; }
size_t write_number(u32 v, u8 *out) { size_t n = 0; do { out[n++] = '0' + v % 10; v /= 10; } while (v && n < 10); for (size_t i = 0, j = n - 1; i < j; i++, j--) { u8 t = out[i]; out[i] = out[j]; out[j] = t; } return n; }
int popcount_all(const u64 *a, size_t n) { int c = 0; for (size_t i = 0; i < n; i++) { u64 x = a[i]; while (x) { x &= x - 1; c++; } } return c; }
u64 gcd(u64 a, u64 b) { while (b) { u64 t = a % b; a = b; b = t; } return a; }
void set_bit(u64 *a, size_t bits, size_t i) { if (i < bits) a[i / 64] |= 1ull << (i % 64); }
int test_bit(const u64 *a, size_t bits, size_t i) { if (i >= bits) return 0; return a[i / 64] >> (i % 64) & 1; }
void sift_down(u32 *a, size_t n, size_t i) { while (i < n / 2) { size_t c = 2 * i + 1; if (c + 1 < n && a[c + 1] > a[c]) c++; if (a[i] >= a[c]) return; u32 t = a[i]; a[i] = a[c]; a[c] = t; i = c; } }
size_t follow_links(const u32 *next, size_t n, size_t start, size_t steps) { size_t at = start; for (size_t k = 0; k < steps; k++) { if (at >= n) return n; at = next[at]; } return at; }
void moving_average(const i32 *a, size_t n, i32 *out) { for (size_t i = 1; i + 1 < n; i++) out[i] = (i32)(((i64)a[i - 1] + a[i] + a[i + 1]) / 3); }
double dot(const double *a, const double *b, size_t n) { double s = 0; for (size_t i = 0; i < n; i++) s += a[i] * b[i]; return s; }
void scale(float *a, size_t n, float k) { for (size_t i = 0; i < n; i++) a[i] *= k; }
size_t run_lengths(const u8 *a, size_t n, u8 *out) { size_t k = 0, i = 0; while (i < n) { u8 x = a[i]; size_t r = 1; while (r < 255 && i + r < n && a[i + r] == x) r++; out[k] = (u8)r; out[k + 1] = x; k += 2; i += r; } return k; }
void xor_key(u8 *a, size_t n, const u8 *key) { for (size_t i = 0; i < n; i++) a[i] ^= key[i & 15]; }
u32 max_gap(const u32 *a, size_t n) { u32 g = 0; for (size_t i = 0; i + 1 < n; i++) { u32 d = a[i] > a[i + 1] ? a[i] - a[i + 1] : a[i + 1] - a[i]; if (d > g) g = d; } return g; }
void bubble_sort(i32 *a, size_t n) { for (size_t end = n; end > 1; end--) for (size_t i = 0; i + 1 < end; i++) if (a[i] > a[i + 1]) { i32 t = a[i]; a[i] = a[i + 1]; a[i + 1] = t; } }
size_t count_utf8(const u8 *a, size_t n) { size_t c = 0; for (size_t i = 0; i < n; i++) c += (a[i] & 0xc0) != 0x80; return c; }
size_t split_fields(const u8 *a, size_t n, u32 *at, size_t room) { size_t k = 0; for (size_t i = 0; i < n && k < room; i++) if (a[i] == ',') at[k++] = (u32)i; return k; }
u32 checksum16(const u16 *a, size_t n) { u32 s = 0; for (size_t i = 0; i < n; i++) { s += a[i]; s = (s & 0xffff) + (s >> 16); } return ~s & 0xffff; }
void to_upper(u8 *a, size_t n) { for (size_t i = 0; i < n; i++) if (a[i] >= 'a' && a[i] <= 'z') a[i] -= 32; }
size_t partition(i32 *a, size_t n, i32 x) { size_t k = 0; for (size_t i = 0; i < n; i++) if (a[i] < x) { i32 t = a[i]; a[i] = a[k]; a[k++] = t; } return k; }
u32 table_walk(const u8 *a, size_t n, const u8 *next) { u32 s = 0; for (size_t i = 0; i < n; i++) s = next[(s & 15) * 16 + (a[i] & 15)]; return s; }
void grey(const u8 *rgb, size_t n, u8 *out) { for (size_t i = 0; i < n; i++) out[i] = (u8)((rgb[3 * i] * 77 + rgb[3 * i + 1] * 150 + rgb[3 * i + 2] * 29) >> 8); }
size_t ring_push(u32 *ring, size_t head, u32 v) { ring[head & 1023] = v; return (head + 1) & 1023; }
