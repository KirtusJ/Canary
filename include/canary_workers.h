/* Workers: a few threads that share out work in pieces. One header, for POSIX threads and for Windows.

   canary_pool p;
   canary_pool_start(&p, 4);                          three threads more; the caller is the fourth worker
   canary_share(&p, n, 4096, piece, &context);        calls piece(&context, from, to) until 0 to n is done
   canary_pool_end(&p);

   canary_share comes back when every piece is done. No two pieces overlap. So if each piece writes only its own part of an
   array, nothing is written twice and nothing is read while it is written: use the functions that end in _part in the
   header `canary header` writes. They exist only where the contract shows that a part of the memory is enough.
   A pool belongs to one thread at a time, and a piece must not use the pool it runs in.

   This header is C and is compiled by you, so Canary has not checked it. tests/workers.c does what can be done for C. */
#ifndef CANARY_WORKERS_H
#define CANARY_WORKERS_H
#include <stddef.h>
#include <stdint.h>
#ifdef _WIN32
#include <windows.h>
typedef CRITICAL_SECTION canary_mutex;
typedef CONDITION_VARIABLE canary_signal;
typedef HANDLE canary_thread;
#define CANARY_THREAD static DWORD WINAPI
#define canary_mutex_new(m) InitializeCriticalSection(m)
#define canary_mutex_drop(m) DeleteCriticalSection(m)
#define canary_mutex_lock(m) EnterCriticalSection(m)
#define canary_mutex_open(m) LeaveCriticalSection(m)
#define canary_signal_new(s) InitializeConditionVariable(s)
#define canary_signal_drop(s) ((void)(s))
#define canary_signal_wait(s, m) SleepConditionVariableCS(s, m, INFINITE)
#define canary_signal_all(s) WakeAllConditionVariable(s)
#define canary_thread_new(t, f, x) ((*(t) = CreateThread(NULL, 0, f, x, 0, NULL)) != NULL)
#define canary_thread_join(t) (WaitForSingleObject(t, INFINITE), CloseHandle(t))
#else
#include <pthread.h>
typedef pthread_mutex_t canary_mutex;
typedef pthread_cond_t canary_signal;
typedef pthread_t canary_thread;
#define CANARY_THREAD static void *
#define canary_mutex_new(m) pthread_mutex_init(m, NULL)
#define canary_mutex_drop(m) pthread_mutex_destroy(m)
#define canary_mutex_lock(m) pthread_mutex_lock(m)
#define canary_mutex_open(m) pthread_mutex_unlock(m)
#define canary_signal_new(s) pthread_cond_init(s, NULL)
#define canary_signal_drop(s) pthread_cond_destroy(s)
#define canary_signal_wait(s, m) pthread_cond_wait(s, m)
#define canary_signal_all(s) pthread_cond_broadcast(s)
#define canary_thread_new(t, f, x) (pthread_create(t, NULL, f, x) == 0)
#define canary_thread_join(t) pthread_join(t, NULL)
#endif
#ifndef CANARY_MOST_WORKERS
#define CANARY_MOST_WORKERS 64
#endif
#ifdef __cplusplus
extern "C" {
#endif
typedef void (*canary_piece)(void *context, size_t from, size_t to);
/* From the standard library, checked: gives where the next piece starts, or n. */
#ifndef CANARY
#if defined(_WIN32) && defined(__x86_64__)
#define CANARY __attribute__((sysv_abi))
#else
#define CANARY
#endif
#endif
CANARY size_t canary_next(uint64_t *at, size_t step, size_t n);

typedef struct {
    canary_mutex mutex;
    canary_signal go, done;
    canary_thread threads[CANARY_MOST_WORKERS];
    unsigned count;              /* threads besides the caller */
    unsigned long long round;    /* counts the works given out */
    unsigned busy;               /* threads that are not back yet */
    int end;
    canary_piece piece;
    void *context;
    size_t n, step;
    char apart[64];              /* `next` is written by all, so nothing else shares its line */
    uint64_t next;
    char apart2[64];
} canary_pool;

static inline void canary_pieces(canary_pool *p) {
    for (;;) {
        size_t from = canary_next(&p->next, p->step, p->n);
        if (from >= p->n) return;
        p->piece(p->context, from, p->n - from < p->step ? p->n : from + p->step);
    }
}
CANARY_THREAD canary_worker(void *x) {
    canary_pool *p = (canary_pool *)x;
    unsigned long long seen = 0;
    canary_mutex_lock(&p->mutex);
    for (;;) {
        while (!p->end && p->round == seen) canary_signal_wait(&p->go, &p->mutex);
        if (p->end) break;
        seen = p->round;
        canary_mutex_open(&p->mutex);
        canary_pieces(p);
        canary_mutex_lock(&p->mutex);
        if (--p->busy == 0) canary_signal_all(&p->done);
    }
    canary_mutex_open(&p->mutex);
    return 0;
}
/* `workers` counts the caller. Gives how many there are: fewer if the system has no more threads to give. */
static inline unsigned canary_pool_start(canary_pool *p, unsigned workers) {
    if (workers < 1) workers = 1;
    if (workers > CANARY_MOST_WORKERS + 1) workers = CANARY_MOST_WORKERS + 1;
    canary_mutex_new(&p->mutex);
    canary_signal_new(&p->go);
    canary_signal_new(&p->done);
    p->count = 0; p->round = 0; p->busy = 0; p->end = 0;
    while (p->count < workers - 1 && canary_thread_new(&p->threads[p->count], canary_worker, p)) p->count++;
    return p->count + 1;
}
static inline void canary_share(canary_pool *p, size_t n, size_t step, canary_piece piece, void *context) {
    if (n == 0) return;
    if (step == 0) step = 1;
    /* canary_next takes no more, so that its counter cannot go around. Nobody has so much, but a wrong n should do no harm. */
    if (n > (size_t)1 << (sizeof(size_t) == 8 ? 48 : 31)) { piece(context, 0, n); return; }
    if (step > n) step = n;
    canary_mutex_lock(&p->mutex);
    p->piece = piece; p->context = context; p->n = n; p->step = step; p->next = 0;
    p->busy = p->count;
    p->round++;
    canary_signal_all(&p->go);
    canary_mutex_open(&p->mutex);
    canary_pieces(p);
    canary_mutex_lock(&p->mutex);
    while (p->busy > 0) canary_signal_wait(&p->done, &p->mutex);
    canary_mutex_open(&p->mutex);
}
static inline void canary_pool_end(canary_pool *p) {
    canary_mutex_lock(&p->mutex);
    p->end = 1;
    canary_signal_all(&p->go);
    canary_mutex_open(&p->mutex);
    while (p->count > 0) { p->count--; canary_thread_join(p->threads[p->count]); }
    canary_signal_drop(&p->go);
    canary_signal_drop(&p->done);
    canary_mutex_drop(&p->mutex);
}
#ifdef __cplusplus
}
#endif
#endif
