/* Calls functions of a module for tests/library.py when that runs on another kind of processor. For ARM64: numbers go into x0 to
   x7, fractions into d0 to d7, whatever their order. names.h is a list of X(name). */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define X(n) extern void n(void);
#include "names.h"
#undef X
#define X(n) n,
static void (*const all[])(void) = {
#include "names.h"
};
typedef uint64_t (*whole)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, double, double, double, double, double, double, double, double);
typedef double (*part)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, double, double, double, double, double, double, double, double);
static uint64_t get(void) { uint64_t v; if (fread(&v, 8, 1, stdin) != 1) exit(0); return v; }
int main(void) {
    for (;;) {
        uint64_t f = get(), out = get(), n = get(), x[8] = {0}, bits[8] = {0}; double d[8]; int i = 0, j = 0, m = 0; uint8_t *mem[8]; uint64_t len[8];
        for (uint64_t k = 0; k < n; k++) {
            uint64_t kind = get(), v = get();
            if (kind == 0) x[i++] = v;
            else if (kind == 1) bits[j++] = v;
            else if (kind == 4) x[i++] = (uint64_t)mem[0] + 64 + v;
            else { mem[m] = aligned_alloc(64, (v + 127) / 64 * 64); len[m] = v; if (v && fread(mem[m], v, 1, stdin) != 1) return 1; if (kind == 3) x[i++] = (uint64_t)mem[m] + 64; m++; }
        }
        memcpy(d, bits, 64);
        uint64_t r;
        if (out) { double y = ((part)all[f])(x[0], x[1], x[2], x[3], x[4], x[5], x[6], x[7], d[0], d[1], d[2], d[3], d[4], d[5], d[6], d[7]); memcpy(&r, &y, 8); }
        else r = ((whole)all[f])(x[0], x[1], x[2], x[3], x[4], x[5], x[6], x[7], d[0], d[1], d[2], d[3], d[4], d[5], d[6], d[7]);
        fwrite(&r, 8, 1, stdout);
        for (int k = 0; k < m; k++) { fwrite(mem[k], len[k], 1, stdout); free(mem[k]); }
        fflush(stdout);
    }
}
