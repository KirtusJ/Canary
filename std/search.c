#include "canary_std.h"

/* The first place of x, or n */
size_t canary_find_u8(const u8 *a, size_t n, u8 x) {
    size_t i = 0;
#if V3
    if (n >= 32) {
        v8 y = _mm256_set1_epi8((char)x);
        size_t last = n - 32;
        if (n >= 128) for (; i <= n - 128; i += 128) {
            v8 p = _mm256_cmpeq_epi8(load(a + i), y), q = _mm256_cmpeq_epi8(load(a + i + 32), y), r = _mm256_cmpeq_epi8(load(a + i + 64), y), s = _mm256_cmpeq_epi8(load(a + i + 96), y);
            v8 all = _mm256_or_si256(_mm256_or_si256(p, q), _mm256_or_si256(r, s));
            if (unlikely(!_mm256_testz_si256(all, all))) break;
        }
        if (i > last) i = last;
        for (;;) {
            u32 m = (u32)_mm256_movemask_epi8(_mm256_cmpeq_epi8(load(a + i), y));
            if (m) return i + (size_t)__builtin_ctz(m);
            if (i == last) return n;
            i += 32;
            if (i > last) i = last;
        }
    }
#endif
    if (n >= 8) {
        u64 y = x * 0x0101010101010101ull;
        size_t last = n - 8;
        for (;;) {
            u64 w = rd64(a + i) ^ y;
            u64 m = (w - 0x0101010101010101ull) & ~w & 0x8080808080808080ull;
            if (m) return i + (size_t)(__builtin_ctzll(m) >> 3);
            if (i == last) return n;
            i += 8;
            if (i > last) i = last;
        }
    }
    for (; i < n; i++) if (a[i] == x) return i;
    return n;
}
size_t canary_count_u8(const u8 *a, size_t n, u8 x) {
    size_t c = 0, i = 0;
#if V3
    if (n < 32) goto rest;
    v8 y = _mm256_set1_epi8((char)x), zero = _mm256_setzero_si256(), all = zero;
    while (n - i >= 128) {
        /* 255 rounds before a byte can be full */
        size_t rounds = (n - i) / 128;
        if (rounds > 63) rounds = 63;
        v8 s = zero;
        for (; rounds; rounds--, i += 128) {
            s = _mm256_sub_epi8(s, _mm256_cmpeq_epi8(load(a + i), y));
            s = _mm256_sub_epi8(s, _mm256_cmpeq_epi8(load(a + i + 32), y));
            s = _mm256_sub_epi8(s, _mm256_cmpeq_epi8(load(a + i + 64), y));
            s = _mm256_sub_epi8(s, _mm256_cmpeq_epi8(load(a + i + 96), y));
        }
        all = _mm256_add_epi64(all, _mm256_sad_epu8(s, zero));
    }
    __m128i h = _mm_add_epi64(_mm256_castsi256_si128(all), _mm256_extracti128_si256(all, 1));
    c = (u64)_mm_extract_epi64(h, 0) + (u64)_mm_extract_epi64(h, 1);
    for (; n - i >= 32; i += 32) c += (size_t)__builtin_popcount((u32)_mm256_movemask_epi8(_mm256_cmpeq_epi8(load(a + i), y)));
    if (n - i >= 16) { __m128i z = _mm_cmpeq_epi8(_mm_loadu_si128((const __m128i *)(a + i)), _mm_set1_epi8((char)x)); c += (size_t)__builtin_popcount((u32)_mm_movemask_epi8(z)); i += 16; }
rest:
#endif
    for (; i < n; i++) c += a[i] == x;
    return c;
}
/* The first place of the text b in a, or n. Compares the first and the last letter of b at many places at once. */
size_t canary_find_text(const u8 *a, size_t n, const u8 *b, size_t m) {
    if (m == 0) return 0;
    if (m > n) return n;
    size_t places = n - m + 1, i = 0;
    u8 first = b[0], end = b[m - 1];
#if V3
    if (places >= 32) for (; i <= places - 32; i += 32) {
        v8 f = _mm256_set1_epi8((char)first), e = _mm256_set1_epi8((char)end);
        u32 k = (u32)_mm256_movemask_epi8(_mm256_and_si256(_mm256_cmpeq_epi8(load(a + i), f), _mm256_cmpeq_epi8(load(a + i + m - 1), e)));
        while (k) {
            size_t p = i + (size_t)__builtin_ctz(k), j = 1;
            k = _blsr_u32(k);
            while (j < m && a[p + j] == b[j]) j++;
            if (j >= m) return p;
        }
    }
#endif
    for (; i < places; i++) {
        if (a[i] != first || a[i + m - 1] != end) continue;
        size_t j = 1;
        while (j < m && a[i + j] == b[j]) j++;
        if (j >= m) return i;
    }
    return n;
}
/* In a sorted array: how many are below x. No branch depends on the numbers. */
#define BOUND(name, T) size_t name(const T *a, size_t n, T x) { \
    size_t low = 0; \
    while (n > 1) { size_t half = n / 2; low += a[low + half - 1] < x ? half : 0; n -= half; } \
    if (n) low += a[low] < x; \
    return low; }
BOUND(canary_below_u32, u32)
BOUND(canary_below_u64, u64)
