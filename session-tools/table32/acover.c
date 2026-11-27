/* Annealing over cross covers for L-meta-20579.
   State: P pairs (X_p, Y_p); a cross is a 64-bit mask (bits 0-31 rows, 32-63 columns).
   On input (u,v) a cross is true when u is in its rows or v in its columns.
   AND(X,Y) covers: R1 x C2, R2 x C1, (R1&R2) x all, all x (C1&C2). Valid: every pair covers only
   ones, and the pairs together cover every one.
   Cost: greedy (Paar) OR-ensemble gates for all crosses with 2+ leaves, + P ANDs + (P-1) ORs.
   usage: acover start.json table.txt seed steps T0 T1 out_prefix */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <time.h>

#define MAXP 24
static int P;
static uint64_t X[MAXP], Y[MAXP];
static uint32_t A[32];
static uint64_t rs;
static inline uint64_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return rs; }
static inline double urand(void) { return (rnd() >> 11) * (1.0 / 9007199254740992.0); }

static int pair_cover(uint64_t x, uint64_t y, uint32_t *cv) {
  uint32_t R1 = (uint32_t)x, C1 = (uint32_t)(x >> 32), R2 = (uint32_t)y, C2 = (uint32_t)(y >> 32);
  uint32_t cc = C1 & C2;
  for (int u = 0; u < 32; u++) {
    uint32_t c = cc;
    int a = (R1 >> u) & 1, b = (R2 >> u) & 1;
    if (a && b) c = 0xFFFFFFFFu;
    else { if (a) c |= C2; if (b) c |= C1; }
    if (c & ~A[u]) return 0;
    cv[u] = c;
  }
  return 1;
}
static uint32_t PC[MAXP][32];
static int full_cover(void) {
  for (int u = 0; u < 32; u++) {
    uint32_t c = 0;
    for (int p = 0; p < P; p++) c |= PC[p][u];
    if (c != A[u]) return 0;
  }
  return 1;
}

/* Paar greedy over masks. Elements: id -> mask. Covers: per target a list of ids. */
#define MAXE 4096
static uint64_t emask[MAXE];
static int cov[2 * MAXP][64], clen[2 * MAXP];
#define HS 65536
static uint32_t hkey[HS]; static int hcnt[HS]; static int hstamp[HS]; static int stamp = 0;
static int paar(void) {
  int ne = 0, nt = 0, gates = 0;
  for (int i = 0; i < 64; i++) emask[ne++] = 1ULL << i;
  for (int p = 0; p < P; p++) {
    uint64_t t[2] = {X[p], Y[p]};
    for (int s = 0; s < 2; s++) {
      if (__builtin_popcountll(t[s]) < 2) continue;
      clen[nt] = 0;
      for (int i = 0; i < 64; i++) if ((t[s] >> i) & 1) cov[nt][clen[nt]++] = i;
      nt++;
    }
  }
  for (;;) {
    stamp++;
    int best = 0; uint64_t ba = 0, bb = 0; int bi = -1, bj = -1;
    for (int t = 0; t < nt; t++) {
      for (int x = 0; x < clen[t]; x++) for (int y = x + 1; y < clen[t]; y++) {
        int i = cov[t][x], j = cov[t][y];
        if (emask[i] > emask[j]) { int z = i; i = j; j = z; }
        uint32_t key = (uint32_t)i * 4096u + (uint32_t)j;
        uint32_t h = (key * 2654435761u) & (HS - 1);
        while (hstamp[h] == stamp && hkey[h] != key) h = (h + 1) & (HS - 1);
        if (hstamp[h] != stamp) { hstamp[h] = stamp; hkey[h] = key; hcnt[h] = 0; }
        int c = ++hcnt[h];
        uint64_t ma = emask[i], mb = emask[j];
        if (c > best || (c == best && (ma < ba || (ma == ba && mb < bb)))) { best = c; ba = ma; bb = mb; bi = i; bj = j; }
      }
    }
    if (best == 0) break;
    int nid = ne++; emask[nid] = ba | bb; gates++;
    for (int t = 0; t < nt; t++) {
      int pi = -1, pj = -1;
      for (int x = 0; x < clen[t]; x++) { if (cov[t][x] == bi) pi = x; if (cov[t][x] == bj) pj = x; }
      if (pi >= 0 && pj >= 0) {
        int hi = pi > pj ? pi : pj, lo = pi < pj ? pi : pj;
        cov[t][hi] = cov[t][--clen[t]];
        cov[t][lo] = nid;
      }
    }
    if (ne >= MAXE - 2) return 100000;
  }
  return gates;
}
static int cost(void) { return paar() + P + (P - 1); }

