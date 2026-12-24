#include "canary_std.h"
/* What threads share is reached only here, by whole indivisible steps. The checker sees to it: shared memory can be used in
   no other way. Nothing waits: who gets no turn is told so and decides. So everything here ends. */
#define GET(p, how) __atomic_load_n(p, __ATOMIC_##how)
#define PUT(p, v, how) __atomic_store_n(p, v, __ATOMIC_##how)

/* Adds, and gives what was there before. */
u64 canary_add(u64 *p, u64 v) { return __atomic_fetch_add(p, v, __ATOMIC_SEQ_CST); }
/* Shares out 0 to n in pieces: gives where the next piece starts, or n if none is left. No two callers get the same.
   Each caller moves the count on by no more than was left when it looked. So with n up to 2^48 it would take 65535 callers
   at the same moment before the count could go around and give out a piece twice. */
size_t canary_next(u64 *at, size_t step, size_t n) {
    u64 seen = GET(at, RELAXED);
    if (seen >= n) return n;
    u64 i = __atomic_fetch_add(at, step < n - seen ? step : n - seen, __ATOMIC_ACQ_REL);
    return i < n ? (size_t)i : n;
}
/* 1 if the lock is ours now. */
int canary_try_lock(u32 *lock) { return GET(lock, RELAXED) == 0 && __atomic_exchange_n(lock, 1, __ATOMIC_ACQUIRE) == 0; }
void canary_unlock(u32 *lock) { PUT(lock, 0, RELEASE); }
/* A ring from one thread to one other. at[0] counts what was put in, at[8] what was taken out; all start at 0.
   c must be a power of two. 1 if it is done, 0 if the ring is full or empty. */
int canary_ring_put(u64 *at, u64 *cells, size_t c, u64 v) {
    u64 h = GET(at, RELAXED);
    if (h - GET(at + 8, ACQUIRE) >= c) return 0;
    PUT(cells + (h & (c - 1)), v, RELAXED);
    PUT(at, h + 1, RELEASE);
    return 1;
}
int canary_ring_take(u64 *at, u64 *cells, size_t c, u64 *R out) {
    u64 t = GET(at + 8, RELAXED);
    if (GET(at, ACQUIRE) == t) return 0;
    out[0] = GET(cells + (t & (c - 1)), RELAXED);
    PUT(at + 8, t + 1, RELEASE);
    return 1;
}
/* A queue from any number of threads to any number (after Dmitry Vyukov). Each cell is a turn and a value. at[0] and at[8]
   count; c must be a power of two and at least 2: with one cell, full and empty look the same. canary_queue_start comes first, once. 1: done. 0: full or empty. -1: others were
   faster `tries` times, try again. */
void canary_queue_start(u64 *at, u64 *cells, size_t c) {
    PUT(at, 0, RELAXED); PUT(at + 8, 0, RELAXED);
    for (size_t i = 0; i < c; i++) PUT(cells + 2 * i, i, RELEASE);
}
int canary_queue_put(u64 *at, u64 *cells, size_t c, u64 v, u32 tries) {
    for (; tries > 0; tries--) {
        u64 h = GET(at, RELAXED);
        u64 *cell = cells + 2 * (h & (c - 1));
        i64 d = (i64)(GET(cell, ACQUIRE) - h);
        if (d < 0) return 0;
        if (d == 0 && __atomic_compare_exchange_n(at, &h, h + 1, 0, __ATOMIC_RELAXED, __ATOMIC_RELAXED)) { PUT(cell + 1, v, RELAXED); PUT(cell, h + 1, RELEASE); return 1; }
    }
    return -1;
}
int canary_queue_take(u64 *at, u64 *cells, size_t c, u64 *R out, u32 tries) {
    for (; tries > 0; tries--) {
        u64 h = GET(at + 8, RELAXED);
        u64 *cell = cells + 2 * (h & (c - 1));
        i64 d = (i64)(GET(cell, ACQUIRE) - (h + 1));
        if (d < 0) return 0;
        if (d == 0 && __atomic_compare_exchange_n(at + 8, &h, h + 1, 0, __ATOMIC_RELAXED, __ATOMIC_RELAXED)) { out[0] = GET(cell + 1, RELAXED); PUT(cell, h + c, RELEASE); return 1; }
    }
    return -1;
}
