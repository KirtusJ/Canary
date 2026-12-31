#include <stdio.h>
#include <string.h>
#include "many.h" /* canary header many.canary -o many.h */
int main(void) {
    uint64_t a[5] = {1, 2, 3, 4, 90}; uint8_t t[] = "hello, world"; int16_t m[4] = {1, 2, 3, 4}; uint8_t c[20]; uint32_t p[9];
    capital(t, strlen((char *)t)); int32_t r = mix(m, 4, -5, 300); uint64_t k = copied(t, 13, c, 20); places(p, 9);
    printf("%llu %s %d %d %llu %s %u\n", (unsigned long long)sum(a, 5), t, r, m[3], (unsigned long long)k, c, p[8]); return 0; }
/* A program of C with functions that canary checked:
     canary make many.txt -o many.canary
     canary header many.canary -o many.h
     canary object many.canary -o many.obj      (many.o on Linux)
     gcc use.c many.obj -o use
   It prints: 100 HELLO, WORLD 295 295 13 HELLO, WORLD 8 */