static void save(const char *prefix, int c, int seed) {
  char fn[256]; sprintf(fn, "%s_%d_s%d.json", prefix, c, seed);
  FILE *f = fopen(fn, "w"); fprintf(f, "[");
  for (int p = 0; p < P; p++) fprintf(f, "%s%llu, %llu", p ? ", " : "", (unsigned long long)X[p], (unsigned long long)Y[p]);
  fprintf(f, "]\n"); fclose(f);
}
int main(int argc, char **argv) {
  if (argc < 8) { fprintf(stderr, "usage\n"); return 1; }
  int seed = atoi(argv[3]); long steps = atol(argv[4]); double T0 = atof(argv[5]), T1 = atof(argv[6]);
  rs = 0x2545F4914F6CDD1DULL ^ ((uint64_t)seed * 0x9E3779B97F4A7C15ULL); for (int i = 0; i < 10; i++) rnd();
  FILE *tf = fopen(argv[2], "r");
  for (int u = 0; u < 32; u++) { unsigned long r; if (fscanf(tf, "%lu", &r) != 1) return 2; A[u] = (uint32_t)r; }
  fclose(tf);
  FILE *sf = fopen(argv[1], "r"); P = 0; unsigned long long a, b; int ch;
  while ((ch = fgetc(sf)) != EOF && ch != '[');
  while (fscanf(sf, " %llu , %llu", &a, &b) == 2) { X[P] = a; Y[P] = b; P++; fscanf(sf, " ,"); }
  fclose(sf);
  for (int p = 0; p < P; p++) if (!pair_cover(X[p], Y[p], PC[p])) { fprintf(stderr, "pair %d invalid\n", p); return 3; }
  if (!full_cover()) { fprintf(stderr, "start does not cover\n"); return 4; }
  int cur = cost(), best = cur;
  printf("start %d pairs %d\n", cur, P); fflush(stdout);
  time_t t0 = time(NULL);
  uint32_t save_pc[2][32];
  for (long s = 0; s < steps; s++) {
    double T = T0 * pow(T1 / T0, (double)s / steps);
    int r = rnd() % 100, p, q = -1;
    uint64_t ox, oy, qx = 0, qy = 0;
    p = rnd() % P; ox = X[p]; oy = Y[p];
    if (r < 80) { /* toggle one leaf in one cross */
      int leaf = rnd() % 64;
      if (rnd() & 1) X[p] ^= 1ULL << leaf; else Y[p] ^= 1ULL << leaf;
    } else if (r < 90) { /* swap partners between two pairs */
      q = rnd() % P; if (q == p) continue;
      qx = X[q]; qy = Y[q];
      uint64_t t = Y[p]; Y[p] = Y[q]; Y[q] = t;
    } else { /* move one leaf from one cross to another */
      q = rnd() % P; qx = X[q]; qy = Y[q];
      uint64_t *src = (rnd() & 1) ? &X[p] : &Y[p];
      uint64_t *dst = (rnd() & 1) ? &X[q] : &Y[q];
      if (!*src) continue;
      int leaf; do leaf = rnd() % 64; while (!((*src >> leaf) & 1));
      *src &= ~(1ULL << leaf); *dst |= 1ULL << leaf;
    }
    int ok = X[p] && Y[p] && (q < 0 || (X[q] && Y[q]));
    if (ok) { memcpy(save_pc[0], PC[p], sizeof save_pc[0]); ok = pair_cover(X[p], Y[p], PC[p]); }
    if (ok && q >= 0) { memcpy(save_pc[1], PC[q], sizeof save_pc[1]); ok = pair_cover(X[q], Y[q], PC[q]); if (!ok) memcpy(PC[q], save_pc[1], sizeof save_pc[1]); }
    if (ok) ok = full_cover();
    int c2 = 0;
    if (ok) { c2 = cost(); ok = (c2 <= cur) || (urand() < exp((cur - c2) / T)); }
    if (ok) {
      cur = c2;
      if (cur < best) { best = cur; save(argv[7], best, seed); printf("best %d step %ld %.0fs\n", best, s, difftime(time(NULL), t0)); fflush(stdout); }
    } else {
      X[p] = ox; Y[p] = oy; pair_cover(X[p], Y[p], PC[p]);
      if (q >= 0) { X[q] = qx; Y[q] = qy; pair_cover(X[q], Y[q], PC[q]); }
    }
    if (s % 200000 == 0) { printf("step %ld T %.3f cur %d best %d %.0fs\n", s, T, cur, best, difftime(time(NULL), t0)); fflush(stdout); }
  }
  printf("done best %d\n", best);
  return 0;
}
