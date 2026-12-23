#include "canary_std.h"
#if defined(__ARM_FEATURE_CRC32)
#include <arm_acle.h>
#endif

static const u32 K[64] = {
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2};
#define ROT(x, k) ((x) >> (k) | (x) << (32 - (k)))
/* SHA-256 (FIPS 180-4), for whole blocks of 64 bytes. The state starts with canary_sha256_start. */
void canary_sha256_blocks(u32 *R s, const u8 *R a, size_t blocks) {
    u32 w[16];
    for (size_t b = 0; b < blocks; b++) {
        u32 A = s[0], B = s[1], C = s[2], D = s[3], E = s[4], F = s[5], G = s[6], H = s[7];
        for (size_t i = 0; i < 16; i++) w[i] = __builtin_bswap32(rd32(a + 64 * b + 4 * i));
        for (size_t i = 0; i < 64; i++) {
            if (i >= 16) {
                u32 x = w[(i + 1) & 15], y = w[(i + 14) & 15];
                w[i & 15] += w[(i + 9) & 15] + (ROT(x, 7) ^ ROT(x, 18) ^ x >> 3) + (ROT(y, 17) ^ ROT(y, 19) ^ y >> 10);
            }
            u32 t = H + (ROT(E, 6) ^ ROT(E, 11) ^ ROT(E, 25)) + (G ^ (E & (F ^ G))) + K[i] + w[i & 15];
            u32 u = (ROT(A, 2) ^ ROT(A, 13) ^ ROT(A, 22)) + ((A & B) | (C & (A | B)));
            H = G; G = F; F = E; E = D + t; D = C; C = B; B = A; A = t + u;
        }
        s[0] += A; s[1] += B; s[2] += C; s[3] += D; s[4] += E; s[5] += F; s[6] += G; s[7] += H;
    }
}
void canary_sha256_start(u32 *s) {
    s[0] = 0x6a09e667; s[1] = 0xbb67ae85; s[2] = 0x3c6ef372; s[3] = 0xa54ff53a; s[4] = 0x510e527f; s[5] = 0x9b05688c; s[6] = 0x1f83d9ab; s[7] = 0x5be0cd19;
}
/* The end of a text: puts what is left after the last whole block, the closing 1 and the length into one or two blocks.
   Gives how many. all: the length of the whole text in bytes. */
