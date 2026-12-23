#include "canary_std.h"

/* Sorts by one byte after the other, the lowest first. Bytes that are the same everywhere are skipped. A place that is
   read from the counts is compared with n before it is used; the comparison never fails and costs almost nothing. */
#define SORT(name, T, bytes) void name(T *R a, size_t n, T *R w) { \
    if (n < 48) { \
        for (size_t i = 1; i < n; i++) { T x = a[i]; size_t j = i; for (; j > 0 && a[j - 1] > x; j--) a[j] = a[j - 1]; a[j] = x; } \
        return; \
    } \
    T *from = a, *to = w; \
    T all = ~(T)0, any = 0; \
    for (size_t i = 0; i < n; i++) { all &= a[i]; any |= a[i]; } \
    for (u32 k = 0; k < bytes; k++) { \
        if (((all ^ any) >> (8 * k) & 255) == 0) continue; \
        u32 at[256]; \
        for (size_t i = 0; i < 256; i++) at[i] = 0; \
        for (size_t i = 0; i < n; i++) at[from[i] >> (8 * k) & 255]++; \
        u32 s = 0; \
        for (size_t i = 0; i < 256; i++) { u32 c = at[i]; at[i] = s; s += c; } \
        for (size_t i = 0; i < n; i++) { \
            T x = from[i]; \
            u32 *p = at + (x >> (8 * k) & 255); \
            size_t j = *p; \
            if (unlikely(j >= n)) return; \
            to[j] = x; *p = (u32)j + 1; \
        } \
        T *t = from; from = to; to = t; \
    } \
    if (from != a) for (size_t i = 0; i < n; i++) a[i] = w[i]; }
SORT(canary_sort_u32, u32, 4)
SORT(canary_sort_u64, u64, 8)
/* The order in which the keys are sorted: order[0] is the place of the smallest. The same keys keep their order. */
void canary_order_u32(const u32 *R key, size_t n, u32 *R order, u64 *R w) {
    for (size_t i = 0; i < n; i++) w[i] = (u64)key[i] << 32 | (u32)i;
    canary_sort_u64(w, n, w + n);
    for (size_t i = 0; i < n; i++) order[i] = (u32)w[i];
}
