/* The same functions as one writes them without thinking about speed. Compiled by gcc and by clang with -O3 -march=x86-64-v3.
   P(name) puts the compiler's name in front. Nothing here is slowed down on purpose; where the usual way is a call to the
   C library (memcpy, qsort), that is what stands here. find_u8 is a loop and not memchr, which would be much faster. */
#include <math.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdatomic.h>
typedef uint8_t u8; typedef uint32_t u32; typedef uint64_t u64; typedef int32_t i32; typedef int64_t i64;
#define P_(a, b) a##_##b
#define P2(a, b) P_(a, b)
#define P(n) P2(WHO, n)
#define R restrict
void *P(move)(void *d, const void *s, size_t n) { return memmove(d, s, n); }
void *P(set)(void *d, int v, size_t n) { return memset(d, v, n); }
int P(compare)(const void *a, const void *b, size_t n) { return memcmp(a, b, n); }
int P(same)(const u8 *a, const u8 *b, size_t n) { u8 d = 0; for (size_t i = 0; i < n; i++) d |= a[i] ^ b[i]; return d == 0; }
size_t P(find_u8)(const u8 *a, size_t n, u8 x) { for (size_t i = 0; i < n; i++) if (a[i] == x) return i; return n; }
size_t P(count_u8)(const u8 *a, size_t n, u8 x) { size_t c = 0; for (size_t i = 0; i < n; i++) c += a[i] == x; return c; }
size_t P(find_text)(const u8 *a, size_t n, const u8 *b, size_t m) { if (m > n) return n; for (size_t i = 0; i <= n - m; i++) { size_t j = 0; while (j < m && a[i + j] == b[j]) j++; if (j == m) return i; } return n; }
size_t P(below_u32)(const u32 *a, size_t n, u32 x) { size_t lo = 0, hi = n; while (lo < hi) { size_t m = lo + (hi - lo) / 2; if (a[m] < x) lo = m + 1; else hi = m; } return lo; }
size_t P(below_u64)(const u64 *a, size_t n, u64 x) { size_t lo = 0, hi = n; while (lo < hi) { size_t m = lo + (hi - lo) / 2; if (a[m] < x) lo = m + 1; else hi = m; } return lo; }
u64 P(sum_u32)(const u32 *a, size_t n) { u64 s = 0; for (size_t i = 0; i < n; i++) s += a[i]; return s; }
double P(sum_f64)(const double *a, size_t n) { double s = 0; for (size_t i = 0; i < n; i++) s += a[i]; return s; }
double P(dot_f64)(const double *a, const double *b, size_t n) { double s = 0; for (size_t i = 0; i < n; i++) s += a[i] * b[i]; return s; }
float P(dot_f32)(const float *a, const float *b, size_t n) { float s = 0; for (size_t i = 0; i < n; i++) s += a[i] * b[i]; return s; }
void P(add_f32)(float *a, const float *b, size_t n, float k) { for (size_t i = 0; i < n; i++) a[i] += k * b[i]; }
void P(range_i32)(const i32 *a, size_t n, i32 *out) { i32 l = a[0], h = a[0]; for (size_t i = 1; i < n; i++) { if (a[i] < l) l = a[i]; if (a[i] > h) h = a[i]; } out[0] = l; out[1] = h; }
u64 P(random)(u64 *s) { u64 r = s[1] * 5; r = (r << 7 | r >> 57) * 9; u64 t = s[1] << 17; s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = s[3] << 45 | s[3] >> 19; return r; }
size_t P(utf8)(const u8 *a, size_t n) {
    size_t i = 0;
    while (i < n) {
        u8 c = a[i];
        size_t k = c < 0x80 ? 1 : c >= 0xc2 && c < 0xe0 ? 2 : c >= 0xe0 && c < 0xf0 ? 3 : c >= 0xf0 && c < 0xf5 ? 4 : 0;
        if (k == 0 || n - i < k) return i;
        for (size_t j = 1; j < k; j++) if ((a[i + j] & 0xc0) != 0x80) return i;
        if ((c == 0xe0 && a[i + 1] < 0xa0) || (c == 0xed && a[i + 1] > 0x9f) || (c == 0xf0 && a[i + 1] < 0x90) || (c == 0xf4 && a[i + 1] > 0x8f)) return i;
        i += k;
    }
    return n;
}
void P(hex_write)(const u8 *a, size_t n, u8 *out) { static const char d[] = "0123456789abcdef"; for (size_t i = 0; i < n; i++) { out[2 * i] = (u8)d[a[i] >> 4]; out[2 * i + 1] = (u8)d[a[i] & 15]; } }
static int digit(u8 c) { return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1; }
int P(hex_read)(const u8 *a, size_t n, u8 *out) { for (size_t i = 0; i < n; i++) { int h = digit(a[2 * i]), l = digit(a[2 * i + 1]); if (h < 0 || l < 0) return 0; out[i] = (u8)(h << 4 | l); } return 1; }
static const char B64[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
size_t P(base64_write)(const u8 *a, size_t n, u8 *out, size_t m) { (void)m; size_t k = 0; for (size_t i = 0; i < n; i += 3) { u32 v = (u32)a[i] << 16 | (i + 1 < n ? a[i + 1] << 8 : 0) | (i + 2 < n ? a[i + 2] : 0); out[k++] = (u8)B64[v >> 18]; out[k++] = (u8)B64[v >> 12 & 63]; out[k++] = i + 1 < n ? (u8)B64[v >> 6 & 63] : '='; out[k++] = i + 2 < n ? (u8)B64[v & 63] : '='; } return k; }
static int value(u8 c) { return c >= 'A' && c <= 'Z' ? c - 'A' : c >= 'a' && c <= 'z' ? c - 'a' + 26 : c >= '0' && c <= '9' ? c - '0' + 52 : c == '+' ? 62 : c == '/' ? 63 : -1; }
i64 P(base64_read)(const u8 *a, size_t n, u8 *out, size_t m) { (void)m; size_t k = 0; if (n % 4) return -1; for (size_t i = 0; i < n; i += 4) { int e = i + 4 == n ? (a[i + 3] == '=') + (a[i + 3] == '=' && a[i + 2] == '=') : 0; int p = value(a[i]), q = value(a[i + 1]), r = e > 1 ? 0 : value(a[i + 2]), s = e ? 0 : value(a[i + 3]); if (p < 0 || q < 0 || r < 0 || s < 0) return -1; u32 v = (u32)p << 18 | (u32)q << 12 | (u32)r << 6 | (u32)s; out[k++] = (u8)(v >> 16); if (e < 2) out[k++] = (u8)(v >> 8); if (e < 1) out[k++] = (u8)v; } return (i64)k; }
size_t P(number_read)(const u8 *a, size_t n, u64 *out) { u64 v = 0; size_t i = 0; for (; i < n && a[i] >= '0' && a[i] <= '9'; i++) { u64 w; if (__builtin_mul_overflow(v, 10, &w) || __builtin_add_overflow(w, a[i] - '0', &v)) return 0; } if (i) *out = v; return i; }
size_t P(number_write)(u64 v, u8 *out) { u8 t[20]; size_t n = 0; do { t[n++] = (u8)('0' + v % 10); v /= 10; } while (v); for (size_t i = 0; i < n; i++) out[i] = t[n - 1 - i]; return n; }
static const u32 K[64] = {
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2};
#define ROT(x, k) ((x) >> (k) | (x) << (32 - (k)))
void P(sha256_blocks)(u32 *s, const u8 *a, size_t blocks) {
    for (; blocks; blocks--, a += 64) {
        u32 w[64], v[8];
        for (int i = 0; i < 16; i++) w[i] = (u32)a[4 * i] << 24 | (u32)a[4 * i + 1] << 16 | (u32)a[4 * i + 2] << 8 | a[4 * i + 3];
        for (int i = 16; i < 64; i++) w[i] = w[i - 16] + (ROT(w[i - 15], 7) ^ ROT(w[i - 15], 18) ^ w[i - 15] >> 3) + w[i - 7] + (ROT(w[i - 2], 17) ^ ROT(w[i - 2], 19) ^ w[i - 2] >> 10);
        for (int i = 0; i < 8; i++) v[i] = s[i];
        for (int i = 0; i < 64; i++) { u32 t = v[7] + (ROT(v[4], 6) ^ ROT(v[4], 11) ^ ROT(v[4], 25)) + ((v[4] & v[5]) ^ (~v[4] & v[6])) + K[i] + w[i], u = (ROT(v[0], 2) ^ ROT(v[0], 13) ^ ROT(v[0], 22)) + ((v[0] & v[1]) ^ (v[0] & v[2]) ^ (v[1] & v[2])); for (int j = 7; j > 0; j--) v[j] = v[j - 1]; v[4] += t; v[0] = t + u; }
        for (int i = 0; i < 8; i++) s[i] += v[i];
    }
}
u32 P(crc32c)(u32 c, const u8 *a, size_t n) { static u32 t[256]; if (!t[1]) for (u32 i = 0; i < 256; i++) { u32 x = i; for (int k = 0; k < 8; k++) x = x >> 1 ^ (0x82f63b78 & (0 - (x & 1))); t[i] = x; } c = ~c; for (size_t i = 0; i < n; i++) c = t[(c ^ a[i]) & 255] ^ c >> 8; return ~c; }
u64 P(hash)(const u8 *a, size_t n, u64 seed) { u64 h = 14695981039346656037ull ^ seed; for (size_t i = 0; i < n; i++) h = (h ^ a[i]) * 1099511628211ull; return h; }
static int by32(const void *a, const void *b) { u32 x = *(const u32 *)a, y = *(const u32 *)b; return (x > y) - (x < y); }
static int by64(const void *a, const void *b) { u64 x = *(const u64 *)a, y = *(const u64 *)b; return (x > y) - (x < y); }
void P(sort_u32)(u32 *a, size_t n, u32 *w) { (void)w; qsort(a, n, 4, by32); }
void P(sort_u64)(u64 *a, size_t n, u64 *w) { (void)w; qsort(a, n, 8, by64); }
size_t P(where_u32)(const u32 *a, size_t n, u32 l, u32 h, u32 *out) { size_t k = 0; for (size_t i = 0; i < n; i++) if (a[i] >= l && a[i] < h) out[k++] = (u32)i; return k; }
size_t P(take_u32)(const u32 *a, size_t n, const u32 *w, size_t m, u32 *out) { (void)n; for (size_t i = 0; i < m; i++) out[i] = a[w[i]]; return m; }
size_t P(sum_by_u32)(const u32 *a, const u32 *g, size_t n, u64 *s, size_t k) { (void)k; for (size_t i = 0; i < n; i++) s[g[i]] += a[i]; return n; }
size_t P(join_u32)(const u32 *a, size_t n, const u32 *b, size_t m, u32 *out, size_t room) { (void)room; size_t i = 0, j = 0, k = 0; while (i < n && j < m) { if (a[i] < b[j]) i++; else if (a[i] > b[j]) j++; else { for (size_t l = j; l < m && b[l] == a[i]; l++) { out[2 * k] = (u32)i; out[2 * k + 1] = (u32)l; k++; } i++; } } return k; }
size_t P(alive)(const i64 *l, size_t n, i64 t, u32 *out) { size_t k = 0; for (size_t i = 0; i < n; i++) if (l[2 * i] <= t && t < l[2 * i + 1]) out[k++] = (u32)i; return k; }
size_t P(layers)(const u32 *first, size_t n, const u32 *to, size_t m, u32 *layer, u32 *order) { u32 *in = calloc(n + 1, 4); size_t h = 0, t = 0; for (size_t j = 0; j < m; j++) in[to[j]]++; for (size_t i = 0; i < n; i++) { layer[i] = 0; if (!in[i]) order[t++] = (u32)i; } while (h < t) { u32 v = order[h++]; for (u32 j = first[v]; j < first[v + 1]; j++) { u32 w = to[j]; if (layer[w] < layer[v] + 1) layer[w] = layer[v] + 1; if (!--in[w]) order[t++] = w; } } free(in); return t; }
size_t P(next)(_Atomic u64 *at, size_t step, size_t n) { u64 i = atomic_fetch_add(at, step); return i < n ? i : n; }
int P(ring_put)(_Atomic u64 *at, _Atomic u64 *cells, size_t c, u64 v) { u64 h = atomic_load_explicit(at, memory_order_relaxed); if (h - atomic_load_explicit(at + 8, memory_order_acquire) >= c) return 0; atomic_store_explicit(cells + (h & (c - 1)), v, memory_order_relaxed); atomic_store_explicit(at, h + 1, memory_order_release); return 1; }
size_t P(map_find)(const u64 *keys, size_t c, u64 key) { u64 h = (key ^ key >> 32) * 0x9e3779b97f4a7c15ull; size_t i = (size_t)((unsigned __int128)(h ^ h >> 29) * c >> 64); while (keys[i] != ~0ull) { if (keys[i] == key) return i; if (++i == c) i = 0; } return c; }
