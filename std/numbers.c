#include "canary_std.h"

u64 canary_sum_u32(const u32 *a, size_t n) {
    u64 s = 0;
    size_t i = 0;
#if V3
    v8 p = _mm256_setzero_si256(), q = p, low = _mm256_set1_epi64x(0xffffffff);
    if (n >= 16) for (; i <= n - 16; i += 16) {
        v8 x = load(a + i), y = load(a + i + 8);
        p = _mm256_add_epi64(p, _mm256_add_epi64(_mm256_and_si256(x, low), _mm256_and_si256(y, low)));
        q = _mm256_add_epi64(q, _mm256_add_epi64(_mm256_srli_epi64(x, 32), _mm256_srli_epi64(y, 32)));
    }
    p = _mm256_add_epi64(p, q);
    __m128i h = _mm_add_epi64(_mm256_castsi256_si128(p), _mm256_extracti128_si256(p, 1));
    s = (u64)_mm_extract_epi64(h, 0) + (u64)_mm_extract_epi64(h, 1);
#endif
    for (; i < n; i++) s += a[i];
    return s;
}
/* Fractions are added in eight rows of 16 bytes, then the rows. The order is always the same, so the result is, too. */
#if V3
#define ROWS(T, V) typedef T V __attribute__((vector_size(32)));
#define FOLD(V, T, term, rest) \
    V p = {0}, q = {0}, r = {0}, s = {0}; \
    size_t i = 0; \
    const size_t k = 32 / sizeof(T); \
    if (n >= 4 * k) for (; i <= n - 4 * k; i += 4 * k) { p += term(V, i); q += term(V, i + k); r += term(V, i + 2 * k); s += term(V, i + 3 * k); } \
    p = (p + q) + (r + s); \
    T t = 0; \
    for (size_t j = 0; j < k; j++) t += p[j]; \
    for (; i < n; i++) t += rest; \
    return t;
#else
#define ROWS(T, V) typedef T V __attribute__((vector_size(16)));
#define FOLD(V, T, term, rest) \
    V p = {0}, q = {0}, r = {0}, s = {0}, p_ = {0}, q_ = {0}, r_ = {0}, s_ = {0}; \
    size_t i = 0; \
    const size_t k = 16 / sizeof(T); \
    if (n >= 8 * k) for (; i <= n - 8 * k; i += 8 * k) { \
        p += term(V, i); p_ += term(V, i + k); q += term(V, i + 2 * k); q_ += term(V, i + 3 * k); \
        r += term(V, i + 4 * k); r_ += term(V, i + 5 * k); s += term(V, i + 6 * k); s_ += term(V, i + 7 * k); } \
    p = (p + q) + (r + s); p_ = (p_ + q_) + (r_ + s_); \
    T t = 0; \
    for (size_t j = 0; j < k; j++) t += p[j]; \
    for (size_t j = 0; j < k; j++) t += p_[j]; \
    for (; i < n; i++) t += rest; \
    return t;
#endif
ROWS(f64, v64)
ROWS(f32, v32)
#define ONE(V, i) ({ V x; __builtin_memcpy(&x, a + (i), sizeof x); x; })
#define BOTH(V, i) ({ V x, y; __builtin_memcpy(&x, a + (i), sizeof x); __builtin_memcpy(&y, b + (i), sizeof x); x * y; })
f64 canary_sum_f64(const f64 *a, size_t n) { FOLD(v64, f64, ONE, a[i]) }
f64 canary_dot_f64(const f64 *a, const f64 *b, size_t n) { FOLD(v64, f64, BOTH, a[i] * b[i]) }
f32 canary_dot_f32(const f32 *a, const f32 *b, size_t n) { FOLD(v32, f32, BOTH, a[i] * b[i]) }
/* a := a + k · b */
void canary_add_f32(f32 *R a, const f32 *R b, size_t n, f32 k) {
    size_t i = 0;
#if V3
    __m256 x = _mm256_set1_ps(k);
#define STEP(o) _mm256_storeu_ps(a + i + o, _mm256_add_ps(_mm256_loadu_ps(a + i + o), _mm256_mul_ps(x, _mm256_loadu_ps(b + i + o))));
    if (n >= 32) for (; i <= n - 32; i += 32) { STEP(0) STEP(8) STEP(16) STEP(24) }
    if (n >= 8) for (; i <= n - 8; i += 8) STEP(0)
#endif
    for (; i < n; i++) a[i] += k * b[i];
}
/* The smallest and the largest */
void canary_range_i32(const i32 *R a, size_t n, i32 *R out) {
    i32 low = a[0], high = a[0];
    size_t i = 0;
#if V3
    if (n >= 8) {
        v8 p = load(a + n - 8), q = p, r = p, s = p;
        if (n >= 16) for (; i <= n - 16; i += 16) { v8 x = load(a + i), y = load(a + i + 8); p = _mm256_min_epi32(p, x); q = _mm256_max_epi32(q, x); r = _mm256_min_epi32(r, y); s = _mm256_max_epi32(s, y); }
        if (i <= n - 8) { v8 x = load(a + i); p = _mm256_min_epi32(p, x); q = _mm256_max_epi32(q, x); }
        p = _mm256_min_epi32(p, r); q = _mm256_max_epi32(q, s);
        __m128i l = _mm_min_epi32(_mm256_castsi256_si128(p), _mm256_extracti128_si256(p, 1)), h = _mm_max_epi32(_mm256_castsi256_si128(q), _mm256_extracti128_si256(q, 1));
        l = _mm_min_epi32(l, _mm_shuffle_epi32(l, 0x4e)); h = _mm_max_epi32(h, _mm_shuffle_epi32(h, 0x4e));
        l = _mm_min_epi32(l, _mm_shuffle_epi32(l, 0xb1)); h = _mm_max_epi32(h, _mm_shuffle_epi32(h, 0xb1));
        out[0] = _mm_cvtsi128_si32(l); out[1] = _mm_cvtsi128_si32(h);
        return;
    }
#endif
    for (; i < n; i++) { low = a[i] < low ? a[i] : low; high = a[i] > high ? a[i] : high; }
    out[0] = low; out[1] = high;
}
/* xoshiro256**: good numbers for simulations, not for secrets. */
u64 canary_random(u64 *s) {
    u64 r = s[1] * 5; r = (r << 7 | r >> 57) * 9;
    u64 t = s[1] << 17;
    s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t;
    s[3] = s[3] << 45 | s[3] >> 19;
    return r;
}
