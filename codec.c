/* PulseSeal codec: lossless block coder, fixed-size packets, live layer and later refinement.
   One packet per block of n samples. Payload = header (2 bytes) | live layer | refinement units | zeros.   */
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <zlib.h>
typedef struct { uint8_t *p; long bit; } bits;
static void put(bits *w, uint32_t v, int n) { for (int i = n - 1; i >= 0; i--, w->bit++) if (v >> i & 1) w->p[w->bit >> 3] |= 0x80 >> (w->bit & 7); }
static uint32_t get(bits *r, int n) { uint32_t v = 0; while (n--) { v = v << 1 | (r->p[r->bit >> 3] >> (7 - (r->bit & 7)) & 1); r->bit++; } return v; }
#define ESC 20
static inline int32_t pred(const int32_t *q, int i, int o) { if (o > i) o = i; switch (o) { case 0: return 0; case 1: return q[i-1]; case 2: return 2*q[i-1] - q[i-2]; default: return 3*q[i-1] - 3*q[i-2] + q[i-3]; } }
static inline uint32_t zz(int32_t r) { return r >= 0 ? 2u * r : -2u * r - 1; }
static inline int32_t unzz(uint32_t u) { return u & 1 ? -(int32_t)((u + 1) >> 1) : (int32_t)(u >> 1); }
/* bits of the block coded after dropping s low bits; returns best predictor and Rice parameter, o = 7 means plain values */
static long plan(const int16_t *x, int n, int s, int B, int *bo, int *bk) {
    int32_t q[n]; for (int i = 0; i < n; i++) q[i] = x[i] >> s;
    long best = (long)n * (B - s); *bo = 7; *bk = 0;
    for (int o = 0; o < 4; o++) { uint32_t u[n]; uint64_t sum = 0; for (int i = 0; i < n; i++) { u[i] = zz(q[i] - pred(q, i, o)); sum += u[i]; }
        int k0 = 0; while (k0 < 14 && ((uint64_t)n << (k0 + 1)) < sum + n) k0++;
        for (int k = k0 > 1 ? k0 - 2 : 0; k <= k0 + 1 && k < 15; k++) { long b = 0; for (int i = 0; i < n; i++) { uint32_t h = u[i] >> k; b += h < ESC ? h + 1 + k : ESC + 18; } if (b < best) { best = b; *bo = o; *bk = k; } } }
    return best; }
static void live_put(bits *w, const int16_t *x, int n, int s, int B, int o, int k) {
    int32_t q[n]; for (int i = 0; i < n; i++) q[i] = x[i] >> s;
    if (o == 7) { for (int i = 0; i < n; i++) put(w, q[i] & ((1u << (B - s)) - 1), B - s); return; }
    for (int i = 0; i < n; i++) { uint32_t u = zz(q[i] - pred(q, i, o)), h = u >> k; if (h < ESC) { for (uint32_t j = 0; j < h; j++) put(w, 1, 1); put(w, 0, 1); put(w, u & ((1u << k) - 1), k); } else { put(w, (1u << ESC) - 1, ESC); put(w, u, 18); } } }
static void live_get(bits *r, int32_t *q, int n, int s, int B, int o, int k) {
    if (o == 7) { for (int i = 0; i < n; i++) { int32_t v = get(r, B - s), t = 1 << (B - s - 1); q[i] = (v ^ t) - t; } return; }
    for (int i = 0; i < n; i++) { int h = 0; while (h < ESC && get(r, 1)) h++; uint32_t u = h < ESC ? (uint32_t)h << k | get(r, k) : get(r, 18); q[i] = pred(q, i, o) + unzz(u); } }
/* size in bytes of each block for the compressors of the leak study */
void sizes(const int16_t *x, long nb, int n, int B, int kind, int32_t *out) {
    for (long b = 0; b < nb; b++, x += n) { int o, k;
        if (kind == 0) out[b] = 2 + (plan(x, n, 0, B, &o, &k) + 7) / 8;                      /* best of four predictors + Rice code */
        else if (kind == 1) { int m = 0; for (int i = 1; i < n; i++) { uint32_t u = zz(x[i] - x[i-1]); while (u >> m) m++; } out[b] = 1 + 2 + (m * (n - 1) + 7) / 8; }  /* first value + differences of one common bit width */
        else if (kind == 2) { int16_t d[n]; d[0] = x[0]; for (int i = 1; i < n; i++) d[i] = x[i] - x[i-1]; uint8_t t[4*n+64]; uLongf L = sizeof t; compress2(t, &L, (uint8_t *)d, 2 * n, 6); out[b] = L - 6; }   /* Deflate on differences, without the 6 bytes of the zlib frame */
        else { int32_t q[n]; long s2 = (B + 7) / 8 * 8; (void)q; for (int i = 1; i < n; i++) { int32_t d = x[i] - x[i-1]; s2 += d >= -127 && d <= 127 ? 8 : 24; } out[b] = s2 / 8; } } } /* one byte per difference, three if it is large */
