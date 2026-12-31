#include <stdint.h>
#include <stddef.h>
void P(clear)(uint32_t *a, size_t n) { for (size_t i = 0; i < n; i++) a[i] = 0; }
uint64_t P(sum)(const uint32_t *a, size_t n) { uint64_t s = 0; for (size_t i = 0; i < n; i++) s += a[i]; return s; }
size_t P(find)(const uint8_t *a, size_t n, uint8_t x) { for (size_t i = 0; i < n; i++) if (a[i] == x) return i; return n; }
size_t P(count)(const uint8_t *a, size_t n, uint8_t x) { size_t c = 0; for (size_t i = 0; i < n; i++) c += a[i] == x; return c; }
size_t P(below)(const uint32_t *a, size_t n, uint32_t x) { size_t at = 0; while (n) { size_t h = n / 2; if (a[at + h] < x) { at += h + 1; n -= h + 1; } else n = h; } return at; }
size_t P(digits)(uint64_t v, uint8_t *out) { size_t k = 1; for (uint64_t t = v; t >= 10; t /= 10) k++; for (size_t i = k; i--; v /= 10) out[i] = '0' + v % 10; return k; }
