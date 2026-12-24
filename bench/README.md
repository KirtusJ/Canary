# Speed

`bench/run.sh CANARY OUT.jsonl` measures the library for x86-64-v3 against [`plain.c`](plain.c): the same tasks as a C programmer writes them without thinking about vectors, compiled by gcc 13.3 and clang 18.1 with `-O3 -march=x86-64-v3`. `python3 bench/table.py OUT.jsonl` makes the table.

These numbers are from 24 December 2026, on a virtual machine with an Intel Xeon at 2.1 GHz, and each is the best of many repetitions. Above 1, Canary is faster. The four columns are sizes: 16, 100, 1,000 and 16,384 elements or bytes. The last two compare the average (geometric) with each compiler.

```
function       best of gcc and clang / Canary, by size  against gcc  against clang
move             1.50    0.78    0.62    1.00                0.92         0.94
set              1.55    0.92    0.96    1.00                1.08         1.08
compare          0.99    0.85    0.93    0.89                0.91         0.91
same             1.30    1.36    1.35    1.01                1.29         1.38
find_u8          1.67   10.65   29.42   36.16               12.06        11.79
count_u8         0.66    2.07    8.01   12.94                5.91         3.44
find_text        0.78    2.03   12.92   20.23                4.56         4.64
below_u32        5.61    5.24    5.40    4.75                5.53         5.24
below_u64        5.65    5.27    5.58    4.24                5.39         5.15
sum_u32          0.89    0.92    1.26    0.94                1.42         0.99
sum_f64          1.22    4.23   11.85    7.09                4.57         4.71
dot_f64          1.53    4.32    7.79    4.49                3.90         5.87
dot_f32          0.69    5.25   13.10    7.90                4.39         7.19
add_f32          1.10    0.95    0.97    0.96                1.10         1.18
range_i32        1.64    1.10    0.92    0.98                1.52         1.32
utf8             0.97   12.22   30.92   40.75               11.22        11.31
hex_write        4.31    5.58    9.13   11.25                8.23         7.05
hex_read         4.33    4.58    9.54   43.02                9.50        14.76
base64_write     0.96    1.14    1.00    1.00                1.02         1.13
base64_read      2.52    3.03    3.32   12.07                4.18         5.18
crc32c           6.08   25.73   33.28   22.67               18.83        18.54
hash             3.07   13.00   14.68   11.23                9.36         9.06
sort_u32         3.74    1.74    7.46   12.51                5.15         5.05
sort_u64         3.88    0.86    2.78    5.84                2.72         2.81
where_u32        1.57    2.02    2.89    9.25                5.15         3.03
take_u32         0.81    0.82    0.89    0.96                1.29         0.87
sum_by_u32       1.00    0.91    0.82    1.00                1.08         0.93
join_u32         0.58    0.91    0.95    0.95                0.93         0.83
alive            0.93    0.65    0.95    5.30                1.78         1.33
layers           0.93    0.90    0.85    1.04                1.11         0.93
map_find         1.02    0.98    1.03    0.98                1.00         1.00
sha256_blocks    1.03    1.03    1.03                        1.03         2.46
random           1.05                                        1.05         1.22
number_read      1.49                                        1.49         1.82
number_write     1.91                                        1.91         2.17
next             1.00                                        1.00         1.00
ring_put         1.00                                        1.00         1.00
37 functions; 24 more than 5 % faster than the better compiler, 7 the same, 6 slower
```

The other functions of the library were not measured.

## How to read this

- The machine code of the library comes from the same two compilers. So this does not compare languages. It compares a library written with vectors in mind and checked, with loops that are not.
- **Not the same work.** Sums of fractions are added in several rows at once, so their last digits can differ from the plain loop, and a compiler may not do that without being asked. Sorting, hashing, CRC and binary search use other methods than the plain versions: sorting is measured against `qsort`, and the plain hash is FNV-1a, whose results are others.
- **Where Canary is slower.** `move` and `compare` meet the C library, which is what the compilers call, and which has code for 64-byte vectors that this processor has and v3 does not. `take_u32`, `sum_by_u32`, `join_u32` and `layers` check every index they read from memory. Plain C does not, and that is the price: up to 19 % of the speed, and for the smallest join 42 %.
- Being checked costs nothing while a function runs. What costs is a comparison the function needs so that it can be accepted.
- For SHA-256 there is also `canary_sha256_blocks_ni`, for processors with instructions for it. It is not in the table, since the plain version cannot use them.
