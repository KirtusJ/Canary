#include "canary_std.h"

/* Copy. The two may overlap in any way. */
void *canary_move(void *d_, const void *s_, size_t n) {
    u8 *d = d_; const u8 *s = s_;
    if (n < 16) {
        if (n >= 8) { u64 a = rd64(s), b = rd64(s + n - 8); wr64(d, a); wr64(d + n - 8, b); return d_; }
        if (n >= 4) { u32 a = rd32(s), b = rd32(s + n - 4); wr32(d, a); wr32(d + n - 4, b); return d_; }
        if (n) { u8 a = s[0], b = s[n / 2], c = s[n - 1]; d[0] = a; d[n / 2] = b; d[n - 1] = c; }
        return d_;
    }
    if (n <= 32) { b16 a = rd16(s), b = rd16(s + n - 16); wr16(d, a); wr16(d + n - 16, b); return d_; }
#if V3
    if (n <= 64) { v8 a = load(s), b = load(s + n - 32); store(d, a); store(d + n - 32, b); _mm256_zeroupper(); return d_; }
    if ((u64)(d - s) >= n) {
        /* Forwards, the end first read and last written */
        v8 z = load(s + n - 32);
        if (n >= 4096) {
            /* The processor copies whole lines itself. */
            size_t left = n;
            _mm256_zeroupper();
            __asm__ volatile("rep movsb" : "+D"(d), "+S"(s), "+c"(left) : : "memory");
            return d_;
        }
        if (n > 128) {
            v8 y = load(s + n - 64), x = load(s + n - 96), w = load(s + n - 128), v = load(s);
            size_t i = n > 160 ? 32 - ((size_t)d & 31) : 0;
            do { v8 a = load(s + i), b = load(s + i + 32), c = load(s + i + 64), e = load(s + i + 96); store(d + i, a); store(d + i + 32, b); store(d + i + 64, c); store(d + i + 96, e); i += 128; } while (i < n - 128);
            store(d + n - 128, w); store(d + n - 96, x); store(d + n - 64, y); store(d, v);
        } else { v8 a = load(s), b = load(s + 32), y = load(s + n - 64); store(d, a); store(d + 32, b); store(d + n - 64, y); }
        store(d + n - 32, z);
    } else {
        v8 z = load(s), y = load(s + 32);
        size_t i = n;
        do { v8 a = load(s + i - 32), b = load(s + i - 64); store(d + i - 32, a); store(d + i - 64, b); i -= 64; } while (i > 64);
        store(d + 32, y); store(d, z);
    }
    _mm256_zeroupper();
#else
    if ((u64)(d - s) >= n) {
        b16 z = rd16(s + n - 16), y = rd16(s + n - 32);
        size_t i = 0;
        do { b16 a = rd16(s + i), b = rd16(s + i + 16); wr16(d + i, a); wr16(d + i + 16, b); i += 32; } while (i < n - 32);
        wr16(d + n - 32, y); wr16(d + n - 16, z);
    } else {
        b16 z = rd16(s), y = rd16(s + 16);
        size_t i = n;
        do { b16 a = rd16(s + i - 16), b = rd16(s + i - 32); wr16(d + i - 16, a); wr16(d + i - 32, b); i -= 32; } while (i > 32);
        wr16(d + 16, y); wr16(d, z);
    }
#endif
    return d_;
}
void *canary_set(void *d_, int v, size_t n) {
    u8 *d = d_;
    u64 x = (u8)v * 0x0101010101010101ull;
    if (n < 16) {
        if (n >= 8) { wr64(d, x); wr64(d + n - 8, x); return d_; }
        if (n >= 4) { wr32(d, (u32)x); wr32(d + n - 4, (u32)x); return d_; }
        if (n) { d[0] = (u8)v; d[n / 2] = (u8)v; d[n - 1] = (u8)v; }
        return d_;
    }
#if V3
    v8 y = _mm256_set1_epi8((char)v);
    if (n < 32) { wr16(d, (b16)_mm256_castsi256_si128(y)); wr16(d + n - 16, (b16)_mm256_castsi256_si128(y)); return d_; }
    if (n >= 2048) { size_t left = n; u8 *p = d; _mm256_zeroupper(); __asm__ volatile("rep stosb" : "+D"(p), "+c"(left) : "a"(v) : "memory"); return d_; }
    if (n > 128) { size_t i = n > 160 ? 32 - ((size_t)d & 31) : 0; store(d, y); do { store(d + i, y); store(d + i + 32, y); store(d + i + 64, y); store(d + i + 96, y); i += 128; } while (i < n - 128); store(d + n - 128, y); store(d + n - 96, y); }
    else if (n > 64) { store(d, y); store(d + 32, y); }
    else { store(d, y); store(d + n - 32, y); return d_; }
    store(d + n - 64, y); store(d + n - 32, y);
#else
    b16 y = (b16){0} + (u8)v;
    if (n > 32) { size_t i = 0; do { wr16(d + i, y); wr16(d + i + 16, y); i += 32; } while (i < n - 32); wr16(d + n - 32, y); }
    else wr16(d, y);
    wr16(d + n - 16, y);
#endif
    return d_;
}
/* Below, at or above 0, as the first byte that differs says */
int canary_compare(const void *a_, const void *b_, size_t n) {
    const u8 *a = a_, *b = b_;
    size_t i = 0;
#if V3
    if (n >= 32) {
        size_t last = n - 32;
        if (n >= 128) for (; i <= n - 128; i += 128) {
            v8 p = _mm256_xor_si256(load(a + i), load(b + i)), q = _mm256_xor_si256(load(a + i + 32), load(b + i + 32));
            v8 r = _mm256_xor_si256(load(a + i + 64), load(b + i + 64)), s = _mm256_xor_si256(load(a + i + 96), load(b + i + 96));
            v8 all = _mm256_or_si256(_mm256_or_si256(p, q), _mm256_or_si256(r, s));
            if (unlikely(!_mm256_testz_si256(all, all))) break;
        }
        if (i > last) i = last;
        for (;;) {
            u32 m = ~(u32)_mm256_movemask_epi8(_mm256_cmpeq_epi8(load(a + i), load(b + i)));
            if (unlikely(m)) { size_t k = (size_t)__builtin_ctz(m); return a[i + k] - b[i + k]; }
            if (i == last) return 0;
            i += 32;
            if (i > last) i = last;
        }
    }
#endif
    if (n >= 16) {
        /* Two words at once */
        for (; i <= n - 16; i += 16) if (unlikely((rd64(a + i) ^ rd64(b + i)) | (rd64(a + i + 8) ^ rd64(b + i + 8)))) break;
    }
    if (n >= 8) {
        size_t last = n - 8;
        if (i > last) i = last;
        for (;;) {
            u64 x = rd64(a + i), y = rd64(b + i);
            if (unlikely(x != y)) { x = __builtin_bswap64(x); y = __builtin_bswap64(y); return x < y ? -1 : 1; }
            if (i == last) return 0;
            i += 8;
            if (i > last) i = last;
        }
    }
    for (; i < n; i++) if (a[i] != b[i]) return a[i] - b[i];
    return 0;
}
/* 1 if all bytes are the same. The time it takes does not depend on what they are: for secrets. */
int canary_same(const u8 *a, const u8 *b, size_t n) {
    u64 d = 0;
    size_t i = 0;
#if V3
    if (n >= 32) {
        v8 p = _mm256_xor_si256(load(a + n - 32), load(b + n - 32));
        if (n >= 128) for (; i <= n - 128; i += 128) {
            v8 q = _mm256_or_si256(_mm256_xor_si256(load(a + i), load(b + i)), _mm256_xor_si256(load(a + i + 32), load(b + i + 32)));
            v8 r = _mm256_or_si256(_mm256_xor_si256(load(a + i + 64), load(b + i + 64)), _mm256_xor_si256(load(a + i + 96), load(b + i + 96)));
            p = _mm256_or_si256(p, _mm256_or_si256(q, r));
        }
        for (; i <= n - 32; i += 32) p = _mm256_or_si256(p, _mm256_xor_si256(load(a + i), load(b + i)));
        return _mm256_testz_si256(p, p);
    }
#else
    if (n >= 16) {
        b16 p = rd16(a + n - 16) ^ rd16(b + n - 16);
        for (; i <= n - 16; i += 16) p |= rd16(a + i) ^ rd16(b + i);
        u64 h[2]; __builtin_memcpy(h, &p, 16);
        d = h[0] | h[1];
        return (int)(1 ^ ((d | (0 - d)) >> 63));
    }
#endif
    if (n >= 8) { d = (rd64(a) ^ rd64(b)) | (rd64(a + n - 8) ^ rd64(b + n - 8)); return (int)(1 ^ ((d | (0 - d)) >> 63)); }
    for (; i < n; i++) { d |= (u64)(a[i] ^ b[i]); __asm__("" : "+r"(d)); }
    return (int)(1 ^ ((d | (0 - d)) >> 63));
}
