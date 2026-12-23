/* Canary's library against the same functions in plain C. Prints one line of JSON for each function and size: nanoseconds a
   call, the best of many runs, for Canary, gcc and clang. usage: bench [milliseconds for each measurement] */
#define _GNU_SOURCE
#include "canary_std.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sched.h>
#define ALL(F) F(move) F(set) F(compare) F(same) F(find_u8) F(count_u8) F(find_text) F(below_u32) F(below_u64) F(sum_u32) F(sum_f64) F(dot_f64) F(dot_f32) F(add_f32) F(range_i32) F(random) F(utf8) F(hex_write) F(hex_read) F(base64_write) F(base64_read) F(number_read) F(number_write) F(sha256_blocks) F(crc32c) F(hash) F(sort_u32) F(sort_u64) F(where_u32) F(take_u32) F(sum_by_u32) F(join_u32) F(alive) F(layers) F(next) F(ring_put) F(map_find)
#define D(n) extern __typeof__(canary_##n) gcc_##n, clang_##n;
ALL(D)
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e9 + t.tv_nsec; }
static double budget = 60e6;
static uint64_t x = 88172645463325252ull, sink;
static uint64_t rnd(void) { x ^= x << 13; x ^= x >> 7; x ^= x << 17; return x; }
/* Best of many short runs, the three in turn, so that all see the same machine. */
#define RUN(name, size, before, call) do { \
    double best[3] = {1e300, 1e300, 1e300}; long times = 1; \
    for (;;) { double t = now(); for (long z_ = 0; z_ < times; z_++) { before; __typeof__(canary_##name) *f = canary_##name; (void)f; call; } t = now() - t; if (t > 3e5 || times > 1e8) break; times *= 2; } \
    double end = now() + 3 * budget; \
    while (now() < end) for (int who_ = 0; who_ < 3; who_++) { \
        __typeof__(canary_##name) *f = who_ == 0 ? canary_##name : who_ == 1 ? gcc_##name : clang_##name; __asm__("" : "+r"(f)); \
        double t = now(); for (long z_ = 0; z_ < times; z_++) { before; call; } t = (now() - t) / times; if (t < best[who_]) best[who_] = t; } \
    printf("{\"name\":\"" #name "\",\"size\":%zu,\"canary\":%.3f,\"gcc\":%.3f,\"clang\":%.3f}\n", (size_t)(size), best[0], best[1], best[2]); fflush(stdout); } while (0)
#define S(v) sink += (uint64_t)(v)
int main(int c, char **v) {
    if (c > 1) budget = atof(v[1]) * 1e6;
    cpu_set_t one; CPU_ZERO(&one); CPU_SET(0, &one); sched_setaffinity(0, sizeof one, &one);
    enum { MAX = 1 << 20 };
    uint8_t *a = aligned_alloc(64, 8 * MAX + 64), *b = aligned_alloc(64, 8 * MAX + 64), *o = aligned_alloc(64, 8 * MAX + 64), *q = aligned_alloc(64, 8 * MAX + 64);
    static uint32_t first[70000], to[200000], layer[70000], order[70000];
    size_t sizes[] = {16, 100, 1000, 16384};
    for (int k = 0; k < 4; k++) {
        size_t n = sizes[k];
        for (size_t i = 0; i < 8 * MAX; i++) { a[i] = (uint8_t)rnd() | 1; b[i] = (uint8_t)rnd() | 1; }
        RUN(move, n, , S(f(o, a, n)));
        RUN(set, n, , S(f(o, 7, n)));
        memcpy(b, a, n);
        RUN(compare, n, , S(f(a, b, n)));
        RUN(same, n, , S(f(a, b, n)));
        RUN(find_u8, n, , S(f(a, n, 2)));
        RUN(count_u8, n, , S(f(a, n, 1)));
        for (size_t i = 0; i < n; i++) q[i] = "etaoin shrdlu"[rnd() % 13];
        RUN(find_text, n, , S(f(q, n, (const uint8_t *)"canary", 6)));
        uint32_t *w = (uint32_t *)q; uint64_t *l = (uint64_t *)o;
        for (size_t i = 0; i < n; i++) { w[i] = (uint32_t)(i * 7); l[i] = i * 7; }
        RUN(below_u32, n, , S(f(w, n, (uint32_t)(rnd() % (7 * n)))));
        RUN(below_u64, n, , S(f(l, n, rnd() % (7 * n))));
        RUN(sum_u32, n, , S(f((uint32_t *)a, n)));
        double *g = (double *)o, *h = (double *)q; for (size_t i = 0; i < n; i++) { g[i] = i * .5; h[i] = 1. / (i + 1); }
        RUN(sum_f64, n, , S(f(g, n)));
        RUN(dot_f64, n, , S(f(g, h, n)));
        float *u = (float *)o, *y = (float *)q; for (size_t i = 0; i < n; i++) { u[i] = i * .5f; y[i] = 1.f / (i + 1); }
        RUN(dot_f32, n, , S(f(u, y, n)));
        RUN(add_f32, n, , (f(u, y, n, 1e-3f), S(u[0])));
        int32_t r[2]; RUN(range_i32, n, , (f((int32_t *)a, n, r), S(r[0])));
        for (size_t i = 0; i < n; i++) q[i] = "etaoin shrdlu"[rnd() % 13];
        RUN(utf8, n, , S(f(q, n)));
        RUN(hex_write, n, , (f(a, n, o), S(o[0])));
        canary_hex_write(a, n, q); RUN(hex_read, n, , S(f(q, n, o)));
        RUN(base64_write, n, , S(f(a, n, o, 2 * n + 8)));
        size_t e = canary_base64_write(a, n, q, 2 * n + 8); RUN(base64_read, n, , S(f(q, e, o, n + 8)));
        uint32_t s[8]; canary_sha256_start(s); if (n >= 64) RUN(sha256_blocks, n / 64 * 64, , (f(s, a, n / 64), S(s[0])));
        RUN(crc32c, n, , S(f(0, a, n)));
        RUN(hash, n, , S(f(a, n, 1)));
        RUN(sort_u32, n, memcpy(q, b, 4 * n), (f((uint32_t *)q, n, (uint32_t *)o), S(q[0])));
        RUN(sort_u64, n, memcpy(q, b, 8 * n), (f((uint64_t *)q, n, (uint64_t *)o), S(q[0])));
        RUN(where_u32, n, , S(f((uint32_t *)a, n, 1u << 30, 3u << 30, (uint32_t *)o)));
        for (size_t i = 0; i < n; i++) w[i] = (uint32_t)(rnd() % n);
        RUN(take_u32, n, , S(f((uint32_t *)a, n, w, n, (uint32_t *)o)));
        RUN(sum_by_u32, n, , S(f((uint32_t *)a, w, n, (uint64_t *)o, n)));
        uint32_t *j = (uint32_t *)b, *m = (uint32_t *)a; for (size_t i = 0; i < n; i++) { j[i] = (uint32_t)(i * 3); m[i] = (uint32_t)(i * 2); }
        RUN(join_u32, n, , S(f(j, n, m, n, (uint32_t *)o, n)));
        int64_t *life = (int64_t *)b; for (size_t i = 0; i < n; i++) { life[2 * i] = rnd() % 100; life[2 * i + 1] = life[2 * i] + rnd() % 100; }
        RUN(alive, n, , S(f(life, n, 90, (uint32_t *)o)));
        size_t links = 0; for (size_t i = 0; i < n; i++) { first[i] = (uint32_t)links; for (int z = 0; z < 3; z++) if (i + 1 < n) to[links++] = (uint32_t)(i + 1 + rnd() % (n - i - 1 < 50 ? n - i - 1 : 50)); } first[n] = (uint32_t)links;
        RUN(layers, n, , S(f(first, n, to, links, layer, order)));
        uint64_t *keys = (uint64_t *)b, *vals = (uint64_t *)o; for (size_t i = 0; i < 2 * n; i++) keys[i] = ~0ull; for (size_t i = 0; i < n; i++) canary_map_put(keys, vals, 2 * n, i * 977, i);
        RUN(map_find, n, , S(f(keys, 2 * n, rnd() % n * 977)));
    }
    uint64_t st[4] = {1, 2, 3, 4}; RUN(random, 1, , S(f(st)));
    uint64_t z; RUN(number_read, 20, , S(f((const uint8_t *)"12345678901234567890", 20, &z)));
    uint8_t digits[20]; RUN(number_write, 20, , S(f(12345678901234567890ull, digits)));
    uint64_t at[9] = {0}; static uint64_t cells[1024]; RUN(next, 1, at[0] = 0, S(f(at, 1, 100)));
    RUN(ring_put, 1, at[8] = at[0], S(f(at, cells, 1024, 5)));
    fprintf(stderr, "%llu\n", (unsigned long long)sink);
}
