#include "canary_std.h"
/* Tables are columns: arrays of the same length. */
#define EMPTY (~0ull)
static inline size_t place(u64 key, size_t c) {
    u64 h = (key ^ key >> 32) * 0x9e3779b97f4a7c15ull;
    size_t i = (size_t)((unsigned __int128)(h ^ h >> 29) * c >> 64);
    return i < c ? i : 0;
}
/* A map in two columns. Before the first use all keys are set to 2^64 - 1, which means empty and cannot be a key.
   Gives the place of the key, new or old, or c if there is no room. */
size_t canary_map_put(u64 *R keys, u64 *R values, size_t c, u64 key, u64 value) {
    if (key == EMPTY || c == 0) return c;
    size_t i = place(key, c);
    for (size_t k = 0; k < c; k++) {
        if (keys[i] == key || keys[i] == EMPTY) { keys[i] = key; values[i] = value; return i; }
        i = i + 1 < c ? i + 1 : 0;
    }
    return c;
}
/* The place of the key, or c. */
size_t canary_map_find(const u64 *R keys, size_t c, u64 key) {
    if (key == EMPTY || c == 0) return c;
    size_t i = place(key, c);
    for (size_t k = 0; k < c; k++) {
        if (keys[i] == key) return i;
        if (keys[i] == EMPTY) return c;
        i = i + 1 < c ? i + 1 : 0;
    }
    return c;
}
/* Takes out what stands at a place, and moves what would no longer be found. */
void canary_map_drop(u64 *R keys, u64 *R values, size_t c, size_t at) {
    if (at >= c) return;
    size_t hole = at, i = at;
    for (size_t k = 0; k < c; k++) {
        i = i + 1 < c ? i + 1 : 0;
        if (keys[i] == EMPTY) break;
        size_t home = place(keys[i], c);
        /* Does its home lie outside the part from the hole to here? */
        int move = hole <= i ? home <= hole || home > i : home <= hole && home > i;
        if (move) { keys[hole] = keys[i]; values[hole] = values[i]; hole = i; }
    }
    keys[hole] = EMPTY;
}
/* The places where low <= a < high, in order. Gives how many. */
size_t canary_where_u32(const u32 *R a, size_t n, u32 low, u32 high, u32 *R out) {
    size_t k = 0, i = 0;
#if V3
    const v8 half = _mm256_set1_epi32((i32)0x80000000), l = _mm256_set1_epi32((i32)(low ^ 0x80000000)), h = _mm256_set1_epi32((i32)(high ^ 0x80000000));
    v8 at = _mm256_setr_epi32(0, 1, 2, 3, 4, 5, 6, 7);
    const v8 step = _mm256_set1_epi32(8);
    if (n >= 8) for (; i <= n - 8; i += 8) {
        v8 x = _mm256_xor_si256(load(a + i), half);
        u32 m = (u32)_mm256_movemask_ps(_mm256_castsi256_ps(_mm256_andnot_si256(_mm256_cmpgt_epi32(l, x), _mm256_cmpgt_epi32(h, x))));
        /* Three bits for each place that is taken say from where. */
        u64 e = _pdep_u64(m, 0x0101010101010101ull) * 255;
        __m128i which = _mm_cvtsi64_si128((i64)_pext_u64(0x0706050403020100ull, e));
        if (k <= i) store(out + k, _mm256_permutevar8x32_epi32(at, _mm256_cvtepu8_epi32(which)));
        k += (size_t)__builtin_popcount(m);
        at = _mm256_add_epi32(at, step);
    }
#endif
    for (; i < n; i++) { if (k < n) out[k] = (u32)i; k += (a[i] >= low) & (a[i] < high); }
    return k <= n ? k : n;
}
/* out[i] = a[which[i]]. Gives how many: fewer than m if a place is not in a. */
size_t canary_take_u32(const u32 *R a, size_t n, const u32 *R which, size_t m, u32 *R out) {
    size_t i = 0;
    if (m >= 4) for (; i <= m - 4; i += 4) {
        size_t p = which[i], q = which[i + 1], r = which[i + 2], s = which[i + 3];
        if (unlikely(p >= n) || unlikely(q >= n) || unlikely(r >= n) || unlikely(s >= n)) break;
        out[i] = a[p]; out[i + 1] = a[q]; out[i + 2] = a[r]; out[i + 3] = a[s];
    }
    for (; i < m; i++) { size_t j = which[i]; if (unlikely(j >= n)) return i; out[i] = a[j]; }
    return m;
}
/* sums[group[i]] += values[i]. Gives how many: fewer than n if a group is not below groups. */
size_t canary_sum_by_u32(const u32 *R values, const u32 *R group, size_t n, u64 *R sums, size_t groups) {
    size_t i = 0;
    if (n >= 4) for (; i <= n - 4; i += 4) {
        size_t p = group[i], q = group[i + 1], r = group[i + 2], s = group[i + 3];
        if (unlikely(p >= groups) || unlikely(q >= groups) || unlikely(r >= groups) || unlikely(s >= groups)) break;
        sums[p] += values[i]; sums[q] += values[i + 1]; sums[r] += values[i + 2]; sums[s] += values[i + 3];
    }
    for (; i < n; i++) { size_t j = group[i]; if (unlikely(j >= groups)) return i; sums[j] += values[i]; }
    return n;
}
/* Both sorted. The pairs of places with the same key, in order. Gives how many pairs; room if there may be more. */
size_t canary_join_u32(const u32 *R a, size_t n, const u32 *R b, size_t m, u32 *R out, size_t room) {
    size_t i = 0, j = 0, k = 0;
    while (i < n && j < m) {
        u32 x = a[i], y = b[j];
        if (x < y) { i++; continue; }
        if (x > y) { j++; continue; }
        for (size_t l = j; l < m && b[l] == x; l++) { if (k >= room) return room; out[2 * k] = (u32)i; out[2 * k + 1] = (u32)l; k++; }
        i++;
    }
    return k;
}
