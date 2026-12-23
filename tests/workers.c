/* Threads against each other: the pool, the ring, the queue and the lock of the standard library, with counts that have to
   come out exactly. usage: workers [SCALE]
   canary object std -o std.o; canary header std/std.json > canary.h; cc -O2 -Iinclude -I. tests/workers.c std.o -lpthread */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "canary.h"
#include "canary_workers.h"
#ifndef _WIN32
#include <sched.h>
#define rest() sched_yield()
#else
#define rest() SwitchToThread()
#endif
/* The thread sanitizer sees C only, so it is told what the lock does. */
#ifdef __SANITIZE_THREAD__
void __tsan_acquire(void *); void __tsan_release(void *);
#else
#define __tsan_acquire(x) ((void)(x))
#define __tsan_release(x) ((void)(x))
#endif
static int bad;
#define CHECK(x) do { if (!(x)) { printf("WRONG at line %d: %s\n", __LINE__, #x); bad++; } } while (0)
typedef struct { const uint8_t *a; uint8_t *out, *seen; uint64_t *sums; const uint32_t *b; size_t step; } work;
static void hex(void *x, size_t from, size_t to) { work *w = x; canary_hex_write_part(w->a, w->out, from, to); for (size_t i = from; i < to; i++) w->seen[i]++; }
static void sum(void *x, size_t from, size_t to) { work *w = x; w->sums[from / w->step] = canary_sum_u32_part(w->b, from, to); }

static uint64_t at[9], *cells;
static uint32_t lock;
static size_t c = 256;
static uint64_t each, count, taken[8], order_wrong;
typedef struct { unsigned who; } self;
CANARY_THREAD ring_put(void *x) { (void)x; for (uint64_t i = 1; i <= each; i++) while (!canary_ring_put(at, cells, c, i * 0x9E3779B97F4A7C15u)) rest(); return 0; }
CANARY_THREAD queue_put(void *x) { unsigned w = ((self *)x)->who; for (uint64_t i = 1; i <= each; i++) while (canary_queue_put(at, cells, c, (uint64_t)w << 56 | i, 1000) != 1) rest(); return 0; }
static uint64_t left;
CANARY_THREAD queue_take(void *x) {
    unsigned w = ((self *)x)->who;
    uint64_t last[8] = {0}, v, wrong = 0;
    for (;;) {
        int r = canary_queue_take(at, cells, c, &v, 1000);
        if (r == 1) { unsigned from = (unsigned)(v >> 56); uint64_t i = v << 8 >> 8; if (from > 7 || i <= last[from]) wrong++; else last[from] = i; taken[w] += i; canary_add(&left, (uint64_t)-1); }
        else if (r == 0 && canary_add(&left, 0) == 0) break;
        else rest();
    }
    canary_add(&order_wrong, wrong);
    return 0;
}
CANARY_THREAD count_up(void *x) { (void)x; for (uint64_t i = 0; i < each; i++) { while (!canary_try_lock(&lock)) rest(); __tsan_acquire(&lock); count++; __tsan_release(&lock); canary_unlock(&lock); } return 0; }
int main(int argc, char **argv) {
    uint64_t scale = argc > 1 ? strtoull(argv[1], 0, 10) : 1;
    canary_pool p;
    unsigned have = canary_pool_start(&p, 4);
    printf("%u workers\n", have);
    for (unsigned round = 0; round < 400 * scale; round++) {
        size_t n = round < 40 ? round : (size_t)rand() % 60000, step = 1 + (size_t)rand() % (round % 3 ? 5000 : 40);
        uint8_t *a = malloc(n + 1), *out = malloc(2 * n + 1), *one = malloc(2 * n + 1), *seen = calloc(n + 1, 1);
        uint32_t *b = malloc(4 * n + 4);
        for (size_t i = 0; i < n; i++) a[i] = (uint8_t)rand(), b[i] = (uint32_t)rand() * 3u;
        if (step > n && n) step = n;
        work w = { a, out, seen, calloc(n / step + 2, 8), b, step };
        canary_share(&p, n, step, hex, &w);
        canary_hex_write(a, n, one);
        CHECK(memcmp(out, one, 2 * n) == 0);
        for (size_t i = 0; i < n; i++) if (seen[i] != 1) { CHECK(!"each place once"); break; }
        canary_share(&p, n, step, sum, &w);
        uint64_t t = 0;
        for (size_t i = 0; i <= n / step; i++) t += w.sums[i];
        CHECK(t == canary_sum_u32(b, n));
        free(a); free(out); free(one); free(seen); free(b); free(w.sums);
    }
    canary_pool_end(&p);

    cells = malloc(2 * c * 8);
    canary_thread t[8];
    self who[8] = {{0}, {1}, {2}, {3}, {4}, {5}, {6}, {7}};
    each = 1000000 * scale;
    memset(at, 0, sizeof at);
    CHECK(canary_thread_new(&t[0], ring_put, &who[0]));
    uint64_t v, torn = 0;
    for (uint64_t i = 1; i <= each; i++) { while (!canary_ring_take(at, cells, c, &v)) rest(); if (v != i * 0x9E3779B97F4A7C15u) torn++; }
    canary_thread_join(t[0]);
    CHECK(torn == 0);

    each = 250000 * scale;
    left = 4 * each;
    canary_queue_start(at, cells, c);
    for (int i = 0; i < 4; i++) { CHECK(canary_thread_new(&t[i], queue_put, &who[i])); CHECK(canary_thread_new(&t[4 + i], queue_take, &who[i])); }
    for (int i = 0; i < 8; i++) canary_thread_join(t[i]);
    CHECK(taken[0] + taken[1] + taken[2] + taken[3] == 4 * (each * (each + 1) / 2));
    CHECK(order_wrong == 0);

    for (int i = 0; i < 4; i++) CHECK(canary_thread_new(&t[i], count_up, 0));
    for (int i = 0; i < 4; i++) canary_thread_join(t[i]);
    CHECK(count == 4 * each);
    printf("%s\n", bad ? "wrong" : "all counts exact");
    return bad != 0;
}
