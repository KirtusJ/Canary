/* Three relatives in one program. Humboldt decides what happens: its program is data, can come from anywhere, sees nothing but
   its input and stops after a number of steps. Canary does the heavy work: machine code that was checked before it got here.
   Emperor's first example, eight bytes of machine code, is one of the functions.
   See run.sh for how it is built. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "canary.h"
#include "borrow.h"
#include "humboldt.h"
static uint8_t memory[1 << 20], out[1 << 16];
static size_t written;
static bool put(void *me, const uint8_t *b, size_t n) { (void)me; if (n > sizeof out - written) return false; memcpy(out + written, b, n); written += n; return true; }
/* The contracts want u32 to be aligned, and what a Humboldt program hands over can lie anywhere: so it is copied. */
static bool power(void *me, uint8_t p, const humboldt_value v[4], uint8_t *room, size_t space, humboldt_value *answer) {
    static uint32_t a[4096], w[4096];
    (void)me;
    if (v[0].kind != 2 || v[0].length > sizeof a || v[0].length % 4) return false;
    size_t n = v[0].length / 4;
    memcpy(a, v[0].bytes, v[0].length);
    answer->kind = 1;
    switch (p) {
    case 0: answer->number = (int64_t)canary_sum_u32(a, n); return true;
    case 1:
        if (space < v[0].length) return false;
        canary_sort_u32(a, n, w);
        memcpy(room, a, v[0].length);
        answer->kind = 2; answer->length = v[0].length;
        return true;
    }
    return false;
}
int main(int argc, char **argv) {
    static uint8_t rule[4096];
    FILE *f = argc > 1 ? fopen(argv[1], "rb") : 0;
    if (!f) return 2;
    size_t length = fread(rule, 1, sizeof rule, f);
    fclose(f);
    humboldt_host host = { put, power, 0, 3 };
    uint32_t in[1000], sum = 0, above = 0;
    for (int i = 0; i < 1000; i++) in[i] = (uint32_t)i * 7919u % 1000u, sum += in[i];
    for (int i = 0; i < 1000; i++) above += in[i] > sum / 1000;
    humboldt_result r = humboldt_run(rule, length, (uint8_t *)in, sizeof in, 0, 0, memory, sizeof memory, 100000, &host);
    if (r.why || !r.has_answer) { printf("the rule stopped: %d at %d\n", r.why, r.at); return 1; }
    for (int i = 0; i < 1000; i++) { uint32_t x; memcpy(&x, out + 4 * i, 4); if (x != (uint32_t)i) { puts("not sorted"); return 1; } }
    if (r.answer != above) { printf("%d above the average, not %u\n", (int)r.answer, above); return 1; }
    if (borrow(10) != 1 || borrow(11) != 0) { puts("Emperor's example is wrong"); return 1; }
    printf("Humboldt decided in %u steps, with Canary's sum and sort: %d of 1000 are above the average. Emperor's function gave 1 for 10 and 0 for 11\n", 100000 - r.steps_left, (int)r.answer);
    return 0;
}
