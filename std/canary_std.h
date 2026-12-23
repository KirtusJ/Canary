/* What the sources of the standard library share. C is only the pen here: what counts is the machine code, and that is
   checked after the compiler. Each function stands alone, uses no memory but what it is given, and calls nothing else. */
#include <stddef.h>
#include <stdint.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
typedef int32_t i32; typedef int64_t i64; typedef float f32; typedef double f64;
#define R restrict
#define likely(x) __builtin_expect(!!(x), 1)
#define unlikely(x) __builtin_expect(!!(x), 0)
#if defined(__AVX2__)
#include <immintrin.h>
typedef __m256i v8;
#define load(p) _mm256_loadu_si256((const __m256i *)(p))
#define store(p, v) _mm256_storeu_si256((__m256i *)(p), v)
#define V3 1
#endif
static inline u64 rd64(const u8 *p) { u64 v; __builtin_memcpy(&v, p, 8); return v; }
static inline u32 rd32(const u8 *p) { u32 v; __builtin_memcpy(&v, p, 4); return v; }
static inline void wr64(u8 *p, u64 v) { __builtin_memcpy(p, &v, 8); }
static inline void wr32(u8 *p, u32 v) { __builtin_memcpy(p, &v, 4); }
/* A block of 16 bytes on every machine */
typedef u8 b16 __attribute__((vector_size(16)));
static inline b16 rd16(const u8 *p) { b16 v; __builtin_memcpy(&v, p, 16); return v; }
static inline void wr16(u8 *p, b16 v) { __builtin_memcpy(p, &v, 16); }
void canary_sort_u64(u64 *R a, size_t n, u64 *R w);
