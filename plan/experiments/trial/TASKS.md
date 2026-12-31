# Seven functions

1. reverse(a: write u32[n], n)
   Reverses the array in place.
2. largest(a: read i32[n], n) -> i64 needs n >= 1
   The largest element, with its sign.
3. merge(a: read u32[n], n, b: read u32[m], m, out: write u32[n + m])
   a and b are sorted (rising). Writes all elements of both, sorted, to out.
4. number(a: read u8[n], n, out: write u64[1]) -> size gives result <= n
   Reads decimal digits from the start of a. Writes the value to out[0] and returns how many digits were read.
   If there is no digit at the start, or the value does not fit in 64 bits, returns 0 (out[0] then does not matter).
5. unlink(next: write u32[n] below n, n, head: u32, x: u32) -> u64 needs head < n, x < n
   next holds circles: after node i comes node next[i]. Takes x out of the circle that contains head: the node before x
   now points to the node after x, and next[x] = x. Returns 1, or 0 if x is not in head's circle (then nothing changes).
   If x is alone in its circle (next[x] == x) and head == x, nothing changes and the result is 1.
6. crc32(a: read u8[n], n) -> u32
   The usual CRC-32 (zlib, PNG): start 0xffffffff, for each byte crc ^= byte, then 8 times: shift right by one, and if the
   bit that fell out was 1, crc ^= 0xedb88320. At the end all bits are turned over.
7. sum8(a: read u8[n], n) -> u64
   The sum of all bytes. Must be at least 4 times as fast as a byte by byte loop when n = 4096.