static int planes(int n, int s) { return (n * s + 7) / 8; }
/* smallest payload that always works: header + plain values with smax bits dropped */
int min_payload(int n, int B, int smax) { return 2 + (n * (B - smax) + 7) / 8; }
/* unit: 24 bit block number, 4 bit highest plane, 4 bit number of planes, then the planes */
#define UH 4
typedef struct { long block; int left; } job;
/* Packet size: R0 for the first cal packets, then the smallest size of the public list that is at least f * (mean lossless size of a block since
   the last review, in the first review since the start) + backlog / V. mode 0: chosen once, 1: reviewed every V packets, 2: reviewed, may only grow.
   returns number of packets; W = row width of pay; Ru[u] = size of packet u; shift[b] = bits dropped in the live layer;
   done[b] = packet that completed block b; backlog[u] = unsent refinement bytes after packet u */
long encode(const int16_t *x, long nb, int n, int B, int W, int R0, int cal, int V, int mode, double f, const int32_t *list, int nl, int smax, int round_to,
            uint8_t *pay, int32_t *Ru, uint8_t *shift, int64_t *done, int32_t *backlog, long maxp) {
    job *q = malloc(sizeof(job) * (nb + 1)); long qh = 0, qt = 0, u = 0, seen = 0; int64_t bl = 0, sum = 0; int R = R0, lo = 2 + (n * (B - smax) + 7) / 8, pl = planes(n, 1);
    for (; u < nb || qh < qt || u % round_to; u++) { if (u >= maxp) { free(q); return -1; }
        if (u < nb && (u == cal || (mode && u > cal && (u - cal) % V == 0))) { double t = f * sum / seen + (double)bl / V; if (t < lo) t = lo; int i = 0; while (i < nl - 1 && list[i] < t) i++; if (mode < 2 || u == cal || list[i] > R) R = list[i]; sum = seen = 0; }
        uint8_t *p = pay + u * W; memset(p, 0, W); Ru[u] = R; int s = 0, o = 7, k = 0, units = 0; long at = 2;
        if (u < nb) { const int16_t *y = x + u * n; long need; for (s = 0; s <= smax; s++) { need = 2 + (plan(y, n, s, B, &o, &k) + 7) / 8; if (!s) { sum += need; seen++; } if (need <= R) break; } if (s > smax) { free(q); return -2; }
            bits w = { p, 16 }; live_put(&w, y, n, s, B, o, k); at = (w.bit + 7) / 8; shift[u] = s; if (s) { q[qt].block = u; q[qt++].left = s; bl += pl * s; } else done[u] = u; }
        while (qh < qt && units < 15) { job *j = &q[qh]; int m = (R - at - UH) / pl; if (R - at < UH + pl) break; if (m > j->left) m = j->left; const int16_t *y = x + j->block * n; bits w = { p + at, 0 }; put(&w, j->block, 24); put(&w, j->left - 1, 4); put(&w, m, 4);
            for (int a = 0; a < m; a++) { w.bit = 8L * (UH + a * pl); for (int i = 0; i < n; i++) put(&w, y[i] >> (j->left - 1 - a) & 1, 1); }
            at += UH + m * pl; units++; bl -= m * pl; j->left -= m; if (!j->left) { done[j->block] = u; qh++; } }
        bits h = { p, 0 }; put(&h, s, 4); put(&h, o, 3); put(&h, k, 4); put(&h, units, 4); put(&h, u < nb, 1); backlog[u] = bl; }
    free(q); return u; }
/* have[u] = 1 if packet u arrived. Output: y = values, miss[b] = number of low bits still unknown (255 = block lost), live = values that were known when packet b arrived */
void decode(const uint8_t *pay, const uint8_t *have, long np, long nb, int n, int B, int R, int16_t *y, int16_t *live, uint8_t *miss) {
    uint16_t *got = calloc(nb, 2); uint8_t *sh = malloc(nb); int16_t *low = calloc(nb * n, 2); int32_t q[n]; memset(sh, 255, nb);
    for (long u = 0; u < np; u++) if (have[u]) { bits r = { (uint8_t *)pay + u * R, 0 }; int s = get(&r, 4), o = get(&r, 3), k = get(&r, 4), units = get(&r, 4), real = get(&r, 1);
        if (real && u < nb) { live_get(&r, q, n, s, B, o, k); sh[u] = s; for (int i = 0; i < n; i++) { y[u*n+i] = q[i] * (1 << s); live[u*n+i] = y[u*n+i] + (s ? 1 << (s - 1) : 0); } } else if (!real) r.bit = 16;
        long at = (r.bit + 7) / 8; int pl = planes(n, 1);
        while (units--) { bits t = { (uint8_t *)pay + u * R + at, 0 }; long b = get(&t, 24); int hi = get(&t, 4), m = get(&t, 4); for (int a = 0; a < m; a++) { t.bit = 8L * (UH + a * pl); got[b] |= 1 << (hi - a); for (int i = 0; i < n; i++) low[b*n+i] |= get(&t, 1) << (hi - a); } at += UH + m * pl; } }
    for (long b = 0; b < nb; b++) { if (sh[b] == 255) { miss[b] = 255; memset(y + b*n, 0, 2*n); memset(live + b*n, 0, 2*n); continue; } int s = sh[b], z = s; while (z && (got[b] >> (z - 1) & 1)) z--; miss[b] = z; for (int i = 0; i < n; i++) y[b*n+i] += (low[b*n+i] >> z << z) + (z ? 1 << (z - 1) : 0); }
    free(got); free(sh); free(low); }
