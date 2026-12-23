#include "canary_std.h"
/* A graph in columns. A node has a place and a size in three dimensions, place[6*i..]: x y z, width height depth,
   and a time in which it is there, life[2*i..]: from, and up to but not including. Links go from one node to another.
   Space and time belong to the graph alone: no function here needs both, and none changes what a node stands for. */

/* The nodes that are there at time t, in order. Gives how many. */
size_t canary_alive(const i64 *R life, size_t n, i64 t, u32 *R out) {
    size_t k = 0;
    for (size_t i = 0; i < n; i++) { if (k <= i) out[k] = (u32)i; k += (life[2 * i] <= t) & (t < life[2 * i + 1]); }
    return k <= n ? k : n;
}
/* The nodes that are there at time t and touch a box, given like a node. Gives how many. */
size_t canary_within(const f32 *R place, const i64 *R life, size_t n, const f32 *R box, i64 t, u32 *R out) {
    size_t k = 0;
    for (size_t i = 0; i < n; i++) {
        const f32 *p = place + 6 * i;
        int in = (life[2 * i] <= t) & (t < life[2 * i + 1]);
        in &= (p[0] < box[0] + box[3]) & (box[0] < p[0] + p[3]);
        in &= (p[1] < box[1] + box[4]) & (box[1] < p[1] + p[4]);
        in &= (p[2] < box[2] + box[5]) & (box[2] < p[2] + p[5]);
        if (k <= i) out[k] = (u32)i;
        k += (size_t)in;
    }
    return k <= n ? k : n;
}
/* Groups links by where they start: those of node i are to[first[i]] up to first[i + 1]. 1 if all nodes exist, else 0. */
int canary_links(const u32 *R from, const u32 *R target, size_t m, u32 *R first, size_t n, u32 *R to) {
    for (size_t i = 0; i <= n; i++) first[i] = 0;
    for (size_t j = 0; j < m; j++) { size_t i = from[j]; if (i >= n || target[j] >= n) return 0; first[i]++; }
    u32 s = 0;
    for (size_t i = 0; i <= n; i++) { s += first[i]; first[i] = s; }
    for (size_t j = m; j > 0; j--) {
        size_t i = from[j - 1];
        if (i >= n) return 0;
        size_t p = (size_t)first[i] - 1;
        if (p >= m) return 0;
        to[p] = target[j - 1];
        first[i] = (u32)p;
    }
    return 1;
}
/* An order in which every node comes after all that lead to it, and its layer: the longest way to it. Gives how many
   nodes have one. Fewer than n: the others are in a circle or behind one, and their layer is 2^32 - 1. */
size_t canary_layers(const u32 *R first, size_t n, const u32 *R to, size_t m, u32 *R layer, u32 *R order) {
    size_t head = 0, tail = 0;
    for (size_t i = 0; i < n; i++) layer[i] = 0;
    /* First the layer counts what leads to the node. */
    for (size_t j = 0; j < m; j++) { size_t v = to[j]; if (v < n) layer[v]++; }
    for (size_t i = 0; i < n; i++) if (layer[i] == 0 && tail < n) order[tail++] = (u32)i;
    while (head < tail) {
        size_t v = order[head++];
        if (v >= n) return 0;
        size_t j = first[v], end = first[v + 1];
        if (end > m) end = m;
        for (; j < end; j++) {
            size_t w = to[j];
            if (w < n && --layer[w] == 0 && tail < n) { layer[w] = layer[v] + 1; order[tail++] = (u32)w; }
        }
    }
    if (tail == n) return n;
    /* Who was not reached keeps a count. Mark those: clear the marks of the ordered ones by going through the order. */
    for (size_t i = 0; i < n; i++) layer[i] |= 0x80000000;
    for (size_t k = 0; k < tail; k++) { size_t v = order[k]; if (v < n) layer[v] &= 0x7fffffff; }
    for (size_t i = 0; i < n; i++) if (layer[i] >> 31) layer[i] = 0xffffffff;
    return tail;
}
/* How far every node is from those whose distance is 0 at the start; all others start with 2^32 - 1. Gives how many are reached. */
size_t canary_reach(const u32 *R first, size_t n, const u32 *R to, size_t m, u32 *R distance, u32 *R queue) {
    size_t head = 0, tail = 0;
    for (size_t i = 0; i < n; i++) if (distance[i] == 0) { if (tail < n) queue[tail++] = (u32)i; } else distance[i] = 0xffffffff;
    while (head < tail) {
        size_t v = queue[head++];
        if (v >= n) return tail;
        size_t j = first[v], end = first[v + 1];
        if (end > m) end = m;
        for (; j < end; j++) {
            size_t w = to[j];
            if (w < n && distance[w] == 0xffffffff && tail < n) { distance[w] = distance[v] + 1; queue[tail++] = (u32)w; }
        }
    }
    return tail;
}
/* Gives each node a place by its layer: side by side in x, layers in y, groups in z. count is for working. */
void canary_place(const u32 *R layer, const u32 *R group, size_t n, u32 *R count, f32 *R place) {
    for (size_t i = 0; i < n; i++) count[i] = 0;
    for (size_t i = 0; i < n; i++) {
        size_t l = layer[i];
        u32 k = 0;
        if (l < n) k = count[l]++;
        f32 *p = place + 6 * i;
        p[0] = 1.5f * (f32)k; p[1] = 2.0f * (f32)layer[i]; p[2] = 2.0f * (f32)group[i]; p[3] = p[4] = p[5] = 1.0f;
    }
}
