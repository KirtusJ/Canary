// Runs functions of a module and says what they gave back and which bytes of memory they changed.
//   meaning < cases > answers
// In: length of the image, the image, number of cases. A case: where the function begins, which input is the memory (0 to 5), a seed, six inputs.
// Out, for each case: the result register, how many bytes changed, and each as its place and what stands there now.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#define SIZE 65536
static uint8_t memory[SIZE] __attribute__((aligned(4096)));
static uint8_t was(uint64_t seed, uint32_t k) { uint64_t x = (seed + k) * 0x9e3779b97f4a7c15ull; x ^= x >> 29; x *= 0xbf58476d1ce4e5b9ull; return x >> 56; }
static void in(void *p, size_t n) { if (fread(p, 1, n, stdin) != n) exit(3); }
int main(void) {
    uint32_t n, cases, h[2];
    in(&n, 4);
    uint8_t *p = mmap(0, n + 4096, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (p == MAP_FAILED) return 3;
    in(p, n);
    __builtin___clear_cache((char *)p, (char *)p + n);
    if (mprotect(p, n + 4096, PROT_READ | PROT_EXEC)) return 3;
    in(&cases, 4);
    while (cases--) {
        uint64_t seed, a[6];
        in(h, 8); in(&seed, 8); in(a, 48);
        for (uint32_t k = 0; k < SIZE; k++) memory[k] = was(seed, k);
        a[h[1]] = (uint64_t)(uintptr_t)(memory + 4096);
        uint64_t r = ((uint64_t(*)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t))(void *)(p + h[0]))(a[0], a[1], a[2], a[3], a[4], a[5]);
        uint32_t c = 0;
        for (uint32_t k = 0; k < SIZE; k++) c += memory[k] != was(seed, k);
        fwrite(&r, 8, 1, stdout); fwrite(&c, 4, 1, stdout);
        for (uint32_t k = 0; k < SIZE; k++) if (memory[k] != was(seed, k)) { fwrite(&k, 4, 1, stdout); fwrite(&memory[k], 1, 1, stdout); }
    }
    return 0;
}
