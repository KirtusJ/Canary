/* What all judges share: memory with forbidden pages around it, numbers by chance, hard lengths. */
#define _GNU_SOURCE
#include <math.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
typedef int32_t i32; typedef int64_t i64; typedef float f32; typedef double f64;

static u64 seed_ = 1;
static inline u64 any(void) { u64 x = seed_ += 0x9e3779b97f4a7c15ull; x = (x ^ x >> 30) * 0xbf58476d1ce4e5b9ull; x = (x ^ x >> 27) * 0x94d049bb133111ebull; return x ^ x >> 31; }
static inline u64 below(u64 n) { return n ? any() % n : 0; }
static const char *now_ = "";
static u64 round_, started_;
static const u8 *about_; static size_t about_n;      /* what it was about, if a test says so */
static void wrong(const char *what) {
    printf("WRONG: %s: %s (seed %llu, round %llu)\n", now_, what, (unsigned long long)started_, (unsigned long long)round_);
    if (about_) { for (size_t i = 0; i < about_n && i < 2000; i++) if (about_[i] >= 32 && about_[i] < 127) putchar(about_[i]); else printf("<%02x>", about_[i]); putchar('\n'); }
    fflush(stdout); _exit(1);
}
#define CHECK(x) do { if (!(x)) wrong(#x); } while (0)
static void fault(int s) { (void)s; wrong("a signal: memory outside of the contract, or written though it may only be read"); }

/* Eight pieces of memory. Each is there twice: once to write, once only to read. Before and behind it: nothing. */
#define PIECES 8
#define SPACE 262144
#define MARK 0xa5
static u8 *write_[PIECES], *read_[PIECES];
static struct { size_t from, bytes; int used; } piece_[PIECES];
static void memory_(void) {
    long page = sysconf(_SC_PAGESIZE);
    if (page < 65536) page = 65536;
    for (int k = 0; k < PIECES; k++) {
        int f = memfd_create("piece", 0);
        if (f < 0 || ftruncate(f, SPACE)) { puts("no memory"); exit(2); }
        for (int w = 0; w < 2; w++) {
            u8 *p = mmap(0, SPACE + 2 * page, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
            if (p == MAP_FAILED || mmap(p + page, SPACE, w ? PROT_READ | PROT_WRITE : PROT_READ, MAP_SHARED | MAP_FIXED, f, 0) == MAP_FAILED) { puts("no memory"); exit(2); }
            if (w) write_[k] = p + page; else read_[k] = p + page;
        }
        close(f);
    }
    struct sigaction a = {.sa_handler = fault};
    static u8 other[65536];
    stack_t s = {.ss_sp = other, .ss_size = sizeof other};
    sigaltstack(&s, 0); a.sa_flags = SA_ONSTACK;
    sigaction(SIGSEGV, &a, 0); sigaction(SIGBUS, &a, 0); sigaction(SIGILL, &a, 0); sigaction(SIGFPE, &a, 0);
}
/* Piece k with so many bytes: mostly right before a forbidden page, or right behind one, or somewhere. */
static size_t place_(int k, size_t bytes, size_t align) {
    if (bytes > SPACE - 256) { puts("the judge asks for too much"); exit(2); }
    size_t at;
    switch (below(4)) {
        case 0: case 1: at = SPACE - bytes; at -= at % align; break;
        case 2: at = 0; break;
        default: at = 64 + below((SPACE - bytes - 128) / align) * align; at -= at % align;
    }
    size_t a = at < 64 ? 0 : at - 64, b = at + bytes + 64 > SPACE ? SPACE : at + bytes + 64;
    memset(write_[k] + a, MARK, at - a); memset(write_[k] + at + bytes, MARK, b - at - bytes);
    piece_[k].from = at; piece_[k].bytes = bytes; piece_[k].used = 1;
    return at;
}
/* T *x: written by the judge. x_: the same bytes for the function, only to read. */
#define TO_READ(T, x, k, n) T *x, *x##_; { size_t at_ = place_(k, (size_t)(n) * sizeof(T), sizeof(T)); x = (T *)(write_[k] + at_); x##_ = (T *)(read_[k] + at_); }
#define TO_WRITE(T, x, k, n) T *x = (T *)(write_[k] + place_(k, (size_t)(n) * sizeof(T), sizeof(T)))
static void around(void) {
    for (int k = 0; k < PIECES; k++) if (piece_[k].used) {
        size_t at = piece_[k].from, end = at + piece_[k].bytes;
        for (size_t i = at < 64 ? 0 : at - 64; i < at; i++) CHECK(write_[k][i] == MARK && "in front of the memory");
        for (size_t i = end; i < end + 64 && i < SPACE; i++) CHECK(write_[k][i] == MARK && "behind the memory");
        piece_[k].used = 0;
    }
}
/* Lengths where something changes, and others */
static size_t length(void) {
    static const u16 hard[] = {0, 1, 2, 3, 4, 5, 7, 8, 9, 12, 14, 15, 16, 17, 18, 23, 24, 25, 30, 31, 32, 33, 34, 47, 48, 49, 62, 63, 64, 65, 66, 79, 80, 81, 95, 96, 97, 127, 128, 129, 130, 159, 160, 161, 191, 192, 193, 255, 256, 257};
    switch (below(8)) { case 0: return below(5000); case 1: case 2: return below(300); case 3: return below(40); default: return hard[below(sizeof hard / 2)]; }
}
static u64 hard64(void) {
    static const u64 h[] = {0, 1, 2, 3, 7, 8, 9, 10, 15, 16, 127, 128, 255, 256, 32767, 32768, 65535, 65536, 0x7ffffffe, 0x7fffffff, 0x80000000, 0x80000001, 0xfffffffe, 0xffffffff, 0x100000000, 0x7ffffffffffffffe, 0x7fffffffffffffff, 0x8000000000000000, 0x8000000000000001, 0xfffffffffffffffe, 0xffffffffffffffff};
    switch (below(3)) { case 0: return h[below(sizeof h / 8)]; case 1: return any() >> below(64); default: return any(); }
}
/* Bytes that are often alike */
static void bytes_(u8 *a, size_t n) {
    static const u8 few[] = {0, 1, 0x7f, 0x80, 0xff, 0xfe, 'a', 'b'};
    u64 how = below(4); u8 one = (u8)any();
    for (size_t i = 0; i < n; i++) a[i] = how == 0 ? (u8)any() : how == 1 ? few[below(sizeof few)] : how == 2 ? (below(50) ? one : (u8)any()) : one;
}
/* The registers above a narrow input are not defined: hand over anything there. gcc clears or widens them, so this is asked of it in vain. */
struct test { const char *name; void (*one)(void); int times; };
static int judge(const struct test *t, size_t n, int argc, char **argv) {
    memory_();
    u64 rounds = argc > 1 ? strtoull(argv[1], 0, 10) : 1000; started_ = argc > 2 ? strtoull(argv[2], 0, 10) : 20261224;
    const char *only = argc > 3 ? argv[3] : 0;
    int done = 0;
    for (size_t k = 0; k < n; k++) {
        if (only && !strstr(t[k].name, only)) continue;
        now_ = t[k].name;
        u64 r = rounds / (u64)(t[k].times ? t[k].times : 1) + 1;
        seed_ = started_ * 1000003 + k * 7919;
        for (round_ = 0; round_ < r; round_++) { about_ = 0; t[k].one(); around(); }
        done++;
    }
    printf("%d tests, %llu rounds each at most: all right\n", done, (unsigned long long)rounds);
    return 0;
}
