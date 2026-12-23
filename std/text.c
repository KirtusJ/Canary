#include "canary_std.h"

/* How many bytes from the start are valid UTF-8: n if all are. After RFC 3629: no overlong forms, no surrogates. */
size_t canary_utf8(const u8 *a, size_t n) {
    size_t i = 0;
    while (i < n) {
#if V3
        while (n - i >= 32) { u32 m = (u32)_mm256_movemask_epi8(load(a + i)); if (m) { i += (size_t)__builtin_ctz(m); break; } i += 32; }
        if (i >= n) break;
#else
        while (n - i >= 8 && !(rd64(a + i) & 0x8080808080808080ull)) i += 8;
        if (i >= n) break;
#endif
        u8 c = a[i];
        if (c < 0x80) { i++; continue; }
        size_t left = n - i;
        if (c < 0xc2 || c > 0xf4) return i;
        if (left < 2) return i;
        u8 d = a[i + 1];
        if (c < 0xe0) { if ((d & 0xc0) != 0x80) return i; i += 2; continue; }
        u8 low = c == 0xe0 ? 0xa0 : c == 0xf0 ? 0x90 : 0x80, high = c == 0xed ? 0x9f : c == 0xf4 ? 0x8f : 0xbf;
        if (d < low || d > high || left < 3 || (a[i + 2] & 0xc0) != 0x80) return i;
        if (c < 0xf0) { i += 3; continue; }
        if (left < 4 || (a[i + 3] & 0xc0) != 0x80) return i;
        i += 4;
    }
    return n;
}
void canary_hex_write(const u8 *R a, size_t n, u8 *R out) {
    size_t i = 0;
#if V3
    const __m128i digits = _mm_setr_epi8('0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f');
    const v8 table = _mm256_broadcastsi128_si256(digits), four = _mm256_set1_epi8(15);
    if (n >= 16) for (; i <= n - 16; i += 16) {
        v8 x = _mm256_cvtepu8_epi16(_mm_loadu_si128((const __m128i *)(a + i)));
        x = _mm256_and_si256(_mm256_or_si256(_mm256_srli_epi16(x, 4), _mm256_slli_epi16(x, 8)), four);
        store(out + 2 * i, _mm256_shuffle_epi8(table, x));
    }
#endif
    for (; i < n; i++) { u8 h = a[i] >> 4, l = a[i] & 15; out[2 * i] = (u8)(h + (h < 10 ? '0' : 'a' - 10)); out[2 * i + 1] = (u8)(l + (l < 10 ? '0' : 'a' - 10)); }
}
/* 1 if all were digits, else 0. No branch depends on the digits. */
int canary_hex_read(const u8 *R a, size_t n, u8 *R out) {
    u32 bad = 0;
    size_t i = 0;
#if V3
    if (n >= 16) {
        const v8 zero = _mm256_set1_epi8('0'), nine = _mm256_set1_epi8(9), small = _mm256_set1_epi8(32), letter = _mm256_set1_epi8('a'), five = _mm256_set1_epi8(5), ten = _mm256_set1_epi8(10), join = _mm256_set1_epi16(0x0110);
        v8 good = _mm256_set1_epi8(-1);
        for (; i <= n - 16; i += 16) {
            v8 c = load(a + 2 * i), d = _mm256_sub_epi8(c, zero), l = _mm256_sub_epi8(_mm256_or_si256(c, small), letter);
            v8 isd = _mm256_cmpeq_epi8(_mm256_min_epu8(d, nine), d), isl = _mm256_cmpeq_epi8(_mm256_min_epu8(l, five), l);
            good = _mm256_and_si256(good, _mm256_or_si256(isd, isl));
            v8 v = _mm256_maddubs_epi16(_mm256_or_si256(_mm256_and_si256(d, isd), _mm256_and_si256(_mm256_add_epi8(l, ten), isl)), join);
            v = _mm256_permute4x64_epi64(_mm256_packus_epi16(v, v), 0x08);
            _mm_storeu_si128((__m128i *)(out + i), _mm256_castsi256_si128(v));
        }
        bad = ~(u32)_mm256_movemask_epi8(good) != 0;
    }
#endif
    for (; i < n; i++) {
        u32 v = 0;
        for (size_t j = 0; j < 2; j++) {
            u32 c = a[2 * i + j], d = c - '0', l = (c | 32) - 'a';
            u32 digit = d < 10, letter = l < 6;
            v = v << 4 | (digit ? d : letter ? l + 10 : 0);
            bad |= !(digit | letter);
        }
        out[i] = (u8)v;
    }
    return !bad;
}
/* With = at the end. Gives the length, 4 for each 3 begun. */
size_t canary_base64_write(const u8 *R a, size_t n, u8 *R out, size_t m) {
    static const u8 letters[64] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    size_t i = 0, k = 0;
    while (n - i >= 3 && m - k >= 4) {
        u32 v = (u32)a[i] << 16 | (u32)a[i + 1] << 8 | a[i + 2];
        out[k] = letters[v >> 18]; out[k + 1] = letters[v >> 12 & 63]; out[k + 2] = letters[v >> 6 & 63]; out[k + 3] = letters[v & 63];
        i += 3; k += 4;
    }
    if (i < n && m - k >= 4) {
        u32 v = (u32)a[i] << 16 | (n - i > 1 ? (u32)a[i + 1] << 8 : 0);
        out[k] = letters[v >> 18]; out[k + 1] = letters[v >> 12 & 63]; out[k + 2] = n - i > 1 ? letters[v >> 6 & 63] : '='; out[k + 3] = '=';
        k += 4;
    }
    return k;
}
/* Gives the length, or -1 if this is not base64 as canary_base64_write writes it. There is one way to write everything. */
#define X4 255, 255, 255, 255
#define X16 X4, X4, X4, X4
static const u8 values[256] = {
    X16, X16, X4, X4, 255, 255, 255, 62, 255, 255, 255, 63, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 255, 255, X4,
    255, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 255, X4,
    255, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 255, X4,
    X16, X16, X16, X16, X16, X16, X16, X16};
