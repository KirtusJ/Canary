/* Every function on random and hard inputs against plain.c, and against 0.1 (OLD) where the contract is the same.
   Memory ends where nothing is. What may only be read cannot be written. What stands above a narrow input is garbage. */
#include "frame.h"
#include "plain.h"
/* The functions as they are called here: narrow numbers as 64 bits, so that anything can stand above them. */
static u64 UP(u64 x, int bits) { return bits > 63 ? x : (x & ((1ull << bits) - 1)) | any() << bits; }
u8 *canary_move(u8 *, const u8 *, u64); u8 *canary_set(u8 *, u64, u64); i32 canary_compare(const u8 *, const u8 *, u64); i32 canary_same(const u8 *, const u8 *, u64);
u64 canary_find_u8(const u8 *, u64, u64); u64 canary_count_u8(const u8 *, u64, u64); u64 canary_find_text(const u8 *, u64, const u8 *, u64);
u64 canary_below_u32(const u32 *, u64, u64); u64 canary_below_u64(const u64 *, u64, u64);
u64 canary_sum_u32(const u32 *, u64); f64 canary_sum_f64(const f64 *, u64); f64 canary_dot_f64(const f64 *, const f64 *, u64); f32 canary_dot_f32(const f32 *, const f32 *, u64);
void canary_add_f32(f32 *, const f32 *, u64, f32); void canary_range_i32(const i32 *, u64, i32 *); u64 canary_random(u64 *);
u64 canary_utf8(const u8 *, u64); void canary_hex_write(const u8 *, u64, u8 *); i32 canary_hex_read(const u8 *, u64, u8 *); u64 canary_base64_write(const u8 *, u64, u8 *, u64); i64 canary_base64_read(const u8 *, u64, u8 *, u64);
u64 canary_number_read(const u8 *, u64, u64 *); u64 canary_number_write(u64, u8 *); i64 canary_json(const u8 *, u64, u32 *, u64);
void canary_sha256_start(u32 *); void canary_sha256_blocks(u32 *, const u8 *, u64); u64 canary_sha256_end(const u8 *, u64, u64, u8 *); u32 canary_crc32c(u64, const u8 *, u64); u64 canary_hash(const u8 *, u64, u64);
void canary_sort_u32(u32 *, u64, u32 *); void canary_sort_u64(u64 *, u64, u64 *); void canary_order_u32(const u32 *, u64, u32 *, u64 *);
u64 canary_map_put(u64 *, u64 *, u64, u64, u64); u64 canary_map_find(const u64 *, u64, u64); void canary_map_drop(u64 *, u64 *, u64, u64);
u64 canary_where_u32(const u32 *, u64, u64, u64, u32 *); u64 canary_take_u32(const u32 *, u64, const u32 *, u64, u32 *); u64 canary_sum_by_u32(const u32 *, const u32 *, u64, u64 *, u64); u64 canary_join_u32(const u32 *, u64, const u32 *, u64, u32 *, u64);
u64 canary_alive(const i64 *, u64, i64, u32 *); u64 canary_within(const f32 *, const i64 *, u64, const f32 *, i64, u32 *); i32 canary_links(const u32 *, const u32 *, u64, u32 *, u64, u32 *);
u64 canary_layers(const u32 *, u64, const u32 *, u64, u32 *, u32 *); u64 canary_reach(const u32 *, u64, const u32 *, u64, u32 *, u32 *); void canary_place(const u32 *, const u32 *, u64, u32 *, f32 *);
u64 canary_add(u64 *, u64); u64 canary_next(u64 *, u64, u64); i32 canary_try_lock(u32 *); void canary_unlock(u32 *); i32 canary_ring_put(u64 *, u64 *, u64, u64); i32 canary_ring_take(u64 *, u64 *, u64, u64 *);
void canary_queue_start(u64 *, u64 *, u64); i32 canary_queue_put(u64 *, u64 *, u64, u64, u64); i32 canary_queue_take(u64 *, u64 *, u64, u64 *, u64);
u32 canary_crc32c_ni(u64, const u8 *, u64); void canary_sha256_blocks_ni(u32 *, const u8 *, u64); f64 canary_sum_f64_v(const f64 *, u64); f64 canary_dot_f64_v(const f64 *, const f64 *, u64); f32 canary_dot_f32_v(const f32 *, const f32 *, u64); void canary_add_f32_v(f32 *, const f32 *, u64, f32); void canary_range_i32_v(const i32 *, u64, i32 *);
#ifdef OLD
#define ALSO(x) CHECK(x)
f64 old_canary_sum_f64(const f64 *, size_t); f64 old_canary_dot_f64(const f64 *, const f64 *, size_t); f32 old_canary_dot_f32(const f32 *, const f32 *, size_t);
size_t old_canary_utf8(const u8 *, size_t); i64 old_canary_json(const u8 *, size_t, u32 *, size_t); u64 old_canary_hash(const u8 *, size_t, u64); u32 old_canary_crc32c(u32, const u8 *, size_t); i64 old_canary_base64_read(const u8 *, size_t, u8 *, size_t);
size_t old_canary_number_read(const u8 *, size_t, u64 *); size_t old_canary_map_put(u64 *, u64 *, size_t, u64, u64); void old_canary_map_drop(u64 *, u64 *, size_t, size_t); size_t old_canary_layers(const u32 *, size_t, const u32 *, size_t, u32 *, u32 *); size_t old_canary_reach(const u32 *, size_t, const u32 *, size_t, u32 *, u32 *);
void *old_canary_move(void *, const void *, size_t); void *old_canary_set(void *, int, size_t); int old_canary_compare(const void *, const void *, size_t); int old_canary_same(const u8 *, const u8 *, size_t);
size_t old_canary_find_u8(const u8 *, size_t, u8); size_t old_canary_count_u8(const u8 *, size_t, u8); size_t old_canary_find_text(const u8 *, size_t, const u8 *, size_t);
size_t old_canary_below_u32(const u32 *, size_t, u32); size_t old_canary_below_u64(const u64 *, size_t, u64);
u64 old_canary_sum_u32(const u32 *, size_t);
void old_canary_add_f32(f32 *, const f32 *, size_t, f32); void old_canary_range_i32(const i32 *, size_t, i32 *); u64 old_canary_random(u64 *);
#else
#define ALSO(x) (void)0
#endif
static i32 sign(i32 x) { return (x > 0) - (x < 0); }
static int bits_same(const void *a, const void *b, size_t n) { return memcmp(a, b, n) == 0; }

