/* What each function should do, written down from its description, as simply as possible. Not from the rows, not from 0.1's C. */
#include <stddef.h>
#include <stdint.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
typedef int32_t i32; typedef int64_t i64; typedef float f32; typedef double f64;
void plain_move(u8 *d, const u8 *s, size_t n);
void plain_set(u8 *d, i32 v, size_t n);
i32 plain_compare(const u8 *a, const u8 *b, size_t n);
i32 plain_same(const u8 *a, const u8 *b, size_t n);
size_t plain_find_u8(const u8 *a, size_t n, u8 x);
size_t plain_count_u8(const u8 *a, size_t n, u8 x);
size_t plain_find_text(const u8 *a, size_t n, const u8 *b, size_t m);
size_t plain_below_u32(const u32 *a, size_t n, u32 x);
size_t plain_below_u64(const u64 *a, size_t n, u64 x);
u64 plain_sum_u32(const u32 *a, size_t n);
f64 plain_sum_f64(const f64 *a, size_t n);
f64 plain_dot_f64(const f64 *a, const f64 *b, size_t n);
f32 plain_dot_f32(const f32 *a, const f32 *b, size_t n);
void plain_add_f32(f32 *a, const f32 *b, size_t n, f32 k);
void plain_range_i32(const i32 *a, size_t n, i32 *out);
u64 plain_random(u64 *s);