i64 canary_base64_read(const u8 *R a, size_t n, u8 *R out, size_t m) {
    size_t i = 0, k = 0;
    if (n % 4) return -1;
    if (n == 0) return 0;
    while (n - i > 4 && m - k >= 3) {
        u32 p = values[a[i]], q = values[a[i + 1]], r = values[a[i + 2]], s = values[a[i + 3]];
        if ((p | q | r | s) & 0x80) return -1;
        u32 v = p << 18 | q << 12 | r << 6 | s;
        out[k] = (u8)(v >> 16); out[k + 1] = (u8)(v >> 8); out[k + 2] = (u8)v;
        i += 4; k += 3;
    }
    if (n - i != 4 || m - k < 1) return -1;
    u32 p = values[a[i]], q = values[a[i + 1]];
    if ((p | q) & 0x80) return -1;
    out[k] = (u8)(p << 2 | q >> 4);
    if (a[i + 3] == '=') {
        if (a[i + 2] == '=') return q & 15 ? -1 : (i64)k + 1;
        u32 r = values[a[i + 2]];
        if (r & 0x80 || r & 3 || m - k < 2) return -1;
        out[k + 1] = (u8)(q << 4 | r >> 2);
        return (i64)k + 2;
    }
    u32 r = values[a[i + 2]], s = values[a[i + 3]];
    if ((r | s) & 0x80 || m - k < 3) return -1;
    out[k + 1] = (u8)(q << 4 | r >> 2); out[k + 2] = (u8)(r << 6 | s);
    return (i64)k + 3;
}
/* Reads digits from the start. Gives how many bytes were read, 0 if there is no number or it does not fit in 64 bits. */
size_t canary_number_read(const u8 *R a, size_t n, u64 *R out) {
    u64 v = 0;
    size_t i = 0, zeros = 0;
    for (; zeros < n && a[zeros] == '0'; zeros++);
    /* Nineteen digits always fit. */
    size_t most = n - zeros < 19 ? n - zeros : 19;
    for (; i < most; i++) {
        u32 d = (u32)a[zeros + i] - '0';
        if (d > 9) { most = 0; break; }
        v = v * 10 + d;
    }
    i += zeros;
    if (most == 19 && i < n) {
        u32 d = (u32)a[i] - '0';
        if (d <= 9) {
            if (v > 1844674407370955161ull || (v == 1844674407370955161ull && d > 5)) return 0;
            v = v * 10 + d;
            i++;
            if (i < n && (u32)a[i] - '0' <= 9) return 0;
        }
    }
    if (i) out[0] = v;
    return i;
}
/* Eight digits at once, the first in the lowest byte. x is below 10^8. */
static inline u64 eight(u32 x) {
    u64 m = x / 10000 | (u64)(x % 10000) << 32;
    u64 h = m * 10486 >> 20 & 0x0000007f0000007full;
    m = h | (m - 100 * h) << 16;
    h = m * 103 >> 10 & 0x000f000f000f000full;
    return (h | (m - 10 * h) << 8) + 0x3030303030303030ull;
}
/* Gives the number of digits. What is behind them in out is overwritten, too. */
size_t canary_number_write(u64 v, u8 *R out) {
    static const u64 ten[20] = {0, 10ull, 100ull, 1000ull, 10000ull, 100000ull, 1000000ull, 10000000ull, 100000000ull, 1000000000ull, 10000000000ull, 100000000000ull, 1000000000000ull, 10000000000000ull, 100000000000000ull, 1000000000000000ull, 10000000000000000ull, 100000000000000000ull, 1000000000000000000ull, 10000000000000000000ull};
    size_t bits = 64 - (size_t)__builtin_clzll(v | 1), k = bits * 1233 >> 12;
    k += k == 0 || v >= ten[k];
    u8 t[48];
    u64 low = v % 10000000000000000ull;
    wr64(t, eight((u32)(v / 10000000000000000ull)));
    wr64(t + 8, eight((u32)(low / 100000000)));
    wr64(t + 16, eight((u32)(low % 100000000)));
    wr64(t + 24, 0); wr64(t + 32, 0); wr64(t + 40, 0);
    /* The number ends at 24. */
    u64 a = rd64(t + 24 - k), b = rd64(t + 32 - k);
    u32 c = rd32(t + 40 - k);
    wr64(out, a); wr64(out + 8, b); wr32(out + 16, c);
    return k;
}
/* Reads JSON into a flat list. Each entry has four numbers: kind, from, to, and the entry after everything inside it.
   Kinds: 1 object, 2 list, 3 text, 4 number, 5 true, 6 false, 7 null. In an object names and values alternate.
   Texts are given without their marks and are not unescaped. Gives the number of entries, or -(place + 1) of the first
   mistake, or -(n + 2) if there is no room. As deep as there is room, for the open ones are kept in the list itself. */
