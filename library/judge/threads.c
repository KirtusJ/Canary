/* The functions for threads, with threads. usage: threads [ROUNDS]
   Every number from a shared count goes to one thread only, a lock lets one in, a ring and a queue lose nothing, double nothing and keep the order of each thread. */
#include <pthread.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef uint8_t u8; typedef uint32_t u32; typedef uint64_t u64; typedef int32_t i32;
u64 canary_add(u64 *, u64); u64 canary_next(u64 *, u64, u64); i32 canary_try_lock(u32 *); void canary_unlock(u32 *); i32 canary_ring_put(u64 *, u64 *, u64, u64); i32 canary_ring_take(u64 *, u64 *, u64, u64 *);
void canary_queue_start(u64 *, u64 *, u64); i32 canary_queue_put(u64 *, u64 *, u64, u64, u32); i32 canary_queue_take(u64 *, u64 *, u64, u64 *, u32);
#define THREADS 4
#define CHECK(x) do { if (!(x)) { printf("WRONG: %s, line %d\n", #x, __LINE__); exit(1); } } while (0)
static u64 rounds, count, piece, at[9], cells[128], room, plain_; static u32 lock; static u8 *seen; static u64 tired, full_, empty_;
static pthread_barrier_t together;
static void all(void *(*f)(void *)) { pthread_t t[THREADS]; pthread_barrier_init(&together, 0, THREADS); for (u64 i = 0; i < THREADS; i++) if (pthread_create(&t[i], 0, f, (void *)i)) exit(2); for (int i = 0; i < THREADS; i++) pthread_join(t[i], 0); pthread_barrier_destroy(&together); }
static void *adds(void *me) { (void)me; pthread_barrier_wait(&together); for (u64 i = 0; i < rounds; i++) __atomic_fetch_add(&seen[canary_add(&count, 1)], 1, __ATOMIC_RELAXED); return 0; }
static void *pieces(void *me) { u64 step = 1 + (u64)me * 3, n = rounds; pthread_barrier_wait(&together); for (;;) { u64 i = canary_next(&piece, step, n); if (i == n) return 0; for (u64 k = i; k < i + step && k < n; k++) __atomic_fetch_add(&seen[k], 1, __ATOMIC_RELAXED); } }
static void *locks(void *me) { (void)me; pthread_barrier_wait(&together); for (u64 i = 0; i < rounds; i++) { while (!canary_try_lock(&lock)) sched_yield(); plain_ = plain_ + 1; canary_unlock(&lock); } return 0; }
static void *ring(void *me) {
    if ((u64)me > 1) { pthread_barrier_wait(&together); return 0; }
    pthread_barrier_wait(&together);
    if (me) for (u64 i = 1; i <= rounds; i++) while (!canary_ring_put(at, cells, room, i * 0x9e3779b97f4a7c15ull)) sched_yield();
    else for (u64 i = 1; i <= rounds; i++) { u64 v; while (!canary_ring_take(at, cells, room, &v)) sched_yield(); CHECK(v == i * 0x9e3779b97f4a7c15ull); }
    return 0;
}
/* Half of the threads put in, half take out. A value says who put it in and which it was. */
static void *queue(void *me_) {
    u64 me = (u64)me_, got = 0, last[THREADS] = {0}; pthread_barrier_wait(&together);
    if (me % 2) { for (u64 i = 1; i <= rounds; i++) for (;;) { i32 r = canary_queue_put(at, cells, room, me << 32 | i, 2); CHECK(r >= -1 && r <= 1); if (r == 1) break; __atomic_fetch_add(r ? &tired : &full_, 1, __ATOMIC_RELAXED); sched_yield(); } return 0; }
    while (got < rounds) { u64 v; i32 r = canary_queue_take(at, cells, room, &v, 2); CHECK(r >= -1 && r <= 1); if (r != 1) { __atomic_fetch_add(r ? &tired : &empty_, 1, __ATOMIC_RELAXED); sched_yield(); continue; } u64 who = v >> 32, i = v & 0xffffffff; CHECK(who < THREADS && who % 2 && i >= 1 && i <= rounds && i > last[who]); last[who] = i; __atomic_fetch_add(&seen[(who / 2) * rounds + i - 1], 1, __ATOMIC_RELAXED); got++; }
    return 0;
}
int main(int argc, char **argv) {
    rounds = argc > 1 ? strtoull(argv[1], 0, 10) : 200000; seen = calloc(THREADS * rounds, 1);
#define ONCE(n) for (u64 i = 0; i < (n); i++) CHECK(seen[i] == 1); memset(seen, 0, THREADS * rounds)
    all(adds); CHECK(count == THREADS * rounds); ONCE(THREADS * rounds);
    all(pieces); CHECK(piece >= rounds); /* callers at the same moment move the count on past the end */ ONCE(rounds);
    all(locks); CHECK(plain_ == THREADS * rounds && lock == 0);
    for (room = 1; room <= 64; room *= 4) { memset(at, 0, sizeof at); memset(cells, 0, sizeof cells); all(ring); CHECK(at[0] == rounds && at[8] == rounds); }
    for (room = 2; room <= 64; room *= 4) { canary_queue_start(at, cells, room); all(queue); CHECK(at[0] == 2 * rounds && at[8] == 2 * rounds); ONCE(2 * rounds); }
    printf("%d threads, %llu rounds each: nothing lost, nothing twice. The queue was full %llu times, empty %llu, others were faster %llu\n", THREADS, (unsigned long long)rounds, (unsigned long long)full_, (unsigned long long)empty_, (unsigned long long)tired);
    return 0;
}
