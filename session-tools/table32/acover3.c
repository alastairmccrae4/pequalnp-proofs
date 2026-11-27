/* Cover annealing with terms that AND 2 or 3 crosses, a cross optionally negated.
   Cross = 64-bit mask (rows bits 0-31, columns 32-63): true on (u,v) when u in R or v in C.
   NOT cross: true when u not in R and v not in C.
   Term = AND of its crosses; output = OR of terms. Valid: each term true only on ones, all
   terms together cover every one.
   Cost = Paar OR-ensemble over all crosses (2+ leaves) + #NOT + sum(k-1) ANDs + (#terms - 1).
   usage: acover3 start.json table.txt seed steps T0 T1 out_prefix   (start: pairs list) */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <time.h>
#define MAXT 24
#define K 3
static int NT, k_[MAXT], neg[MAXT][K];
static uint64_t cr[MAXT][K];
static uint32_t A[32], TC[MAXT][32];
static uint64_t rs;
static inline uint64_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return rs; }
static inline double urand(void) { return (rnd() >> 11) * (1.0 / 9007199254740992.0); }
static int term_cover(int t) {
  for (int u = 0; u < 32; u++) {
    uint32_t c = 0xFFFFFFFFu;
    for (int i = 0; i < k_[t]; i++) {
      uint32_t R = (uint32_t)cr[t][i], C = (uint32_t)(cr[t][i] >> 32);
      int in = (R >> u) & 1;
      if (!neg[t][i]) c &= in ? 0xFFFFFFFFu : C;
      else c &= in ? 0u : ~C;
    }
    if (c & ~A[u]) return 0;
    TC[t][u] = c;
  }
  return 1;
}
static int full_cover(void) {
  for (int u = 0; u < 32; u++) { uint32_t c = 0; for (int t = 0; t < NT; t++) c |= TC[t][u]; if (c != A[u]) return 0; }
  return 1;
}
#define MAXE 4096
static uint64_t emask[MAXE]; static int cov[MAXT * K][64], clen[MAXT * K];
#define HS 65536
static uint32_t hkey[HS]; static int hcnt[HS], hstamp[HS], stamp = 0;
static int paar(void) {
  int ne = 0, nt = 0, gates = 0;
  for (int i = 0; i < 64; i++) emask[ne++] = 1ULL << i;
  for (int t = 0; t < NT; t++) for (int i = 0; i < k_[t]; i++) {
    uint64_t m = cr[t][i]; if (__builtin_popcountll(m) < 2) continue;
    int dup = 0; for (int q = 0; q < nt && !dup; q++) { uint64_t mm = 0; for (int x = 0; x < clen[q]; x++) mm |= 1ULL << cov[q][x]; if (mm == m) dup = 1; }
    if (dup) continue;
    clen[nt] = 0; for (int b = 0; b < 64; b++) if ((m >> b) & 1) cov[nt][clen[nt]++] = b; nt++;
  }
  for (;;) {
    stamp++; int best = 0; uint64_t ba = 0, bb = 0; int bi = -1, bj = -1;
    for (int t = 0; t < nt; t++) for (int x = 0; x < clen[t]; x++) for (int y = x + 1; y < clen[t]; y++) {
      int i = cov[t][x], j = cov[t][y]; if (emask[i] > emask[j]) { int z = i; i = j; j = z; }
      uint32_t key = (uint32_t)i * 4096u + (uint32_t)j, h = (key * 2654435761u) & (HS - 1);
      while (hstamp[h] == stamp && hkey[h] != key) h = (h + 1) & (HS - 1);
      if (hstamp[h] != stamp) { hstamp[h] = stamp; hkey[h] = key; hcnt[h] = 0; }
      int c = ++hcnt[h]; uint64_t ma = emask[i], mb = emask[j];
      if (c > best || (c == best && (ma < ba || (ma == ba && mb < bb)))) { best = c; ba = ma; bb = mb; bi = i; bj = j; }
    }
    if (!best) break;
    int nid = ne++; emask[nid] = ba | bb; gates++;
    for (int t = 0; t < nt; t++) { int pi = -1, pj = -1;
      for (int x = 0; x < clen[t]; x++) { if (cov[t][x] == bi) pi = x; if (cov[t][x] == bj) pj = x; }
      if (pi >= 0 && pj >= 0) { int hi = pi > pj ? pi : pj, lo = pi < pj ? pi : pj; cov[t][hi] = cov[t][--clen[t]]; cov[t][lo] = nid; } }
    if (ne >= MAXE - 2) return 100000;
  }
  return gates;
}
static int cost(void) {
  int c = paar(), ands = 0, nots = 0;
  for (int t = 0; t < NT; t++) { ands += k_[t] - 1; for (int i = 0; i < k_[t]; i++) nots += neg[t][i]; }
  return c + ands + nots + (NT - 1);
}
static void save(const char *pre, int c, int seed) {
  char fn[256]; sprintf(fn, "%s_%d_s%d.txt", pre, c, seed); FILE *f = fopen(fn, "w");
  fprintf(f, "%d\n", NT);
  for (int t = 0; t < NT; t++) { fprintf(f, "%d", k_[t]); for (int i = 0; i < k_[t]; i++) fprintf(f, " %d %llu", neg[t][i], (unsigned long long)cr[t][i]); fprintf(f, "\n"); }
  fclose(f);
}
int main(int argc, char **argv) {
  int seed = atoi(argv[3]); long steps = atol(argv[4]); double T0 = atof(argv[5]), T1 = atof(argv[6]);
  rs = 0xD1B54A32D192ED03ULL ^ ((uint64_t)seed * 0x9E3779B97F4A7C15ULL); for (int i = 0; i < 10; i++) rnd();
  FILE *tf = fopen(argv[2], "r"); for (int u = 0; u < 32; u++) { unsigned long r; if (fscanf(tf, "%lu", &r) != 1) return 2; A[u] = (uint32_t)r; } fclose(tf);
  FILE *sf = fopen(argv[1], "r"); int ch; unsigned long long a, b; NT = 0;
  while ((ch = fgetc(sf)) != EOF && ch != '[');
  while (fscanf(sf, " %llu , %llu", &a, &b) == 2) { k_[NT] = 2; cr[NT][0] = a; cr[NT][1] = b; neg[NT][0] = neg[NT][1] = 0; NT++; if (fscanf(sf, " ,") < 0) break; }
  fclose(sf);
  for (int t = 0; t < NT; t++) if (!term_cover(t)) { fprintf(stderr, "term %d invalid\n", t); return 3; }
  if (!full_cover()) { fprintf(stderr, "start does not cover\n"); return 4; }
  int cur = cost(), best = cur; printf("start %d terms %d\n", cur, NT); fflush(stdout);
  time_t t0 = time(NULL);
  static uint64_t scr[MAXT][K]; static int sk[MAXT], sneg[MAXT][K]; static uint32_t sTC[MAXT][32];
  for (long s = 0; s < steps; s++) {
    double T = T0 * pow(T1 / T0, (double)s / steps);
    memcpy(scr, cr, sizeof cr); memcpy(sk, k_, sizeof k_); memcpy(sneg, neg, sizeof neg); int sNT = NT;
    int t = rnd() % NT, q = -1, r = rnd() % 100;
    if (r < 70) { int i = rnd() % k_[t]; cr[t][i] ^= 1ULL << (rnd() % 64); }
    else if (r < 78) { q = rnd() % NT; if (q == t) continue; int i = rnd() % k_[t], j = rnd() % k_[q];
      uint64_t x = cr[t][i]; cr[t][i] = cr[q][j]; cr[q][j] = x; int y = neg[t][i]; neg[t][i] = neg[q][j]; neg[q][j] = y; }
    else if (r < 84) { q = rnd() % NT; int i = rnd() % k_[t], j = rnd() % k_[q]; if (!cr[t][i]) continue;
      int leaf; do leaf = rnd() % 64; while (!((cr[t][i] >> leaf) & 1)); cr[t][i] &= ~(1ULL << leaf); cr[q][j] |= 1ULL << leaf; }
    else if (r < 90) { /* add a third cross: a copy of a cross elsewhere with one leaf changed */
      if (k_[t] >= K) continue; int u = rnd() % NT, i = rnd() % k_[u];
      cr[t][k_[t]] = cr[u][i] ^ (1ULL << (rnd() % 64)); neg[t][k_[t]] = rnd() % 4 == 0; k_[t]++; }
    else if (r < 95) { /* drop a cross from a 3-term */
      if (k_[t] <= 2) continue; int i = rnd() % k_[t]; cr[t][i] = cr[t][k_[t] - 1]; neg[t][i] = neg[t][k_[t] - 1]; k_[t]--; }
    else { int i = rnd() % k_[t]; neg[t][i] ^= 1; }
    int ok = 1;
    for (int x = 0; x < NT && ok; x++) for (int i = 0; i < k_[x]; i++) if (!cr[x][i]) ok = 0;
    if (ok) { memcpy(sTC, TC, sizeof TC); ok = term_cover(t) && (q < 0 || term_cover(q)) && full_cover(); }
    int c2 = 0;
    if (ok) { c2 = cost(); ok = c2 <= cur || urand() < exp((cur - c2) / T); }
    if (ok) { cur = c2; if (cur < best) { best = cur; save(argv[7], best, seed); printf("best %d step %ld %.0fs\n", best, s, difftime(time(NULL), t0)); fflush(stdout); } }
    else { memcpy(cr, scr, sizeof cr); memcpy(k_, sk, sizeof k_); memcpy(neg, sneg, sizeof neg); NT = sNT; memcpy(TC, sTC, sizeof TC); }
    if (s % 500000 == 0) { int n3 = 0, nn = 0; for (int x = 0; x < NT; x++) { n3 += k_[x] == 3; for (int i = 0; i < k_[x]; i++) nn += neg[x][i]; }
      printf("step %ld T %.3f cur %d best %d triples %d nots %d %.0fs\n", s, T, cur, best, n3, nn, difftime(time(NULL), t0)); fflush(stdout); }
  }
  printf("done best %d\n", best); return 0;
}