size_t canary_sha256_end(const u8 *R a, size_t n, u64 all, u8 *R out) {
    if (n > 63) n = 63;
    size_t blocks = n < 56 ? 1 : 2;
    for (size_t i = 0; i < 128; i++) out[i] = 0;
    for (size_t i = 0; i < n; i++) out[i] = a[i];
    out[n] = 0x80;
    wr64(out + 64 * blocks - 8, __builtin_bswap64(all * 8));
    return blocks;
}
#if defined(__SHA__)
void canary_sha256_blocks_ni(u32 *R s, const u8 *R a, size_t blocks) {
    const __m128i turn = _mm_set_epi64x(0x0c0d0e0f08090a0bll, 0x0405060700010203ll);
    __m128i x = _mm_shuffle_epi32(_mm_loadu_si128((const __m128i *)s), 0xb1), y = _mm_shuffle_epi32(_mm_loadu_si128((const __m128i *)(s + 4)), 0x1b);
    __m128i p = _mm_alignr_epi8(x, y, 8), q = _mm_blend_epi16(y, x, 0xf0);
    for (size_t b = 0; b < blocks; b++) {
        __m128i p0 = p, q0 = q;
        __m128i m0 = _mm_shuffle_epi8(_mm_loadu_si128((const __m128i *)(a + 64 * b)), turn), m1 = _mm_shuffle_epi8(_mm_loadu_si128((const __m128i *)(a + 64 * b + 16)), turn);
        __m128i m2 = _mm_shuffle_epi8(_mm_loadu_si128((const __m128i *)(a + 64 * b + 32)), turn), m3 = _mm_shuffle_epi8(_mm_loadu_si128((const __m128i *)(a + 64 * b + 48)), turn);
#define FOUR(m, i) { __m128i k = _mm_add_epi32(m, _mm_loadu_si128((const __m128i *)(K + i))); q = _mm_sha256rnds2_epu32(q, p, k); p = _mm_sha256rnds2_epu32(p, q, _mm_shuffle_epi32(k, 0x0e)); }
#define NEXT(m, n, o, l) m = _mm_sha256msg2_epu32(_mm_add_epi32(_mm_sha256msg1_epu32(m, n), _mm_alignr_epi8(l, o, 4)), l);
        FOUR(m0, 0) FOUR(m1, 4) FOUR(m2, 8) FOUR(m3, 12)
        NEXT(m0, m1, m2, m3) FOUR(m0, 16) NEXT(m1, m2, m3, m0) FOUR(m1, 20) NEXT(m2, m3, m0, m1) FOUR(m2, 24) NEXT(m3, m0, m1, m2) FOUR(m3, 28)
        NEXT(m0, m1, m2, m3) FOUR(m0, 32) NEXT(m1, m2, m3, m0) FOUR(m1, 36) NEXT(m2, m3, m0, m1) FOUR(m2, 40) NEXT(m3, m0, m1, m2) FOUR(m3, 44)
        NEXT(m0, m1, m2, m3) FOUR(m0, 48) NEXT(m1, m2, m3, m0) FOUR(m1, 52) NEXT(m2, m3, m0, m1) FOUR(m2, 56) NEXT(m3, m0, m1, m2) FOUR(m3, 60)
        p = _mm_add_epi32(p, p0); q = _mm_add_epi32(q, q0);
    }
    x = _mm_shuffle_epi32(p, 0x1b); y = _mm_shuffle_epi32(q, 0xb1);
    _mm_storeu_si128((__m128i *)s, _mm_blend_epi16(x, y, 0xf0));
    _mm_storeu_si128((__m128i *)(s + 4), _mm_alignr_epi8(y, x, 8));
}
#endif
/* CRC-32C (Castagnoli). Start with 0; the result of one part is the start of the next. */
u32 canary_crc32c(u32 c, const u8 *a, size_t n) {
    size_t i = 0;
    c = ~c;
#if defined(__SSE4_2__)
    u64 d = c;
    if (n >= 8) for (; i <= n - 8; i += 8) d = __builtin_ia32_crc32di(d, rd64(a + i));
    c = (u32)d;
    for (; i < n; i++) c = __builtin_ia32_crc32qi(c, a[i]);
#elif defined(__ARM_FEATURE_CRC32)
    if (n >= 8) for (; i <= n - 8; i += 8) c = __crc32cd(c, rd64(a + i));
    for (; i < n; i++) c = __crc32cb(c, a[i]);
#else
    for (; i < n; i++) { c ^= a[i]; for (int k = 0; k < 8; k++) c = c >> 1 ^ (0x82f63b78 & (0 - (c & 1))); }
#endif
    return ~c;
}
/* A good number for a table. Not for secrets: whoever knows the seed can make two texts with the same number. */
u64 canary_hash(const u8 *a, size_t n, u64 seed) {
    const u64 p = 0xa0761d6478bd642full, q = 0xe7037ed1a0b428dbull;
    u64 h = seed ^ p, x, y;
    size_t i = 0;
#define MIX(a, b) ({ unsigned __int128 m_ = (unsigned __int128)(a) * (b); (u64)m_ ^ (u64)(m_ >> 64); })
    if (n > 16) for (; n - i > 16; i += 16) h = MIX(rd64(a + i) ^ q, rd64(a + i + 8) ^ h);
    size_t left = n - i;
    if (left >= 8) { x = rd64(a + i); y = rd64(a + n - 8); }
    else if (left >= 4) { x = rd32(a + i); y = rd32(a + n - 4); }
    else if (left) { x = (u64)a[i] << 16 | (u64)a[i + left / 2] << 8 | a[n - 1]; y = 0; }
    else x = y = 0;
    h = MIX(x ^ q, y ^ h);
    return MIX(h ^ (u64)n, p);
}
