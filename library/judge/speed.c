/* How long the functions take: rows, 0.1 for every x86-64 (v2) and for newer ones (v3), and the C source of 0.1 with gcc -O2.
   usage: speed [part of a name]. Nanoseconds for each call, the best of many tries. The last number: rows against the best of the others. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
typedef int32_t i32; typedef int64_t i64; typedef float f32; typedef double f64;
#define FOUR(type, name, args) type canary_##name args; type old2_canary_##name args; type old3_canary_##name args; type gcc_canary_##name args;
FOUR(void *, move, (void *, const void *, size_t)) FOUR(void *, set, (void *, int, size_t)) FOUR(int, compare, (const void *, const void *, size_t)) FOUR(int, same, (const u8 *, const u8 *, size_t))
FOUR(size_t, find_u8, (const u8 *, size_t, u8)) FOUR(size_t, count_u8, (const u8 *, size_t, u8)) FOUR(size_t, find_text, (const u8 *, size_t, const u8 *, size_t)) FOUR(size_t, below_u32, (const u32 *, size_t, u32)) FOUR(size_t, below_u64, (const u64 *, size_t, u64))
FOUR(u64, sum_u32, (const u32 *, size_t)) FOUR(f64, sum_f64, (const f64 *, size_t)) FOUR(f64, dot_f64, (const f64 *, const f64 *, size_t)) FOUR(f32, dot_f32, (const f32 *, const f32 *, size_t)) FOUR(void, add_f32, (f32 *, const f32 *, size_t, f32)) FOUR(void, range_i32, (const i32 *, size_t, i32 *)) FOUR(u64, random, (u64 *))
FOUR(size_t, utf8, (const u8 *, size_t)) FOUR(void, hex_write, (const u8 *, size_t, u8 *)) FOUR(int, hex_read, (const u8 *, size_t, u8 *)) FOUR(size_t, base64_write, (const u8 *, size_t, u8 *, size_t)) FOUR(i64, base64_read, (const u8 *, size_t, u8 *, size_t)) FOUR(size_t, number_read, (const u8 *, size_t, u64 *)) FOUR(size_t, number_write, (u64, u8 *)) FOUR(i64, json, (const u8 *, size_t, u32 *, size_t))
FOUR(void, sha256_start, (u32 *)) FOUR(void, sha256_blocks, (u32 *, const u8 *, size_t)) FOUR(size_t, sha256_end, (const u8 *, size_t, u64, u8 *)) FOUR(u32, crc32c, (u32, const u8 *, size_t)) FOUR(u64, hash, (const u8 *, size_t, u64))
FOUR(void, sort_u32, (u32 *, size_t, u32 *)) FOUR(void, sort_u64, (u64 *, size_t, u64 *)) FOUR(void, order_u32, (const u32 *, size_t, u32 *, u64 *))
FOUR(size_t, map_put, (u64 *, u64 *, size_t, u64, u64)) FOUR(size_t, map_find, (const u64 *, size_t, u64)) FOUR(void, map_drop, (u64 *, u64 *, size_t, size_t)) FOUR(size_t, where_u32, (const u32 *, size_t, u32, u32, u32 *)) FOUR(size_t, take_u32, (const u32 *, size_t, const u32 *, size_t, u32 *)) FOUR(size_t, sum_by_u32, (const u32 *, const u32 *, size_t, u64 *, size_t)) FOUR(size_t, join_u32, (const u32 *, size_t, const u32 *, size_t, u32 *, size_t))
FOUR(size_t, alive, (const i64 *, size_t, i64, u32 *)) FOUR(size_t, within, (const f32 *, const i64 *, size_t, const f32 *, i64, u32 *)) FOUR(int, links, (const u32 *, const u32 *, size_t, u32 *, size_t, u32 *)) FOUR(size_t, layers, (const u32 *, size_t, const u32 *, size_t, u32 *, u32 *)) FOUR(size_t, reach, (const u32 *, size_t, const u32 *, size_t, u32 *, u32 *)) FOUR(void, place, (const u32 *, const u32 *, size_t, u32 *, f32 *))
FOUR(u64, add, (u64 *, u64)) FOUR(size_t, next, (u64 *, size_t, size_t)) FOUR(int, try_lock, (u32 *)) FOUR(void, unlock, (u32 *)) FOUR(int, ring_put, (u64 *, u64 *, size_t, u64)) FOUR(int, ring_take, (u64 *, u64 *, size_t, u64 *)) FOUR(void, queue_start, (u64 *, u64 *, size_t)) FOUR(int, queue_put, (u64 *, u64 *, size_t, u64, u32)) FOUR(int, queue_take, (u64 *, u64 *, size_t, u64 *, u32))
#ifdef GIVEN
void canary_sha256_blocks_ni(u32 *, const u8 *, size_t); void old3_canary_sha256_blocks_ni(u32 *, const u8 *, size_t); u32 canary_crc32c_ni(u32, const u8 *, size_t);
f64 canary_sum_f64_v(const f64 *, size_t); f64 canary_dot_f64_v(const f64 *, const f64 *, size_t); f32 canary_dot_f32_v(const f32 *, const f32 *, size_t); void canary_add_f32_v(f32 *, const f32 *, size_t, f32); void canary_range_i32_v(const i32 *, size_t, i32 *);
#endif
#define N 1048576
static u8 a8[2 * N], b8[2 * N], c8[4 * N], text[N], mixed[N], hexed[2 * N], coded[2 * N], json_[N];
static u32 a32[N], b32[N], c32[4 * N], sorted32[N], perm[N], group[N], first[N], to[N], from[N], target[N], layer[N], order[N], small[N], many_a[4096], many_b[4096];
static u64 a64[N], b64_[N], sorted64[N], keys[N], values[N], ring[64], state[4] = {1, 2, 3, 4};
static i32 i_32[N]; static f32 f_a[N], f_b[N], place_[6 * N], box[6] = {2, 2, 2, 4, 4, 4}; static f64 d_a[N], d_b[N]; static i64 life[2 * N];
static size_t coded_n, json_n; static u64 sink_, turn_;
static u64 r_ = 1;
static u64 any(void) { u64 x = r_ += 0x9e3779b97f4a7c15ull; x = (x ^ x >> 30) * 0xbf58476d1ce4e5b9ull; x = (x ^ x >> 27) * 0x94d049bb133111ebull; return x ^ x >> 31; }
static f64 now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (f64)t.tv_sec * 1e9 + (f64)t.tv_nsec; }
static f64 take(void (*f)(void)) {
    f64 best = 1e18; size_t many = 1;
    for (;;) { f64 s = now(); for (size_t i = 0; i < many; i++) f(); f64 e = now() - s; if (e > 2e5 || many > 1u << 28) break; many *= 2; }
    for (int k = 0; k < 40; k++) { f64 s = now(); for (size_t i = 0; i < many; i++) f(); f64 e = (now() - s) / (f64)many; if (e < best) best = e; }
    return best;
}
#define TEST(id, name, call) \
    static void id##_0(void) { __typeof__(&canary_##name) F = canary_##name; call; } static void id##_1(void) { __typeof__(&canary_##name) F = old2_canary_##name; call; } \
    static void id##_2(void) { __typeof__(&canary_##name) F = old3_canary_##name; call; } static void id##_3(void) { __typeof__(&canary_##name) F = gcc_canary_##name; call; }
#define USE(x) sink_ += (u64)(x)
TEST(move16, move, F(c8, a8, 13)) TEST(move1k, move, F(c8, a8 + 1, 1000)) TEST(move64k, move, F(c8 + 3, a8, 65536)) TEST(moveover, move, F(c8 + 7, c8, 1000)) TEST(set16, set, F(c8, 7, 13)) TEST(set1k, set, F(c8 + 1, 7, 1000)) TEST(set64k, set, F(c8, 7, 65536))
TEST(compare16, compare, USE(F(a8, b8, 13))) TEST(compare1k, compare, USE(F(a8, b8, 1000))) TEST(compare64k, compare, USE(F(a8, b8, 65536))) TEST(same1k, same, USE(F(a8, b8, 1000)))
TEST(find16, find_u8, USE(F(text, 13, 0))) TEST(find1k, find_u8, USE(F(text, 1000, 0))) TEST(find64k, find_u8, USE(F(text, 65536, 0))) TEST(count1k, count_u8, USE(F(text, 1000, 'e'))) TEST(count64k, count_u8, USE(F(text, 65536, 'e')))
TEST(findtext, find_text, USE(F(text, 65536, (const u8 *)"neverthere", 10))) TEST(findtextshort, find_text, USE(F(text, 40, (const u8 *)"never", 5)))
TEST(below1k, below_u32, for (int i = 0; i < 64; i++) USE(F(sorted32, 1000, a32[i]))) TEST(below1m, below_u32, for (int i = 0; i < 64; i++) USE(F(sorted32, N, a32[i]))) TEST(below641k, below_u64, for (int i = 0; i < 64; i++) USE(F(sorted64, 1000, a64[i])))
TEST(sum1k, sum_u32, USE(F(a32, 1000))) TEST(sumf, sum_f64, USE(F(d_a, 1000))) TEST(dotd, dot_f64, USE(F(d_a, d_b, 1000))) TEST(dotf, dot_f32, USE(F(f_a, f_b, 1000))) TEST(addf, add_f32, F(f_a, f_b, 1000, 1e-9f)) TEST(range, range_i32, F(i_32, 1000, (i32 *)c32)) TEST(rnd, random, USE(F(state)))
TEST(utf8a, utf8, USE(F(text, 65536))) TEST(utf8b, utf8, USE(F(mixed, 65535))) TEST(utf8c, utf8, USE(F(text, 24))) TEST(hexw, hex_write, F(a8, 1000, c8)) TEST(hexr, hex_read, USE(F(hexed, 1000, c8))) TEST(b64w, base64_write, USE(F(a8, 1000, c8, N))) TEST(b64r, base64_read, USE(F(coded, coded_n, c8, N)))
TEST(numr, number_read, USE(F((const u8 *)"1234567890123,", 14, (u64 *)c32))) TEST(numw, number_write, USE(F(a64[turn_++ & 1023] >> (turn_ & 63), c8))) TEST(jsn, json, USE(F(json_, json_n, c32, N / 4)))
TEST(shab, sha256_blocks, F(c32, a8, 16)) TEST(shae, sha256_end, USE(F(a8, 40, 1000, c8))) TEST(crc, crc32c, USE(F(0, a8, 1000))) TEST(crcs, crc32c, USE(F(0, a8, 13))) TEST(hsh, hash, USE(F(a8, 13, 1))) TEST(hsh1k, hash, USE(F(a8, 1000, 1)))
TEST(sort20, sort_u32, { memcpy(small, a32, 80); F(small, 20, c32); }) TEST(sort1k, sort_u32, { memcpy(small, a32, 4000); F(small, 1000, c32); }) TEST(sort64k, sort_u32, { memcpy(small, a32, 262144); F(small, 65536, c32); }) TEST(sort64, sort_u64, { memcpy(c8, a64, 80000); F((u64 *)c8, 10000, (u64 *)c32); }) TEST(order1k, order_u32, F(a32, 1000, small, (u64 *)c32))
TEST(mapf, map_find, for (int i = 0; i < 64; i++) USE(F(keys, 1000, a64[i]))) TEST(mapp, map_put, for (int i = 0; i < 64; i++) USE(F(keys, values, 1000, a64[i], 1))) TEST(mapd, map_drop, for (int i = 0; i < 64; i++) { size_t p = canary_map_find(keys, 1000, a64[i]); F(keys, values, 1000, p); canary_map_put(keys, values, 1000, a64[i], 1); })
TEST(whr, where_u32, USE(F(a32, 1000, 1u << 30, 3u << 30, c32))) TEST(tke, take_u32, USE(F(a32, 1000, perm, 1000, c32))) TEST(sby, sum_by_u32, USE(F(a32, group, 1000, (u64 *)c8, 100))) TEST(joi, join_u32, USE(F(many_a, 1000, many_b, 1000, c32, N)))
TEST(alv, alive, USE(F(life, 1000, 5, c32))) TEST(wth, within, USE(F(place_, life, 1000, box, 5, c32))) TEST(lnk, links, USE(F(from, target, 3000, c32, 1000, (u32 *)c8))) TEST(lay, layers, USE(F(first, 1000, to, 3000, layer, order))) TEST(rea, reach, { memset(layer, 255, 4000); layer[0] = 0; USE(F(first, 1000, to, 3000, layer, order)); }) TEST(plc, place, F(small, group, 1000, layer, (f32 *)c32))
TEST(ad, add, USE(F(ring, 1))) TEST(nxt, next, { ring[0] = 0; USE(F(ring, 8, 1000)); }) TEST(lck, try_lock, USE(F((u32 *)ring)); canary_unlock((u32 *)ring)) TEST(unl, unlock, F((u32 *)ring)) TEST(rng, ring_put, USE(F(ring, values, 64, 5)); canary_ring_take(ring, values, 64, state)) TEST(rnt, ring_take, canary_ring_put(ring, values, 64, 5); USE(F(ring, values, 64, state)))
TEST(que, queue_put, USE(F(ring, values, 64, 5, 3)); canary_queue_take(ring, values, 64, state, 3)) TEST(qut, queue_take, canary_queue_put(ring, values, 64, 5, 3); USE(F(ring, values, 64, state, 3)))
#ifdef GIVEN
static void z1(void) { canary_sha256_blocks_ni(c32, a8, 16); } static void z2(void) { old3_canary_sha256_blocks_ni(c32, a8, 16); } static void z3(void) { USE(canary_crc32c_ni(0, a8, 1000)); }
static void z4(void) { USE(canary_sum_f64_v(d_a, 1000)); } static void z5(void) { USE(canary_dot_f64_v(d_a, d_b, 1000)); } static void z6(void) { USE(canary_dot_f32_v(f_a, f_b, 1000)); } static void z7(void) { canary_add_f32_v(f_a, f_b, 1000, 1e-9f); } static void z8(void) { canary_range_i32_v(i_32, 1000, (i32 *)c32); }
#endif
static const struct { const char *name, *work; void (*f[4])(void); void (*clean)(int); f64 calls; } tests[] = {
#define ROW(id, name, work, calls) {#name, work, {id##_0, id##_1, id##_2, id##_3}, 0, calls},
    ROW(move16, move, "13 bytes", 1) ROW(move1k, move, "1000 bytes", 1) ROW(move64k, move, "64 KB", 1) ROW(moveover, move, "1000 bytes, 7 further", 1) ROW(set16, set, "13 bytes", 1) ROW(set1k, set, "1000 bytes", 1) ROW(set64k, set, "64 KB", 1)
    ROW(compare16, compare, "13 bytes, alike", 1) ROW(compare1k, compare, "1000 bytes, alike", 1) ROW(compare64k, compare, "64 KB, alike", 1) ROW(same1k, same, "1000 bytes", 1)
    ROW(find16, find_u8, "13 bytes, not there", 1) ROW(find1k, find_u8, "1000 bytes, not there", 1) ROW(find64k, find_u8, "64 KB, not there", 1) ROW(count1k, count_u8, "1000 bytes", 1) ROW(count64k, count_u8, "64 KB", 1) ROW(findtextshort, find_text, "5 in 40 bytes", 1) ROW(findtext, find_text, "10 in 64 KB, not there", 1)
    ROW(below1k, below_u32, "in 1000", 64) ROW(below1m, below_u32, "in 1048576", 64) ROW(below641k, below_u64, "in 1000", 64)
    ROW(sum1k, sum_u32, "1000", 1) ROW(sumf, sum_f64, "1000", 1) ROW(dotd, dot_f64, "1000", 1) ROW(dotf, dot_f32, "1000", 1) ROW(addf, add_f32, "1000", 1) ROW(range, range_i32, "1000", 1) ROW(rnd, random, "one", 1)
    ROW(utf8a, utf8, "64 KB, English", 1) ROW(utf8b, utf8, "64 KB, mixed", 1) ROW(utf8c, utf8, "24 bytes", 1) ROW(hexw, hex_write, "1000 bytes", 1) ROW(hexr, hex_read, "1000 bytes", 1) ROW(b64w, base64_write, "1000 bytes", 1) ROW(b64r, base64_read, "1336 letters", 1) ROW(numr, number_read, "13 digits", 1) ROW(numw, number_write, "1 to 20 digits", 1) ROW(jsn, json, "16 KB", 1)
    ROW(shab, sha256_blocks, "1 KB", 1) ROW(shae, sha256_end, "40 bytes", 1) ROW(crcs, crc32c, "13 bytes", 1) ROW(crc, crc32c, "1000 bytes", 1) ROW(hsh, hash, "13 bytes", 1) ROW(hsh1k, hash, "1000 bytes", 1)
    ROW(sort20, sort_u32, "20", 1) ROW(sort1k, sort_u32, "1000", 1) ROW(sort64k, sort_u32, "65536", 1) ROW(sort64, sort_u64, "10000", 1) ROW(order1k, order_u32, "1000", 1)
    ROW(mapf, map_find, "half full, 1000", 64) ROW(mapp, map_put, "half full, 1000", 64) ROW(mapd, map_drop, "with find and put", 64) ROW(whr, where_u32, "1000, half of them", 1) ROW(tke, take_u32, "1000", 1) ROW(sby, sum_by_u32, "1000", 1) ROW(joi, join_u32, "1000 and 1000", 1)
    ROW(alv, alive, "1000", 1) ROW(wth, within, "1000", 1) ROW(lnk, links, "3000 links", 1) ROW(lay, layers, "1000, 3000 links", 1) ROW(rea, reach, "1000, 3000 links", 1) ROW(plc, place, "1000", 1)
    ROW(ad, add, "alone", 1) ROW(nxt, next, "alone", 1) ROW(lck, try_lock, "alone, with unlock", 1) ROW(unl, unlock, "alone", 1) ROW(rng, ring_put, "alone, with take", 1) ROW(rnt, ring_take, "alone, with put", 1) ROW(que, queue_put, "alone, with take", 1) ROW(qut, queue_take, "alone, with put", 1)
#ifdef GIVEN
#define ONE(name, work, f, old) {#name, work, {f, old, 0, 0}, 0, 1},
    ONE(sha256_blocks_ni, "1 KB", z1, z2) ONE(crc32c_ni, "1000 bytes", z3, 0) ONE(sum_f64_v, "1000", z4, 0) ONE(dot_f64_v, "1000", z5, 0) ONE(dot_f32_v, "1000", z6, 0) ONE(add_f32_v, "1000", z7, 0) ONE(range_i32_v, "1000", z8, 0)
#endif
};
static int o32(const void *x, const void *y) { u32 a = *(const u32 *)x, b = *(const u32 *)y; return (a > b) - (a < b); }
static int o64(const void *x, const void *y) { u64 a = *(const u64 *)x, b = *(const u64 *)y; return (a > b) - (a < b); }
static void fill(void) {
    const char *words = "the quick brown fox jumps over the lazy dog and then it sleeps for a while because nothing else needs to be done today "; size_t l = strlen(words);
    for (size_t i = 0; i < 2 * N; i++) { a8[i] = b8[i] = (u8)any(); c8[i] = 0; } for (size_t i = 0; i < N; i++) text[i] = (u8)words[(i * 7 / 3) % l];
    for (size_t i = 0; i + 8 < N;) { const char *t = (const char *[]){"a", "b ", "\xc3\xa9", "\xe2\x82\xac", "\xe6\xbc\xa2", "\xf0\x9f\x98\x80", "word", "e"}[any() % 8]; while (*t) mixed[i++] = (u8)*t++; }
    for (size_t i = 0; i < N; i++) {
        a32[i] = sorted32[i] = (u32)any(); a64[i] = sorted64[i] = any(); i_32[i] = (i32)any(); f_a[i] = (f32)(i32)any() / 2e9f; f_b[i] = (f32)(i32)any() / 2e9f; d_a[i] = (f64)(i64)any() / 9e18; d_b[i] = (f64)(i64)any() / 9e18;
        perm[i] = (u32)(any() % 1000); group[i] = (u32)(any() % 100); from[i] = (u32)(any() % 999); target[i] = from[i] + 1 + (u32)(any() % (999 - from[i])); life[2 * i] = (i64)(any() % 10); life[2 * i + 1] = life[2 * i] + (i64)(any() % 10); for (int k = 0; k < 6; k++) place_[6 * i + k] = (f32)(any() % 9); keys[i] = ~0ull; }
    qsort(sorted32, 1000, 4, o32); qsort(sorted64, 1000, 8, o64); for (size_t i = 1000; i < N; i++) sorted32[i] = sorted32[999] + (u32)((0xffffffffu - sorted32[999]) * (u64)i / N);
    for (int i = 0; i < 4096; i++) { many_a[i] = (u32)i * 2; many_b[i] = (u32)i * 3; }
    canary_hex_write(a8, 1000, hexed); coded_n = canary_base64_write(a8, 1000, coded, N); canary_links(from, target, 3000, first, 1000, to); for (int i = 0; i < 500; i++) canary_map_put(keys, values, 1000, a64[i], 1);
    json_n = 0; json_[json_n++] = '['; while (json_n < 16000) json_n += (size_t)sprintf((char *)json_ + json_n, "{\"id\": %d, \"name\": \"%s\", \"on\": %s, \"values\": [1.5, -20, 3e8]}, ", (int)(any() % 100000), any() % 2 ? "somebody" : "nobody at all", any() % 2 ? "true" : "null"); json_[json_n - 2] = ']'; json_n--;
}
int main(int argc, char **argv) {
    fill();
    printf("%-18s %-24s %10s %10s %10s %10s %8s\n", "", "", "rows", "0.1 v2", "0.1 v3", "gcc -O2", "rows/best");
    for (size_t k = 0; k < sizeof tests / sizeof *tests; k++) {
        if (argc > 1 && !strstr(tests[k].name, argv[1])) continue;
        f64 t[4] = {0}, best = 1e18;
        for (int j = 0; j < 4; j++) if (tests[k].f[j]) { memset(ring, 0, sizeof ring); if (strstr(tests[k].name, "queue")) canary_queue_start(ring, values, 32); for (int i = 0; i < 1000; i++) small[i] = (u32)i % 9; tests[k].f[j](); if (strstr(tests[k].name, "queue")) { memset(ring, 0, sizeof ring); canary_queue_start(ring, values, 64); } t[j] = take(tests[k].f[j]) / tests[k].calls; if (j && t[j] < best) best = t[j]; }
        printf("%-18s %-24s", tests[k].name, tests[k].work); for (int j = 0; j < 4; j++) if (t[j] > 0) printf(" %10.1f", t[j]); else printf(" %10s", ""); if (best < 1e17) printf(" %8.2f", t[0] / best); puts(""); fflush(stdout);
    }
    return sink_ == 12345;
}
