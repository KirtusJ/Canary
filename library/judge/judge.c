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
#ifdef OLD
#define ALSO(x) CHECK(x)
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
#define T(name) {#name, name, 0}
#define T_(name, times) {#name, name, times}
static const struct test tests[] = {T(move), T(move_apart), T(set), T(compare), T(same), T(find_u8), T(count_u8), T(find_text), T_(below_u32, 2), T_(below_u64, 2),
    T(sum_u32), T(sum_f64), T(dot_f64), T(dot_f32), T(add_f32), T(range_i32), T(random_)};
int main(int argc, char **argv) { return judge(tests, sizeof tests / sizeof *tests, argc, argv); }
