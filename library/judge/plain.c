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
#include <stdlib.h>
#include <string.h>
/* ---- text */
size_t plain_utf8(const u8 *a, size_t n) {
    size_t i = 0;
    while (i < n) {
        u32 c = a[i], more = c < 0x80 ? 0 : c >> 5 == 6 ? 1 : c >> 4 == 14 ? 2 : c >> 3 == 30 ? 3 : 9, v = more == 0 ? c : more == 1 ? c & 31 : more == 2 ? c & 15 : c & 7;
        static const u32 least[4] = {0, 0x80, 0x800, 0x10000};
        if (more == 9 || n - i <= more) return i;
        for (u32 k = 1; k <= more; k++) { if (a[i + k] >> 6 != 2) return i; v = v << 6 | (a[i + k] & 63); }
        if (v < least[more] || v > 0x10ffff || (v >= 0xd800 && v < 0xe000)) return i;
        i += more + 1;
    }
    return n;
}
void plain_hex_write(const u8 *a, size_t n, u8 *out) { for (size_t i = 0; i < n; i++) { out[2 * i] = (u8)"0123456789abcdef"[a[i] / 16]; out[2 * i + 1] = (u8)"0123456789abcdef"[a[i] % 16]; } }
static int digit(u8 c) { if (c >= '0' && c <= '9') return c - '0'; if (c >= 'a' && c <= 'f') return c - 'a' + 10; if (c >= 'A' && c <= 'F') return c - 'A' + 10; return -1; }
i32 plain_hex_read(const u8 *a, size_t n, u8 *out) {
    i32 good = 1;
    for (size_t i = 0; i < n; i++) { int h = digit(a[2 * i]), l = digit(a[2 * i + 1]); if (h < 0 || l < 0) good = 0; else out[i] = (u8)(16 * h + l); }
    return good;
}
static const char letters[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
size_t plain_base64_write(const u8 *a, size_t n, u8 *out) {
    size_t k = 0;
    for (size_t bit = 0; bit < 8 * n; bit += 6) { u32 v = 0; for (size_t b = bit; b < bit + 6; b++) v = v << 1 | (b < 8 * n ? a[b / 8] >> (7 - b % 8) & 1 : 0); out[k++] = (u8)letters[v]; }
    while (k % 4) out[k++] = '=';
    return k;
}
/* Everything that reads back to the same letters */
i64 plain_base64_read(const u8 *a, size_t n, u8 *out) {
    if (n % 4) return -1;
    size_t end = n; while (end > 0 && n - end < 2 && a[end - 1] == '=') end--;
    u8 *t = malloc(n + 8), *back = malloc(n + 8); size_t bits = 0; i64 r = -1; memset(t, 0, n + 8);
    for (size_t i = 0; i < end; i++) { const char *p = a[i] ? strchr(letters, a[i]) : 0; if (!p) goto out; for (int b = 5; b >= 0; b--, bits++) if ((p - letters) >> b & 1) t[bits / 8] |= (u8)(128 >> bits % 8); }
    if (plain_base64_write(t, bits / 8, back) == n && !memcmp(back, a, n)) { memcpy(out, t, bits / 8); r = (i64)(bits / 8); }
out: free(t); free(back); return r;
}
size_t plain_number_read(const u8 *a, size_t n, u64 *out) {
    unsigned __int128 v = 0; size_t i = 0;
    for (; i < n && a[i] >= '0' && a[i] <= '9'; i++) { v = v * 10 + (a[i] - '0'); if (v >> 64) return 0; }
    if (i) *out = (u64)v;
    return i;
}
size_t plain_number_write(u64 v, u8 *out) { u8 t[20]; size_t k = 0; do t[k++] = (u8)('0' + v % 10); while (v /= 10); for (size_t i = 0; i < k; i++) out[i] = t[k - 1 - i]; return k; }
/* JSON after RFC 8259, going down into each value. A mistake is told by its place: the first byte that cannot stand there; for a word that is
   none of true, false, null: its first letter. Where a value or a name should begin and there is no room for one more entry: no room. */
static const u8 *j_a; static size_t j_n, j_i, j_k, j_room; static u32 *j_t; static i64 j_wrong; int plain_json_in_code;
static int mistake(size_t place) { j_wrong = -(i64)place - 1; return 0; }
static int is(u8 c) { return j_i < j_n && j_a[j_i] == c; }
static void blank(void) { while (is(' ') || is('\n') || is('\r') || is('\t')) j_i++; }
static void put(size_t e, u32 kind, size_t from, size_t to, size_t after) { j_t[4 * e] = kind; j_t[4 * e + 1] = (u32)from; j_t[4 * e + 2] = (u32)to; j_t[4 * e + 3] = (u32)after; }
static int j_text(void) {
    size_t from = ++j_i;
    for (; !is('"'); j_i++) {
        if (j_i >= j_n || j_a[j_i] < 32) return mistake(j_i);
        if (!is('\\')) continue;
        j_i++;
        if (j_i >= j_n || !j_a[j_i] || !strchr("\"\\/bfnrtu", j_a[j_i])) return mistake(j_i);
        if (is('u')) for (int k = 0; k < 4; k++) { j_i++; if (j_i >= j_n || digit(j_a[j_i]) < 0) { plain_json_in_code = 1; return mistake(j_i); } }
    }
    put(j_k, 3, from, j_i, j_k + 1); j_k++; j_i++;
    return 1;
}
static int j_digits(void) { size_t from = j_i; while (j_i < j_n && j_a[j_i] >= '0' && j_a[j_i] <= '9') j_i++; return j_i > from ? 1 : mistake(j_i); }
static int j_value(void);
static int j_many(int object) {
    size_t e = j_k++, from = j_i++; u8 end = object ? '}' : ']';
    blank();
    if (!is(end)) for (;;) {
        if (object) {
            blank(); if (j_i >= j_n || is('}') || is(']')) return mistake(j_i);
            if (j_k >= j_room) { j_wrong = -(i64)j_n - 2; return 0; }
            if (!is('"')) return mistake(j_i);
            if (!j_text()) return 0;
            blank(); if (!is(':')) return mistake(j_i); j_i++;
        }
        if (!j_value()) return 0;
        blank(); if (is(end)) break; if (!is(',')) return mistake(j_i); j_i++;
    }
    j_i++; put(e, object ? 1 : 2, from, j_i, j_k);
    return 1;
}
static int j_value(void) {
    blank(); if (j_i >= j_n || is('}') || is(']')) return mistake(j_i);
    if (j_k >= j_room) { j_wrong = -(i64)j_n - 2; return 0; }
    size_t from = j_i, left = j_n - j_i; const u8 *p = j_a + j_i; u32 kind = 0;
    if (is('"')) return j_text();
    if (is('{') || is('[')) return j_many(is('{'));
    if (is('-') || (*p >= '0' && *p <= '9')) {
        kind = 4; if (is('-')) j_i++;
        if (is('0')) j_i++; else if (!j_digits()) return 0;
        if (is('.')) { j_i++; if (!j_digits()) return 0; }
        if (is('e') || is('E')) { j_i++; if (is('+') || is('-')) j_i++; if (!j_digits()) return 0; }
    }
    else if (left >= 4 && !memcmp(p, "true", 4)) { kind = 5; j_i += 4; }
    else if (left >= 5 && !memcmp(p, "false", 5)) { kind = 6; j_i += 5; }
    else if (left >= 4 && !memcmp(p, "null", 4)) { kind = 7; j_i += 4; }
    else return mistake(j_i);
    put(j_k, kind, from, j_i, j_k + 1); j_k++;
    return 1;
}
i64 plain_json(const u8 *a, size_t n, u32 *t, size_t room) {
    j_a = a; j_n = n; j_t = t; j_room = room; j_i = j_k = 0; plain_json_in_code = 0;
    if (!j_value()) return j_wrong;
    blank(); if (j_i < j_n) { mistake(j_i); return j_wrong; }
    return (i64)j_k;
}
/* ---- hash */
static u32 turn(u32 x, int k) { return x >> k | x << (32 - k); }
/* FIPS 180-4, 6.2.2. The constants are the first 32 bits behind the point of the cube roots of the first 64 primes, calculated here. */
void plain_sha256(u32 *H, const u8 *M, size_t blocks) {
    static u32 K[64];
    if (!K[0]) for (u32 p = 2, k = 0; k < 64; p++) { u32 q = 2; while (p % q) q++; if (q == p) { /* the largest x with x^3 <= p * 2^96 */ unsigned __int128 lo = 0, hi = (unsigned __int128)8 << 32; while (hi - lo > 1) { u64 x = (u64)((lo + hi) / 2); unsigned __int128 s = (unsigned __int128)x * x, a = (s >> 64) * x + ((unsigned __int128)(u64)s * x >> 64); if (a >> 32 >= p) hi = x; else lo = x; } K[k++] = (u32)lo; } }
    for (size_t i = 0; i < blocks; i++, M += 64) {
        u32 W[64], v[8]; for (int t = 0; t < 64; t++) W[t] = t < 16 ? (u32)M[4 * t] << 24 | (u32)M[4 * t + 1] << 16 | (u32)M[4 * t + 2] << 8 | M[4 * t + 3] : (turn(W[t - 2], 17) ^ turn(W[t - 2], 19) ^ W[t - 2] >> 10) + W[t - 7] + (turn(W[t - 15], 7) ^ turn(W[t - 15], 18) ^ W[t - 15] >> 3) + W[t - 16];
        for (int k = 0; k < 8; k++) v[k] = H[k];
        for (int t = 0; t < 64; t++) {
            u32 T1 = v[7] + (turn(v[4], 6) ^ turn(v[4], 11) ^ turn(v[4], 25)) + ((v[4] & v[5]) ^ (~v[4] & v[6])) + K[t] + W[t], T2 = (turn(v[0], 2) ^ turn(v[0], 13) ^ turn(v[0], 22)) + ((v[0] & v[1]) ^ (v[0] & v[2]) ^ (v[1] & v[2]));
            for (int k = 7; k > 0; k--) v[k] = v[k - 1]; v[4] += T1; v[0] = T1 + T2;
        }
        for (int k = 0; k < 8; k++) H[k] += v[k];
    }
}
void plain_sha256_whole(const u8 *a, size_t n, u8 *out) {
    u32 H[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
    size_t all = (n + 9 + 63) / 64 * 64; u8 *t = calloc(all, 1); memcpy(t, a, n); t[n] = 0x80; for (int k = 0; k < 8; k++) t[all - 1 - k] = (u8)((u64)n * 8 >> 8 * k);
    plain_sha256(H, t, all / 64); free(t); for (int k = 0; k < 32; k++) out[k] = (u8)(H[k / 4] >> (24 - 8 * (k % 4)));
}
u32 plain_crc32c(u32 c, const u8 *a, size_t n) { c = ~c; for (size_t i = 0; i < n; i++) for (int k = 0; k < 8; k++) c = c >> 1 ^ ((c ^ a[i] >> k) & 1 ? 0x82f63b78 : 0); return ~c; }
static u64 some(const u8 *a, size_t k) { u64 v = 0; for (size_t i = 0; i < k; i++) v |= (u64)a[i] << 8 * i; return v; }
static u64 mix(u64 x, u64 y) { unsigned __int128 m = (unsigned __int128)x * y; return (u64)m ^ (u64)(m >> 64); }
u64 plain_hash(const u8 *a, size_t n, u64 seed) {
    const u64 p = 0xa0761d6478bd642f, q = 0xe7037ed1a0b428db; u64 h = seed ^ p; size_t left = n;
    for (; left > 16; left -= 16, a += 16) h = mix(some(a, 8) ^ q, some(a + 8, 8) ^ h);
    u64 x = left >= 8 ? some(a, 8) : left >= 4 ? some(a, 4) : left ? (u64)a[0] << 16 | (u64)a[left / 2] << 8 | a[left - 1] : 0, y = left >= 8 ? some(a + left - 8, 8) : left >= 4 ? some(a + left - 4, 4) : 0;
    return mix(mix(x ^ q, y ^ h) ^ n, p);
}
/* ---- sort */
static int o32(const void *x, const void *y) { u32 a = *(const u32 *)x, b = *(const u32 *)y; return (a > b) - (a < b); }
static int o64(const void *x, const void *y) { u64 a = *(const u64 *)x, b = *(const u64 *)y; return (a > b) - (a < b); }
void plain_sort_u32(u32 *a, size_t n) { qsort(a, n, 4, o32); }
void plain_sort_u64(u64 *a, size_t n) { qsort(a, n, 8, o64); }
void plain_order_u32(const u32 *key, size_t n, u32 *order) { u64 *t = malloc(8 * n + 8); for (size_t i = 0; i < n; i++) t[i] = (u64)key[i] << 32 | i; qsort(t, n, 8, o64); for (size_t i = 0; i < n; i++) order[i] = (u32)t[i]; free(t); }
/* ---- tables */
size_t plain_where_u32(const u32 *a, size_t n, u32 low, u32 high, u32 *out) { size_t k = 0; for (size_t i = 0; i < n; i++) if (low <= a[i] && a[i] < high) out[k++] = (u32)i; return k; }
size_t plain_take_u32(const u32 *a, size_t n, const u32 *which, size_t m, u32 *out) { for (size_t i = 0; i < m; i++) { if (which[i] >= n) return i; out[i] = a[which[i]]; } return m; }
size_t plain_sum_by_u32(const u32 *values, const u32 *group, size_t n, u64 *sums, size_t groups) { for (size_t i = 0; i < n; i++) { if (group[i] >= groups) return i; sums[group[i]] += values[i]; } return n; }
size_t plain_join_u32(const u32 *a, size_t n, const u32 *b, size_t m, u32 *out, size_t room) { size_t k = 0; for (size_t i = 0; i < n; i++) for (size_t j = 0; j < m; j++) if (a[i] == b[j]) { if (k == room) return room; out[2 * k] = (u32)i; out[2 * k + 1] = (u32)j; k++; } return k; }
/* ---- graph */
size_t plain_alive(const i64 *life, size_t n, i64 t, u32 *out) { size_t k = 0; for (size_t i = 0; i < n; i++) if (life[2 * i] <= t && t < life[2 * i + 1]) out[k++] = (u32)i; return k; }
size_t plain_within(const f32 *p, const i64 *life, size_t n, const f32 *b, i64 t, u32 *out) {
    size_t k = 0;
    for (size_t i = 0; i < n; i++, p += 6) {
        int touch = life[2 * i] <= t && t < life[2 * i + 1];
        for (int d = 0; d < 3; d++) { volatile f32 end = p[d] + p[d + 3], other = b[d] + b[d + 3]; touch = touch && p[d] < other && b[d] < end; }
        if (touch) out[k++] = (u32)i;
    }
    return k;
}
i32 plain_links(const u32 *from, const u32 *target, size_t m, u32 *first, size_t n, u32 *to) {
    for (size_t j = 0; j < m; j++) if (from[j] >= n || target[j] >= n) return 0;
    size_t k = 0; for (size_t i = 0; i < n; i++) { first[i] = (u32)k; for (size_t j = 0; j < m; j++) if (from[j] == i) to[k++] = target[j]; } first[n] = (u32)k;
    return 1;
}
size_t plain_layers(const u32 *from, const u32 *target, size_t m, size_t n, u32 *layer) {
    size_t have = 0; for (size_t i = 0; i < n; i++) layer[i] = 0xffffffff;
    for (;;) {
        size_t before = have;
        for (size_t i = 0; i < n; i++) { if (layer[i] != 0xffffffff) continue; u32 l = 0; int all = 1; for (size_t j = 0; j < m; j++) if (target[j] == i) { u32 f = layer[from[j]]; if (f == 0xffffffff) all = 0; else if (f + 1 > l) l = f + 1; } if (all) { layer[i] = l; have++; } }
        if (have == before) return have;
    }
}
size_t plain_reach(const u32 *from, const u32 *target, size_t m, size_t n, const u8 *start, u32 *distance) {
    size_t have = 0; for (size_t i = 0; i < n; i++) { distance[i] = start[i] ? 0 : 0xffffffff; have += start[i] != 0; }
    for (u32 d = 0;; d++) { size_t before = have; for (size_t j = 0; j < m; j++) if (distance[from[j]] == d && distance[target[j]] == 0xffffffff) { distance[target[j]] = d + 1; have++; } if (have == before) return have; }
}
void plain_place(const u32 *layer, const u32 *group, size_t n, f32 *p) {
    for (size_t i = 0; i < n; i++, p += 6) { u32 k = 0; if (layer[i] < n) for (size_t j = 0; j < i; j++) k += layer[j] == layer[i]; p[0] = 1.5f * (f32)k; p[1] = 2.f * (f32)layer[i]; p[2] = 2.f * (f32)group[i]; p[3] = p[4] = p[5] = 1; }
}
/* ---- given as bytes: the sums with more rows. k at a time make a quarter: (first + second) + (third + fourth), place by place, then these one after the other to 0 */
#define ROWS(T, k, term) T s[4 * k] = {0}; size_t i = 0; for (; i < n / (4 * k) * (4 * k); i++) s[i % (4 * k)] += term; T t = 0; for (int j = 0; j < k; j++) t += (s[j] + s[k + j]) + (s[2 * k + j] + s[3 * k + j]); for (; i < n; i++) t += term; return t;
f64 plain_sum_f64_v(const f64 *a, size_t n) { ROWS(f64, 4, a[i]) }
f64 plain_dot_f64_v(const f64 *a, const f64 *b, size_t n) { ROWS(f64, 4, a[i] * b[i]) }
f32 plain_dot_f32_v(const f32 *a, const f32 *b, size_t n) { ROWS(f32, 8, a[i] * b[i]) }