i64 canary_json(const u8 *R a, size_t n, u32 *R t, size_t room) {
    const u32 none = 0xffffffff;
    size_t i = 0, k = 0;
    u32 open = none;            /* the innermost open entry; its fourth number is the one around it */
    u32 state = 0;              /* 0 a value; 1 a value or the end; 2 a name or the end; 3 a name; 4 : 5 , or the end; 6 the end of all */
    for (; i < n; ) {
        u8 c = a[i];
        if (c == ' ' || c == '\n' || c == '\r' || c == '\t') { i++; continue; }
        if (state == 4) { if (c != ':') return -(i64)i - 1; state = 0; i++; continue; }
        if (state == 5 && c == ',') { if (open >= k) return -(i64)i - 1; state = t[4 * (size_t)open] == 1 ? 3 : 0; i++; continue; }
        if (state == 6) return -(i64)i - 1;
        if (c == '}' || c == ']') {
            if (open >= k) return -(i64)i - 1;
            u32 *e = t + 4 * (size_t)open;
            if (e[0] != (c == '}' ? 1u : 2u) || !(state == 5 || state == (c == '}' ? 2u : 1u))) return -(i64)i - 1;
            u32 up = e[3];
            i++;
            e[2] = (u32)i; e[3] = (u32)k;
            open = up;
            state = up == none ? 6 : 5;
            continue;
        }
        if (state == 5) return -(i64)i - 1;
        if (k >= room) return -(i64)n - 2;
        u32 *e = t + 4 * k;
        size_t from = i;
        u32 kind;
        if (c == '"') {
            from = ++i;
            for (;;) {
                if (i >= n) return -(i64)n - 1;
                u8 d = a[i];
                if (d == '"') break;
                if (d < 0x20) return -(i64)i - 1;
                i++;
                if (d != '\\') continue;
                if (i >= n) return -(i64)n - 1;
                d = a[i++];
                if (d == 'u') {
                    if (n - i < 4) return -(i64)n - 1;
                    for (size_t j = 0; j < 4; j++) { u32 h = a[i + j]; if (h - '0' > 9u && (h | 32) - 'a' > 5u) return -(i64)(i + j) - 1; }
                    i += 4;
                } else if (d != '"' && d != '\\' && d != '/' && d != 'b' && d != 'f' && d != 'n' && d != 'r' && d != 't') return -(i64)i;
            }
            e[0] = 3; e[1] = (u32)from; e[2] = (u32)i; e[3] = (u32)k + 1;
            i++; k++;
            state = state >= 2 ? 4 : open == none ? 6 : 5;
            continue;
        }
        if (state >= 2) return -(i64)i - 1;
        if (c == '{' || c == '[') {
            e[0] = c == '{' ? 1 : 2; e[1] = (u32)i; e[2] = 0; e[3] = open;
            open = (u32)k;
            i++; k++;
            state = c == '{' ? 2 : 1;
            continue;
        }
        if (c == '-' || (c >= '0' && c <= '9')) {
            kind = 4;
            if (c == '-') i++;
            if (i >= n) return -(i64)n - 1;
            if (a[i] == '0') i++;
            else { size_t s = i; while (i < n && (u32)a[i] - '0' <= 9u) i++; if (i == s) return -(i64)i - 1; }
            if (i < n && a[i] == '.') { i++; size_t s = i; while (i < n && (u32)a[i] - '0' <= 9u) i++; if (i == s) return -(i64)i - 1; }
            if (i < n && (a[i] | 32) == 'e') { i++; if (i < n && (a[i] == '+' || a[i] == '-')) i++; size_t s = i; while (i < n && (u32)a[i] - '0' <= 9u) i++; if (i == s) return -(i64)i - 1; }
        }
        else if (c == 't' && n - i >= 4 && rd32(a + i) == 0x65757274) { kind = 5; i += 4; }
        else if (c == 'n' && n - i >= 4 && rd32(a + i) == 0x6c6c756e) { kind = 7; i += 4; }
        else if (c == 'f' && n - i >= 5 && rd32(a + i + 1) == 0x65736c61) { kind = 6; i += 5; }
        else return -(i64)i - 1;
        e[0] = kind; e[1] = (u32)from; e[2] = (u32)i; e[3] = (u32)k + 1;
        k++;
        state = open == none ? 6 : 5;
    }
    return state == 6 ? (i64)k : -(i64)n - 1;
}
