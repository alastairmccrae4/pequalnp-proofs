/* Boyar-Peralta style distance heuristic for OR ensembles.
   Targets: 64-bit masks (the crosses with 2+ leaves). Base starts as the 64 singletons.
   dist(t) = (fewest base elements inside t whose union is t, by greedy cover) - 1.
   Each step adds the union of two base elements (inside some target) that minimises the summed
   distance; ties by the larger sum of squared distances, then by a seeded random choice.
   usage: bp cross.json seeds  -> prints the best gate count and writes bp_best.txt (the ensemble) */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#define MAXB 1024
#define MAXT 64
static uint64_t T[MAXT]; static int nt;
static uint64_t B[MAXB]; static int nb; static int pa[MAXB], pb[MAXB];
static uint64_t rs;
static inline uint64_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return rs; }
static int gdist(uint64_t t, uint64_t extra) {
  /* greedy cover of t by base elements inside t (plus extra if nonzero) */
  uint64_t left = t; int k = 0;
  while (left) {
    uint64_t bestc = 0; int bc = -1;
    for (int i = 0; i < nb; i++) if (!(B[i] & ~t)) { int c = __builtin_popcountll(B[i] & left); if (c > bc) { bc = c; bestc = B[i]; } }
    if (extra && !(extra & ~t)) { int c = __builtin_popcountll(extra & left); if (c > bc) { bc = c; bestc = extra; } }
    left &= ~bestc; k++;
  }
  return k - 1;
}
int main(int argc, char **argv) {
  FILE *f = fopen(argv[1], "r"); int ch; unsigned long long x; nt = 0;
  while ((ch = fgetc(f)) != EOF && ch != '[');
  while (fscanf(f, " %llu", &x) == 1) { if (__builtin_popcountll(x) >= 2) { int dup = 0; for (int i = 0; i < nt; i++) if (T[i] == x) dup = 1; if (!dup) T[nt++] = x; } if (fscanf(f, " ,") < 0) break; }
  fclose(f);
  int seeds = argc > 2 ? atoi(argv[2]) : 1, best = 1 << 30;
  for (int sd = 0; sd < seeds; sd++) {
    rs = 88172645463325252ULL + sd * 7919; nb = 0;
    for (int i = 0; i < 64; i++) { B[nb] = 1ULL << i; pa[nb] = pb[nb] = -1; nb++; }
    int d[MAXT], sum = 0;
    for (int t = 0; t < nt; t++) { d[t] = gdist(T[t], 0); sum += d[t]; }
    while (sum > 0) {
      int bsum = 1 << 30; long bsq = -1; uint64_t bc = 0; int ba = -1, bbb = -1, ties = 0;
      for (int i = 0; i < nb; i++) for (int j = i + 1; j < nb; j++) {
        uint64_t c = B[i] | B[j];
        if (c == B[i] || c == B[j]) continue;
        int inside = 0;
        for (int t = 0; t < nt; t++) if (d[t] > 0 && !(c & ~T[t])) { inside = 1; break; }
        if (!inside) continue;
        int dup = 0; for (int k = 0; k < nb; k++) if (B[k] == c) { dup = 1; break; }
        if (dup) continue;
        int s = 0; long sq = 0;
        for (int t = 0; t < nt; t++) {
          int dd = d[t];
          if (dd > 0 && !(c & ~T[t])) dd = (c == T[t]) ? 0 : gdist(T[t], c);
          s += dd; sq += (long)dd * dd;
        }
        if (s < bsum || (s == bsum && sq > bsq)) { bsum = s; bsq = sq; bc = c; ba = i; bbb = j; ties = 1; }
        else if (s == bsum && sq == bsq) { ties++; if (rnd() % ties == 0) { bc = c; ba = i; bbb = j; } }
      }
      if (ba < 0) { fprintf(stderr, "stuck\n"); return 1; }
      B[nb] = bc; pa[nb] = ba; pb[nb] = bbb; nb++;
      sum = 0; for (int t = 0; t < nt; t++) { d[t] = (bc == T[t]) ? 0 : gdist(T[t], 0); sum += d[t]; }
    }
    int g = nb - 64;
    if (g < best) {
      best = g;
      FILE *o = fopen("bp_best.txt", "w");
      for (int i = 64; i < nb; i++) fprintf(o, "%d %d %llu\n", pa[i], pb[i], (unsigned long long)B[i]);
      fclose(o);
    }
    printf("seed %d: %d gates (best %d)\n", sd, g, best); fflush(stdout);
  }
  return 0;
}