/* ---- memory */
static void move(void) {
    size_t n = length(), m = n + below(n + 70);
    TO_WRITE(u8, a, 0, m); bytes_(a, m); for (size_t i = 0; i < m; i++) a[i] ^= (u8)any();
    static u8 want[SPACE]; memcpy(want, a, m);
    size_t s = below(3) ? below(m - n + 1) : below(2) ? 0 : m - n, d = below(3) ? below(m - n + 1) : below(2) ? 0 : m - n;
    if (below(8) == 0) d = s;
    plain_move(want + d, want + s, n);
#ifdef OLD
    static u8 third[SPACE]; memcpy(third, a, m); old_canary_move(third + d, third + s, n); CHECK(bits_same(third, want, m) && "0.1");
#endif
    CHECK(canary_move(a + d, a + s, n) == a + d); CHECK(bits_same(a, want, m));
}
static void move_apart(void) {
    size_t n = length(); TO_READ(u8, s, 0, n); TO_WRITE(u8, d, 1, n); bytes_(s, n);
    CHECK(canary_move(d, s_, n) == d); CHECK(bits_same(d, s, n));
}
static void set(void) {
    size_t n = length(); TO_WRITE(u8, d, 0, n); i32 v = (i32)any(); static u8 want[SPACE]; plain_set(want, v, n); memset(d, ~v, n);
    CHECK(canary_set(d, UP((u32)v, 32), n) == d); CHECK(bits_same(d, want, n));
}
static void two_alike(u8 *a, u8 *b, size_t n) {
    bytes_(a, n); memcpy(b, a, n);
    if (below(3) == 0 || !n) return;
    size_t k = below(4) ? below(n) : n - 1; b[k] ^= below(2) ? 1 << below(8) : 0xff;
    if (below(3) == 0) b[below(n)] ^= 0x80;
}
static void compare(void) {
    size_t n = length(); TO_READ(u8, a, 0, n); TO_READ(u8, b, 1, n); two_alike(a, b, n);
    i32 r = canary_compare(a_, b_, n); CHECK(r >= -255 && r <= 255); CHECK(sign(r) == plain_compare(a, b, n)); ALSO(sign(old_canary_compare(a, b, n)) == sign(r));
}
static void same(void) {
    size_t n = length(); TO_READ(u8, a, 0, n); TO_READ(u8, b, 1, n); two_alike(a, b, n);
    i32 r = canary_same(a_, b_, n); CHECK(r == plain_same(a, b, n)); ALSO(old_canary_same(a, b, n) == r);
}
/* ---- search */
static void find_u8(void) {
    size_t n = length(); TO_READ(u8, a, 0, n); bytes_(a, n); u8 x = n && below(2) ? a[below(4) ? n - 1 : below(n)] : (u8)any();
    if (n && below(3) == 0) { for (size_t i = 0; i < n; i++) if (a[i] == x) a[i] = (u8)(x ^ 0x80 >> below(8)); if (below(2)) a[below(n)] = x; }
    u64 r = canary_find_u8(a_, n, UP(x, 8)); CHECK(r == plain_find_u8(a, n, x)); ALSO(old_canary_find_u8(a, n, x) == r);
}
static void count_u8(void) {
    size_t n = below(50) ? length() : below(200000); TO_READ(u8, a, 0, n); bytes_(a, n); u8 x = n && below(4) ? a[below(n)] : (u8)any();
    u64 r = canary_count_u8(a_, n, UP(x, 8)); CHECK(r == plain_count_u8(a, n, x)); ALSO(old_canary_count_u8(a, n, x) == r);
}
static void find_text(void) {
    size_t n = length(), m = below(3) ? below(6) : below(2) ? below(70) : n + 2 - below(4); if (m > SPACE / 2) m = 0;
    TO_READ(u8, a, 0, n); TO_READ(u8, b, 1, m); u64 few = below(3) + 1;
    for (size_t i = 0; i < n; i++) a[i] = (u8)('a' + below(few));
    for (size_t i = 0; i < m; i++) b[i] = (u8)('a' + below(few));
    if (m <= n && below(2)) { memcpy(b, a + below(n - m + 1), m); if (m && below(3) == 0) b[below(m)] ^= 1; }
    if (m <= n && m && below(4) == 0) memcpy(b, a + n - m, m);
    u64 r = canary_find_text(a_, n, b_, m); CHECK(r == plain_find_text(a, n, b, m)); ALSO(old_canary_find_text(a, n, b, m) == r);
}
#define SORTED(name, T, bits) \
static int name##_order(const void *x, const void *y) { T a = *(const T *)x, b = *(const T *)y; return (a > b) - (a < b); } \
static void name(void) { \
    size_t n = length(); TO_READ(T, a, 0, n); u64 k = below(3); for (size_t i = 0; i < n; i++) a[i] = k ? (T)hard64() : (T)below(9); \
    qsort(a, n, sizeof(T), name##_order); T x = n && below(2) ? (T)(a[below(n)] + (T)below(3) - 1) : (T)hard64(); \
    u64 r = canary_##name(a_, n, UP(x, bits)); CHECK(r == plain_##name(a, n, x)); ALSO(old_canary_##name(a, n, x) == r); }
SORTED(below_u32, u32, 32) SORTED(below_u64, u64, 64)
/* ---- numbers */
static void sum_u32(void) { size_t n = length(); TO_READ(u32, a, 0, n); u64 k = below(2); for (size_t i = 0; i < n; i++) a[i] = k ? 0xffffffff : (u32)hard64(); u64 r = canary_sum_u32(a_, n); CHECK(r == plain_sum_u32(a, n)); ALSO(old_canary_sum_u32(a, n) == r); }
/* Fractions of every kind. What is no number has many forms, and which of them comes out is not promised. */
static f64 hard_f64(void) { static const f64 h[] = {0., -0., 1., -1., .5, 1e308, -1e308, 5e-324, 1e-310, INFINITY, -INFINITY, NAN, 0.1, 3., 1e16, 123456789.}; if (below(6) == 0) return h[below(16)]; f64 x = (f64)(i64)any() / 9223372036854775808.; return below(3) ? x : x * pow(2, (i32)below(200) - 100); }
static f32 hard_f32(void) { static const f32 h[] = {0.f, -0.f, 1.f, -1.f, .5f, 3e38f, -3e38f, 1e-45f, 1e-40f, INFINITY, -INFINITY, NAN, 0.1f, 3.f, 1e8f, 16777217.f}; if (below(6) == 0) return h[below(16)]; return (f32)((f64)(i64)any() / 9223372036854775808. * (below(3) ? 1 : 1e6)); }
static f64 tame_f64(void) { return (f64)(i64)any() / 9223372036854775808. * 100; }
static int same_f64(f64 a, f64 b) { return (a != a && b != b) || bits_same(&a, &b, 8); }
static int same_f32(f32 a, f32 b) { return (a != a && b != b) || bits_same(&a, &b, 4); }
#define FILL(a, n, tame, hard) { u64 k_ = below(3); for (size_t i = 0; i < n; i++) a[i] = k_ ? tame : hard; }
static void sum_f64(void) { size_t n = length(); TO_READ(f64, a, 0, n); FILL(a, n, tame_f64(), hard_f64()) CHECK(same_f64(canary_sum_f64(a_, n), plain_sum_f64(a, n))); }
static void dot_f64(void) { size_t n = length(); TO_READ(f64, a, 0, n); TO_READ(f64, b, 1, n); FILL(a, n, tame_f64(), hard_f64()) FILL(b, n, tame_f64(), hard_f64()) CHECK(same_f64(canary_dot_f64(a_, b_, n), plain_dot_f64(a, b, n))); }
static void dot_f32(void) { size_t n = length(); TO_READ(f32, a, 0, n); TO_READ(f32, b, 1, n); FILL(a, n, (f32)tame_f64(), hard_f32()) FILL(b, n, (f32)tame_f64(), hard_f32()) CHECK(same_f32(canary_dot_f32(a_, b_, n), plain_dot_f32(a, b, n))); }
static void add_f32(void) {
    size_t n = length(); TO_WRITE(f32, a, 0, n); TO_READ(f32, b, 1, n); static f32 want[SPACE / 4], third[SPACE / 4]; FILL(a, n, (f32)tame_f64(), hard_f32()) FILL(b, n, (f32)tame_f64(), hard_f32())
    memcpy(want, a, 4 * n); memcpy(third, a, 4 * n); f32 k = hard_f32(); plain_add_f32(want, b, n, k); canary_add_f32(a, b_, n, k); for (size_t i = 0; i < n; i++) CHECK(same_f32(a[i], want[i]));
#ifdef OLD
    old_canary_add_f32(third, b, n, k); for (size_t i = 0; i < n; i++) CHECK(same_f32(a[i], third[i]) && "0.1");
#endif
}
static void range_i32(void) {
    size_t n = length() + 1; TO_READ(i32, a, 0, n); TO_WRITE(i32, out, 1, 2); u64 k = below(3); for (size_t i = 0; i < n; i++) a[i] = k ? (i32)hard64() : (i32)below(5) - 2;
    i32 want[2]; plain_range_i32(a, n, want); canary_range_i32(a_, n, out); CHECK(bits_same(out, want, 8));
#ifdef OLD
    old_canary_range_i32(a, n, want); CHECK(bits_same(out, want, 8) && "0.1");
#endif
}
static void random_(void) {
    TO_WRITE(u64, s, 0, 4); u64 w[4]; for (int i = 0; i < 4; i++) w[i] = s[i] = below(4) ? any() : hard64();
    for (int i = 0; i < 4; i++) { u64 v[4]; memcpy(v, w, 32); u64 r = canary_random(s); CHECK(r == plain_random(w)); CHECK(bits_same(s, w, 32)); ALSO(old_canary_random(v) == r && bits_same(v, w, 32)); }
}
/* ---- text */
static size_t letter(u8 *p, u32 c) { if (c < 0x80) { p[0] = (u8)c; return 1; } if (c < 0x800) { p[0] = (u8)(0xc0 | c >> 6); p[1] = (u8)(0x80 | (c & 63)); return 2; } if (c < 0x10000) { p[0] = (u8)(0xe0 | c >> 12); p[1] = (u8)(0x80 | (c >> 6 & 63)); p[2] = (u8)(0x80 | (c & 63)); return 3; } p[0] = (u8)(0xf0 | c >> 18); p[1] = (u8)(0x80 | (c >> 12 & 63)); p[2] = (u8)(0x80 | (c >> 6 & 63)); p[3] = (u8)(0x80 | (c & 63)); return 4; }
static void utf8(void) {
    static u8 t[SPACE]; size_t want = length(), n = 0; u64 plain_letters = below(4) ? 1 + below(60) : 0;
    static const u32 hard[] = {0x7f, 0x80, 0x7ff, 0x800, 0xd7ff, 0xe000, 0xffff, 0x10000, 0x10ffff, 0xd800, 0xdfff, 0x110000, 0x1fffff, 0xfff};
    while (n < want) n += letter(t + n, below(plain_letters + 1) ? (u32)(' ' + below(90)) : below(3) ? (u32)(0x80 + below(0xd700)) : below(40) ? hard[below(9)] : hard[below(14)]);
    n = want;     /* so the last letter can be cut in two */
    TO_READ(u8, a, 0, n); memcpy(a, t, n);
    static const u8 bad[] = {0x80, 0xbf, 0xc0, 0xc1, 0xc2, 0xdf, 0xe0, 0xed, 0xef, 0xf0, 0xf4, 0xf5, 0xff, 0x9f, 0xa0, 0x8f, 0x90};
    if (n && below(2)) for (u64 k = below(3) + 1; k--;) a[below(n)] = below(3) ? bad[below(sizeof bad)] : (u8)any();
    if (below(10) == 0) for (size_t i = 0; i < n; i++) a[i] = bad[below(sizeof bad)];
    u64 r = canary_utf8(a_, n); CHECK(r == plain_utf8(a, n)); ALSO(old_canary_utf8(a, n) == r);
}
static void hex_write(void) { size_t n = length(); TO_READ(u8, a, 0, n); TO_WRITE(u8, out, 1, 2 * n); bytes_(a, n); static u8 want[SPACE]; plain_hex_write(a, n, want); canary_hex_write(a_, n, out); CHECK(bits_same(out, want, 2 * n)); }
static void hex_read(void) {
    size_t n = length(); TO_READ(u8, a, 0, 2 * n); TO_WRITE(u8, out, 1, n); for (size_t i = 0; i < 2 * n; i++) a[i] = (u8)"0123456789abcdefABCDEF"[below(22)];
    if (n && below(2)) a[below(2 * n)] = below(2) ? (u8)any() : (u8)"/:@G`g\0\xff"[below(8)];
    static u8 want[SPACE]; i32 w = plain_hex_read(a, n, want), r = canary_hex_read(a_, n, out); CHECK(r == w); if (w) CHECK(bits_same(out, want, n));
}
static void base64_write(void) { size_t n = length(), m = (4 * n + 8 + 2) / 3 + below(3); TO_READ(u8, a, 0, n); TO_WRITE(u8, out, 1, m); bytes_(a, n); static u8 want[SPACE]; size_t w = plain_base64_write(a, n, want); CHECK(canary_base64_write(a_, n, out, m) == w); CHECK(bits_same(out, want, w)); }
static void base64_read(void) {
    size_t l = length(); static u8 b[SPACE], t[SPACE]; bytes_(b, l); size_t n = plain_base64_write(b, l, t);
    if (n && below(2)) for (u64 k = below(2) + 1; k--;) t[below(4) ? below(n) : n - 1 - below(n < 4 ? n : 4)] = below(3) ? (u8)"=+/A9z- \n\x80\xff\0QgB"[below(15)] : (u8)any();
    if (below(5) == 0) n = below(n + 1);
    size_t m = (3 * n + 3) / 4 + (below(3) ? 0 : below(5)); TO_READ(u8, a, 0, n); memcpy(a, t, n); TO_WRITE(u8, out, 1, m); static u8 want[SPACE], third[SPACE]; (void)third;
    i64 w = plain_base64_read(a, n, want), r = canary_base64_read(a_, n, out, m); CHECK(r == w); if (w > 0) CHECK(bits_same(out, want, (size_t)w)); ALSO(old_canary_base64_read(a, n, third, m) == r);
}
static void number_read(void) {
    char t[80]; size_t n = 0; for (u64 k = below(4) ? 0 : below(30); k--;) t[n++] = '0';
    unsigned __int128 v = below(2) ? hard64() : below(2) ? (unsigned __int128)~0ull + below(20) : (unsigned __int128)any() * (1 + below(100)); char d[40]; int k = 0; do d[k++] = (char)('0' + (int)(v % 10)); while (v /= 10);
    if (below(10)) while (k) t[n++] = d[--k];
    if (below(2)) t[n++] = "\0/:a9 -\xb1"[below(8)];
    TO_READ(u8, a, 0, n); memcpy(a, t, n); TO_WRITE(u64, out, 1, 1); u64 w = *out = any(), third = w; (void)third;
    size_t r = plain_number_read(a, n, &w); CHECK(canary_number_read(a_, n, out) == r); CHECK(*out == w); ALSO(old_canary_number_read(a, n, &third) == r && third == w);
}
static void number_write(void) {
    u64 v = hard64(), ten = 1; for (u64 k = below(20); k--;) ten *= 10; if (below(2)) v = ten - below(2); if (below(8) == 0) v = 99999999 + below(3);
    TO_WRITE(u8, out, 0, 20); u8 want[20]; size_t k = plain_number_write(v, want); CHECK(canary_number_write(v, out) == k); CHECK(bits_same(out, want, k)); for (size_t i = k; i < 20; i++) CHECK(out[i] == 0 && "behind the digits");
}
static u8 j_[SPACE]; static size_t jn_;
static void say(const char *s) { while (*s) j_[jn_++] = (u8)*s++; }
static void gaps(void) { while (below(5) == 0) j_[jn_++] = (u8)" \n\r\t"[below(4)]; }
static void digits_(void) { do j_[jn_++] = (u8)('0' + below(10)); while (below(3)); }
static void text_(void) { say("\""); while (below(5)) { switch (below(9)) { case 0: j_[jn_++] = '\\'; j_[jn_++] = (u8)"\"\\/bfnrt"[below(8)]; break; case 1: say("\\u"); for (int k = 0; k < 4; k++) j_[jn_++] = (u8)"0123456789abcdefABCDEF"[below(22)]; break; case 2: say("\xc3\xa9"); break; default: j_[jn_++] = (u8)("abc /[]{},:0-"[below(13)]); } } say("\""); }
static void value_(int deep) {
    gaps();
    switch (below(deep < 6 && jn_ < 3000 ? 10 : 6)) {
        case 0: say("true"); break; case 1: say("false"); break; case 2: say("null"); break;
        case 3: case 4: if (below(3) == 0) say("-"); if (below(4) == 0) say("0"); else { j_[jn_++] = (u8)('1' + below(9)); if (below(2)) digits_(); } if (below(3) == 0) { say("."); digits_(); } if (below(4) == 0) { say(below(2) ? "e" : "E"); if (below(2)) say(below(2) ? "+" : "-"); digits_(); } break;
        case 5: text_(); break;
        case 6: case 7: say("["); gaps(); for (u64 k = below(5); k--;) { value_(deep + 1); if (k) say(","); } say("]"); break;
        default: say("{"); gaps(); for (u64 k = below(5); k--;) { gaps(); text_(); gaps(); say(":"); value_(deep + 1); if (k) say(","); } say("}");
    }
    gaps();
}
static void json(void) {
    jn_ = 0; value_(below(3) ? 0 : 5);
    if (below(20) == 0) { u64 k = below(400); jn_ = 0; for (u64 i = 0; i < k; i++) j_[jn_++] = '['; if (below(2)) for (u64 i = 0; i < k; i++) j_[jn_++] = ']'; }
    if (below(2)) for (u64 k = 1 + below(3); k-- && jn_;) {
        size_t at = below(jn_); u8 c = below(4) ? (u8)"{}[],:\"\\ue0-+.1tfn \0\x1f/EGA"[below(26)] : (u8)any();
        switch (below(3)) { case 0: j_[at] = c; break; case 1: memmove(j_ + at, j_ + at + 1, jn_ - at - 1); jn_--; break; default: memmove(j_ + at + 1, j_ + at, jn_ - at); j_[at] = c; jn_++; }
    }
    if (below(8) == 0) jn_ = below(jn_ + 1);
    size_t n = jn_; static u32 want[SPACE], third[SPACE]; (void)third; i64 w = plain_json(j_, n, want, n + 1);
    size_t room = w > 0 && below(3) ? (size_t)w : below(3) ? below(n + 2) : n + 1; if (room > SPACE / 16 - 100) room = SPACE / 16 - 100;
    w = plain_json(j_, n, want, room); int code = plain_json_in_code; (void)code;
    TO_READ(u8, a, 0, n); memcpy(a, j_, n); TO_WRITE(u32, t, 1, 4 * room);
    about_ = a; about_n = n;
    i64 r = canary_json(a_, n, t, room); if (r != w) printf("gave %lld, wanted %lld, room %zu of %zu bytes\n", (long long)r, (long long)w, room, n); CHECK(r == w); if (w > 0) CHECK(bits_same(t, want, 16 * (size_t)w));
#ifdef OLD
    /* 0.1 tells of a wrong digit behind \u only if four bytes are there at all. */
    i64 o = old_canary_json(a, n, third, room); CHECK((o == r || (code && o == -(i64)n - 1)) && "0.1"); if (w > 0) CHECK(bits_same(t, third, 16 * (size_t)w) && "0.1");
#endif
}
/* ---- hash */
static void sha256(void) {
    size_t n = length(); TO_READ(u8, a, 0, n); bytes_(a, n); TO_WRITE(u32, s, 1, 8); canary_sha256_start(s);
    size_t whole = n / 64, k = below(whole + 1); canary_sha256_blocks(s, a_, k); canary_sha256_blocks(s, a_ + 64 * k, whole - k);
    TO_READ(u8, end, 2, n % 64); memcpy(end, a + 64 * whole, n % 64); TO_WRITE(u8, out, 3, 128); bytes_(out, 128);
    u64 b = canary_sha256_end(end_, n % 64, n, out); CHECK(b == (n % 64 < 56 ? 1u : 2u)); canary_sha256_blocks(s, out, b);
    u8 want[32]; plain_sha256_whole(a, n, want); for (int i = 0; i < 32; i++) CHECK((u8)(s[i / 4] >> (24 - 8 * (i % 4))) == want[i]);
}
static void sha256_known(void) {
    static const char *t[] = {"", "abc", "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"}; static const u32 d[3][8] = {{0xe3b0c442, 0x98fc1c14, 0x9afbf4c8, 0x996fb924, 0x27ae41e4, 0x649b934c, 0xa495991b, 0x7852b855}, {0xba7816bf, 0x8f01cfea, 0x414140de, 0x5dae2223, 0xb00361a3, 0x96177a9c, 0xb410ff61, 0xf20015ad}, {0x248d6a61, 0xd20638b8, 0xe5c02693, 0x0c3e6039, 0xa33ce459, 0x64ff2167, 0xf6ecedd4, 0x19db06c1}};
    for (int i = 0; i < 3; i++) { u32 s[8]; u8 out[128]; canary_sha256_start(s); canary_sha256_blocks(s, out, canary_sha256_end((const u8 *)t[i], strlen(t[i]), strlen(t[i]), out)); CHECK(bits_same(s, d[i], 32)); }
}
static void crc32c(void) {
    size_t n = length(), k = below(n + 1); TO_READ(u8, a, 0, n); bytes_(a, n); u32 c = below(2) ? 0 : (u32)hard64();
    u32 r = canary_crc32c(UP(c, 32), a_, n); CHECK(r == plain_crc32c(c, a, n)); CHECK(canary_crc32c(UP(canary_crc32c(UP(c, 32), a_, k), 32), a_ + k, n - k) == r); ALSO(old_canary_crc32c(c, a, n) == r); CHECK(canary_crc32c(0, (const u8 *)"123456789", 9) == 0xe3069283);
}
static void hash(void) { size_t n = below(2) ? below(40) : length(); TO_READ(u8, a, 0, n); bytes_(a, n); u64 s = hard64(), r = canary_hash(a_, n, s); CHECK(r == plain_hash(a, n, s)); ALSO(old_canary_hash(a, n, s) == r); }
/* ---- sort */
#define SORT(name, T, bits) static void name(void) { size_t n = length(); TO_WRITE(T, a, 0, n); TO_WRITE(T, w, 1, n); static T want[SPACE / sizeof(T)]; u64 k = below(5), top = below(bits); \
    for (size_t i = 0; i < n; i++) a[i] = k == 0 ? (T)any() : k == 1 ? (T)hard64() : k == 2 ? (T)(any() >> (63 - top)) : k == 3 ? (T)i : (T)((u64)below(3) << top); memcpy(want, a, n * sizeof(T)); plain_##name(want, n); canary_##name(a, n, w); CHECK(bits_same(a, want, n * sizeof(T))); }
SORT(sort_u32, u32, 32) SORT(sort_u64, u64, 64)
static void order_u32(void) { size_t n = length(); TO_READ(u32, a, 0, n); u64 k = below(3); for (size_t i = 0; i < n; i++) a[i] = k ? (u32)hard64() : (u32)below(6); TO_WRITE(u32, o, 1, n); TO_WRITE(u64, w, 2, 2 * n); static u32 want[SPACE]; plain_order_u32(a, n, want); canary_order_u32(a_, n, o, w); CHECK(bits_same(o, want, 4 * n)); }
/* ---- tables */
static void map(void) {
    static const u8 sizes[] = {0, 1, 2, 3, 7, 16, 64, 100}; size_t c = sizes[below(8)], few = c + 3; const u64 none = ~0ull; TO_WRITE(u64, keys, 0, c); TO_WRITE(u64, values, 1, c); u64 key[128], value[128]; u8 in[128] = {0}; size_t have = 0;
    static u64 k3[128], v3[128]; for (size_t i = 0; i < c; i++) { keys[i] = k3[i] = none; values[i] = v3[i] = 0; } for (size_t i = 0; i < few; i++) { do key[i] = hard64(); while (key[i] == none); for (size_t j = 0; j < i; j++) if (key[j] == key[i]) { i--; break; } }
    const u64 *keys_ = (const u64 *)(read_[0] + piece_[0].from);
    for (size_t r = 0; r < 3 * c + 6; r++) {
        CHECK(canary_map_find(keys_, c, none) == c); CHECK(canary_map_put(keys, values, c, none, 1) == c);
        size_t i = below(few); u64 p = canary_map_find(keys_, c, key[i]); CHECK(in[i] ? p < c && keys[p] == key[i] && values[p] == value[i] : p == c);
        if (in[i] && below(2)) { canary_map_drop(keys, values, c, p); in[i] = 0; have--; ALSO((old_canary_map_drop(k3, v3, c, p), 1)); }
        else { u64 v = any(), q = canary_map_put(keys, values, c, key[i], v); if (!in[i] && have == c) CHECK(q == c); else { CHECK(q < c && keys[q] == key[i] && values[q] == v); value[i] = v; have += !in[i]; in[i] = 1; } ALSO(old_canary_map_put(k3, v3, c, key[i], v) == q); }
        ALSO(bits_same(k3, keys, 8 * c)); size_t full = 0; for (size_t j = 0; j < c; j++) full += keys[j] != none; CHECK(full == have);
    }
    canary_map_drop(keys, values, c, c + below(3)); for (size_t i = 0; i < few; i++) { u64 p = canary_map_find(keys_, c, key[i]); CHECK(in[i] ? p < c && values[p] == value[i] : p == c); }
    /* Any contents: nothing but the memory of the map, and an end */
    for (size_t i = 0; i < c; i++) keys[i] = below(3) ? hard64() : any(); canary_map_drop(keys, values, c, below(c + 1)); CHECK(canary_map_put(keys, values, c, hard64(), 1) <= c); CHECK(canary_map_find(keys_, c, hard64()) <= c);
}
static void where_u32(void) { size_t n = length(); TO_READ(u32, a, 0, n); TO_WRITE(u32, out, 1, n); u64 k = below(3); for (size_t i = 0; i < n; i++) a[i] = k ? (u32)hard64() : (u32)below(10); u32 l = k ? (u32)hard64() : (u32)below(10), h = k ? (u32)hard64() : (u32)below(12); static u32 want[SPACE]; size_t w = plain_where_u32(a, n, l, h, want); CHECK(canary_where_u32(a_, n, UP(l, 32), UP(h, 32), out) == w); CHECK(bits_same(out, want, 4 * w)); }
static void take_u32(void) { size_t n = length(), m = length(); TO_READ(u32, a, 0, n); TO_READ(u32, w, 1, m); TO_WRITE(u32, out, 2, m); for (size_t i = 0; i < n; i++) a[i] = (u32)any(); u64 good = below(3); for (size_t i = 0; i < m; i++) w[i] = n && (good || below(m)) ? (u32)below(n) : (u32)(n + (below(2) ? 0 : below(~0u - n))); static u32 want[SPACE]; size_t k = plain_take_u32(a, n, w, m, want); CHECK(canary_take_u32(a_, n, w_, m, out) == k); CHECK(bits_same(out, want, 4 * k)); }
static void sum_by_u32(void) { size_t n = length(), g = below(4) ? below(20) : length(); TO_READ(u32, v, 0, n); TO_READ(u32, w, 1, n); TO_WRITE(u64, s, 2, g); static u64 want[SPACE]; for (size_t i = 0; i < g; i++) want[i] = s[i] = hard64(); u64 good = below(3); for (size_t i = 0; i < n; i++) { v[i] = (u32)hard64(); w[i] = g && (good || below(n)) ? (u32)below(g) : (u32)g; } size_t k = plain_sum_by_u32(v, w, n, want, g); CHECK(canary_sum_by_u32(v_, w_, n, s, g) == k); CHECK(bits_same(s, want, 8 * g)); }
static void join_u32(void) {
    size_t n = below(80), m = below(80); u64 few = below(2) ? 6 : 100; TO_READ(u32, a, 0, n); TO_READ(u32, b, 1, m); for (size_t i = 0; i < n; i++) a[i] = (u32)(0 - below(few)); for (size_t i = 0; i < m; i++) b[i] = (u32)(0 - below(few)); plain_sort_u32(a, n); plain_sort_u32(b, m);
    static u32 want[SPACE]; size_t all = plain_join_u32(a, n, b, m, want, SPACE / 2), room = below(3) ? all : all + 3 - below(all < 3 ? all + 1 : 6); TO_WRITE(u32, out, 2, 2 * room); size_t w = all < room ? all : room; CHECK(canary_join_u32(a_, n, b_, m, out, room) == w); CHECK(bits_same(out, want, 8 * w));
    /* Not sorted: any answer, but inside */
    for (size_t i = 0; i < n; i++) a[i] = (u32)below(5); for (size_t i = 0; i < m; i++) b[i] = (u32)below(5); CHECK(canary_join_u32(a_, n, b_, m, out, room) <= room);
}
/* ---- graph */
static void lives(i64 *l, size_t n, i64 *t) { u64 k = below(3); for (size_t i = 0; i < n; i++) { l[2 * i] = k ? (i64)below(20) - 10 : (i64)hard64(); l[2 * i + 1] = k ? l[2 * i] + (i64)below(12) - 1 : (i64)hard64(); } *t = k ? (i64)below(24) - 12 : (i64)hard64(); }
static void alive(void) { size_t n = length(); TO_READ(i64, l, 0, 2 * n); TO_WRITE(u32, out, 1, n); i64 t; lives(l, n, &t); static u32 want[SPACE]; size_t w = plain_alive(l, n, t, want); CHECK(canary_alive(l_, n, t, out) == w); CHECK(bits_same(out, want, 4 * w)); }
static void within(void) { size_t n = length(); TO_READ(i64, l, 0, 2 * n); TO_READ(f32, p, 1, 6 * n); TO_READ(f32, b, 2, 6); TO_WRITE(u32, out, 3, n); i64 t; lives(l, n, &t); u64 k = below(3); for (size_t i = 0; i < 6 * n; i++) p[i] = k ? (f32)below(9) - (i % 6 < 3 ? 2 : 0) : hard_f32(); for (int i = 0; i < 6; i++) b[i] = k ? (f32)below(9) : hard_f32(); static u32 want[SPACE]; size_t w = plain_within(p, l, n, b, t, want); CHECK(canary_within(p_, l_, n, b_, t, out) == w); CHECK(bits_same(out, want, 4 * w)); }
static void graph(void) {
    static const u16 many[] = {1, 1, 2, 3, 7, 20, 60, 150}; size_t n = below(20) ? many[below(8)] : 0, m = n ? below(3 * n) : 0; int down = below(3) != 0; TO_READ(u32, from, 0, m); TO_READ(u32, target, 1, m);
    for (size_t j = 0; j < m; j++) { u32 a = (u32)below(n), b = (u32)below(n); if (down && b < a) { u32 c = a; a = b; b = c; } if (down && a == b) { if (b + 1 < n) b++; else if (a) a--; else { m = j; break; } } from[j] = a; target[j] = b; }
    if (piece_[0].bytes != 4 * m) return;     /* no links between one node and itself: next time */
    TO_WRITE(u32, first, 2, n + 1); TO_WRITE(u32, to, 3, m); static u32 f[SPACE], l[SPACE]; const u32 *first_ = (const u32 *)(read_[2] + piece_[2].from), *to_ = (const u32 *)(read_[3] + piece_[3].from);
    if (m && below(8) == 0) { u32 *x = below(2) ? from : target; x[below(m)] = below(2) ? (u32)n : (u32)hard64() | 0x80000000; CHECK(canary_links(from_, target_, m, first, n, to) == 0); return; }
    CHECK(plain_links(from, target, m, f, n, l) == 1); CHECK(canary_links(from_, target_, m, first, n, to) == 1); CHECK(bits_same(first, f, 4 * n + 4)); CHECK(bits_same(to, l, 4 * m));
    TO_WRITE(u32, layer, 4, n); TO_WRITE(u32, order, 5, n); static u32 want[SPACE], place[SPACE], third[SPACE], o3[SPACE]; (void)third; (void)o3; size_t k = plain_layers(from, target, m, n, want); CHECK(canary_layers(first_, n, to_, m, layer, order) == k); CHECK(bits_same(layer, want, 4 * n));
    for (size_t i = 0; i < n; i++) place[i] = 0xffffffff; for (size_t i = 0; i < k; i++) { CHECK(order[i] < n && place[order[i]] == 0xffffffff); place[order[i]] = (u32)i; }
    for (size_t j = 0; j < m; j++) if (place[target[j]] != 0xffffffff) CHECK(place[from[j]] < place[target[j]]); ALSO(old_canary_layers(first, n, to, m, third, o3) == k && bits_same(order, o3, 4 * k));
    static u8 start[SPACE]; for (size_t i = 0; i < n; i++) { start[i] = below(n) < 1 + below(3); layer[i] = start[i] ? 0 : below(3) ? 0xffffffff : 1 + (u32)below(9); }
    k = plain_reach(from, target, m, n, start, want); for (size_t i = 0; i < n; i++) third[i] = layer[i]; CHECK(canary_reach(first_, n, to_, m, layer, order) == k); CHECK(bits_same(layer, want, 4 * n)); ALSO(old_canary_reach(first, n, to, m, third, o3) == k && bits_same(order, o3, 4 * k));
}
/* Any numbers at all in the columns: nothing but the memory of the contract, an end, and the result it promises */
static void graph_garbage(void) {
    size_t n = below(40), m = below(80); TO_READ(u32, first, 0, n + 1); TO_READ(u32, to, 1, m); TO_WRITE(u32, layer, 2, n); TO_WRITE(u32, order, 3, n); u64 k = below(3);
    for (size_t i = 0; i <= n; i++) first[i] = k ? (u32)below(m + 3) : (u32)hard64(); for (size_t i = 0; i < m; i++) to[i] = k ? (u32)below(n + 2) : (u32)hard64(); for (size_t i = 0; i < n; i++) layer[i] = (u32)below(3);
    static u32 l3[256], o3[256]; (void)l3; (void)o3; for (size_t i = 0; i < n; i++) l3[i] = layer[i];
    u64 r = canary_reach(first_, n, to_, m, layer, order); CHECK(r <= n); ALSO(old_canary_reach(first, n, to, m, l3, o3) == r && bits_same(layer, l3, 4 * n));
    CHECK(canary_layers(first_, n, to_, m, layer, order) <= n);
}
static void place(void) { size_t n = length(); TO_READ(u32, l, 0, n); TO_READ(u32, g, 1, n); TO_WRITE(u32, c, 2, n); TO_WRITE(f32, p, 3, 6 * n); u64 k = below(4); for (size_t i = 0; i < n; i++) { l[i] = k ? (u32)below(9) : (u32)hard64(); g[i] = k ? (u32)below(3) : (u32)hard64(); } static f32 want[SPACE]; plain_place(l, g, n, want); canary_place(l_, g_, n, c, p); CHECK(bits_same(p, want, 24 * n)); }
/* ---- threads, by one alone. More of them: threads.c */
static void alone(void) {
    TO_WRITE(u64, p, 0, 1); u64 a = *p = hard64(), v = hard64(); CHECK(canary_add(p, v) == a && *p == a + v);
    u64 n = below(3) ? below(30) : below((1ull << 48) + 1), step = below(3) ? 1 + below(9) : hard64() | 1, at = *p = below(3) ? 0 : hard64(); for (int k = 0; k < 40; k++) { u64 w = at < n ? at : n; CHECK(canary_next(p, step, n) == w); if (at < n) at += step < n - at ? step : n - at; CHECK(*p == at); }
    TO_WRITE(u32, lock, 1, 1); *lock = 0; CHECK(canary_try_lock(lock) == 1); CHECK(canary_try_lock(lock) == 0 && *lock); canary_unlock(lock); CHECK(*lock == 0 && canary_try_lock(lock) == 1);
    for (int queue = 0; queue < 2; queue++) {
        size_t c = (size_t)1 << (queue + below(5)); TO_WRITE(u64, turns, 2, 9); TO_WRITE(u64, cells, 3, (queue + 1) * c); TO_WRITE(u64, out, 4, 1); memset(turns, 0, 72); u64 put = 0, taken = 0; static u64 were[400];
        if (queue) { memset(cells, 0xee, 16 * c); canary_queue_start(turns, cells, c); } else if (below(2)) turns[0] = turns[8] = 0 - below(c) - 1;     /* the counts may go around */
        for (int k = 0; k < 200; k++) {
            if (below(2)) { u64 x = any(); i32 r = queue ? canary_queue_put(turns, cells, c, x, UP(3, 32)) : canary_ring_put(turns, cells, c, x); CHECK(r == (put - taken < c)); if (r) were[put++] = x; }
            else { u64 was = *out = any(); i32 r = queue ? canary_queue_take(turns, cells, c, out, UP(3, 32)) : canary_ring_take(turns, cells, c, out); CHECK(r == (put > taken)); CHECK(*out == (r ? were[taken] : was)); taken += (u64)r; }
        }
        if (queue) { CHECK(canary_queue_put(turns, cells, c, 1, UP(0, 32)) == -1); CHECK(canary_queue_take(turns, cells, c, out, UP(0, 32)) == -1); }
    }
}
/* Counts and turns that nobody would write, and a c that is no power of two: nothing but the memory of the contract, an end, and the result it promises */
static void alone_garbage(void) {
    size_t c = 1 + below(40); TO_WRITE(u64, at, 0, 9); TO_WRITE(u64, cells, 1, 2 * (c + 1)); TO_WRITE(u64, out, 2, 1); for (int i = 0; i < 9; i++) at[i] = hard64();
    for (int k = 0; k < 20; k++) {
        if (below(2)) at[0] = at[8] + below(3) - 1; for (size_t i = 0; i < 2 * c + 2; i++) cells[i] = below(2) ? at[below(2) * 8] + below(3) - 1 : hard64();
        i32 r = canary_ring_put(at, cells + 2 + c, c, any()); CHECK(r == 0 || r == 1); r = canary_ring_take(at, cells + 2 + c, c, out); CHECK(r == 0 || r == 1);
        r = canary_queue_put(at, cells, c + 1, any(), UP(below(5), 32)); CHECK(r >= -1 && r <= 1); r = canary_queue_take(at, cells, c + 1, out, UP(below(5), 32)); CHECK(r >= -1 && r <= 1);
    }
    canary_queue_start(at, cells, c + 1); CHECK(at[0] == 0 && at[8] == 0); for (size_t i = 0; i <= c; i++) CHECK(cells[2 * i] == i);
}
/* ---- given as bytes. What the processor does not have is not tried. */
#if defined(__x86_64__)
#include <cpuid.h>
static int has(int sha) { u32 a, b, c, d; if (!__get_cpuid(1, &a, &b, &c, &d) || !(c >> 20 & 1)) return 0; return !sha || (__get_cpuid_count(7, 0, &a, &b, &c, &d) && b >> 29 & 1); }
#else
#include <sys/auxv.h>
static int has(int sha) { return getauxval(AT_HWCAP) >> (sha ? 6 : 7) & 1; }
#endif
static void given_sums(void) {
    size_t n = length(); TO_READ(f64, a, 0, n); TO_READ(f64, b, 1, n); FILL(a, n, tame_f64(), hard_f64()) FILL(b, n, tame_f64(), hard_f64()) TO_READ(f32, c, 2, n); TO_READ(f32, d, 3, n); FILL(c, n, (f32)tame_f64(), hard_f32()) FILL(d, n, (f32)tame_f64(), hard_f32())
    f64 s = canary_sum_f64_v(a_, n), t = canary_dot_f64_v(a_, b_, n); f32 u = canary_dot_f32_v(c_, d_, n); CHECK(same_f64(s, plain_sum_f64_v(a, n))); CHECK(same_f64(t, plain_dot_f64_v(a, b, n))); CHECK(same_f32(u, plain_dot_f32_v(c, d, n)));
    ALSO(same_f64(s, old_canary_sum_f64(a, n))); ALSO(same_f64(t, old_canary_dot_f64(a, b, n))); ALSO(same_f32(u, old_canary_dot_f32(c, d, n)));
}
static void given_lanes(void) {
    size_t n = length() + 1; TO_WRITE(f32, a, 0, n); TO_READ(f32, b, 1, n); static f32 want[SPACE / 4]; FILL(a, n, (f32)tame_f64(), hard_f32()) FILL(b, n, (f32)tame_f64(), hard_f32()) memcpy(want, a, 4 * n); f32 k = hard_f32(); plain_add_f32(want, b, n, k); canary_add_f32_v(a, b_, n, k); for (size_t i = 0; i < n; i++) CHECK(same_f32(a[i], want[i]));
    TO_READ(i32, c, 2, n); TO_WRITE(i32, out, 3, 2); u64 h = below(3); for (size_t i = 0; i < n; i++) c[i] = h ? (i32)hard64() : (i32)below(5) - 2; i32 w[2]; plain_range_i32(c, n, w); canary_range_i32_v(c_, n, out); CHECK(bits_same(out, w, 8));
}
static void given_crc32c(void) { if (!has(0)) return; size_t n = length(); TO_READ(u8, a, 0, n); bytes_(a, n); u32 c = (u32)hard64(); CHECK(canary_crc32c_ni(UP(c, 32), a_, n) == plain_crc32c(c, a, n)); }
static void given_sha256(void) { if (!has(1)) return; size_t n = length() / 8; TO_READ(u8, a, 0, 64 * n); bytes_(a, 64 * n); TO_WRITE(u32, s, 1, 8); u32 w[8]; for (int i = 0; i < 8; i++) w[i] = s[i] = (u32)hard64(); plain_sha256(w, a, n); canary_sha256_blocks_ni(s, a_, n); CHECK(bits_same(s, w, 32)); }
#define T(name) {#name, name, 0}
#define T_(name, times) {#name, name, times}
static const struct test tests[] = {T(move), T(move_apart), T(set), T(compare), T(same), T(find_u8), T(count_u8), T(find_text), T_(below_u32, 2), T_(below_u64, 2),
    T(sum_u32), T(sum_f64), T(dot_f64), T(dot_f32), T(add_f32), T(range_i32), T(random_),
    T(utf8), T(hex_write), T(hex_read), T(base64_write), T(base64_read), T(number_read), T(number_write), T(json), T(sha256), T_(sha256_known, 1000), T(crc32c), T(hash), T_(sort_u32, 4), T_(sort_u64, 4), T_(order_u32, 4),
    T_(map, 20), T(where_u32), T(take_u32), T(sum_by_u32), T(join_u32), T(alive), T(within), T_(graph, 10), T(graph_garbage), T_(place, 8), T_(alone, 4), T_(alone_garbage, 4), T(given_sums), T(given_lanes), T(given_crc32c), T(given_sha256)};
int main(int argc, char **argv) { return judge(tests, sizeof tests / sizeof *tests, argc, argv); }
