/* Neutral-drift search for a small fan-in-2 AND/OR/NOT circuit that represents a 32x32 table on
   the 1024 one-row/one-column inputs (unit L-meta-20579).
   Genome: G nodes; node j makes wire 64+j from (op, a, b), a, b < 64+j; op 0 AND, 1 OR, 2 NOT(a).
   A mutation changes one gene; it is kept when the circuit still matches the table on all 1024
   inputs and its active size is at most best + slack. Inactive nodes drift freely.
   usage: cgp start.txt table.txt seed G slack seconds outprefix */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>

static int NI;
#define W 9
#define MAXG 400
static int G, op[MAXG], ga[MAXG], gb[MAXG], outw;
static uint64_t val[64 + MAXG][W], target[W];
static uint64_t rs; static int NP_;
static inline uint64_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return rs; }

static void eval_from(int j0) {
  for (int j = j0; j < G; j++) {
    uint64_t *d = val[NI + j], *x = val[ga[j]], *y = val[gb[j]];
    if (op[j] == 0) for (int k = 0; k < W; k++) d[k] = x[k] & y[k];
    else if (op[j] == 1) for (int k = 0; k < W; k++) d[k] = x[k] | y[k];
    else for (int k = 0; k < W; k++) d[k] = ~x[k];
  }
}
static char act[MAXG];
static int active_size(void) {
  memset(act, 0, G);
  int st[MAXG], sp = 0, n = 0;
  if (outw >= NI) st[sp++] = outw - NI;
  while (sp) {
    int j = st[--sp];
    if (act[j]) continue;
    act[j] = 1; n++;
    if (ga[j] >= NI && !act[ga[j] - NI]) st[sp++] = ga[j] - NI;
    if (op[j] != 2 && gb[j] >= NI && !act[gb[j] - NI]) st[sp++] = gb[j] - NI;
  }
  return n;
}
static int correct(void) {
  uint64_t *o = val[outw];
  for (int k = 0; k < W; k++) { uint64_t m = ~0ULL; if (k == (NP_ >> 6) && (NP_ & 63)) m = (1ULL << (NP_ & 63)) - 1; else if (k > (NP_ >> 6)) m = 0;
    if ((o[k] ^ target[k]) & m) return 0; }
  return 1;
}
static void save(const char *prefix, int size, int seed) {
  char fn[256]; sprintf(fn, "%s_%d_s%d.txt", prefix, size, seed);
  FILE *f = fopen(fn, "w");
  int map[64 + MAXG]; for (int i = 0; i < NI; i++) map[i] = i;
  int n = 0;
  for (int j = 0; j < G; j++) if (act[j]) map[NI + j] = NI + n++;
  fprintf(f, "%d %d\n", n, map[outw]);
  for (int j = 0; j < G; j++) if (act[j]) {
    int a = map[ga[j]], b = op[j] == 2 ? map[ga[j]] : map[gb[j]];
    if (op[j] != 2 && a > b) { int t = a; a = b; b = t; }
    fprintf(f, "%d %d %d\n", op[j], a, b);
  }
  fclose(f);
}
int main(int argc, char **argv) {
  if (argc < 8) { fprintf(stderr, "usage\n"); return 1; }
  int seed = atoi(argv[3]); G = atoi(argv[4]); int slack = atoi(argv[5]); double secs = atof(argv[6]);
  rs = 0x9E3779B97F4A7C15ULL ^ (uint64_t)(seed * 2654435761ULL + 1);
  for (int i = 0; i < 10; i++) rnd();
  memset(val, 0, sizeof val); memset(target, 0, sizeof target);
  FILE *tf = fopen(argv[2], "r"); int np; if (fscanf(tf, "%d %d", &NI, &np) != 2) return 2;
  for (int p = 0; p < np; p++) { char b[128]; int t; if (fscanf(tf, "%127s %d", b, &t) != 2) return 2;
    for (int i = 0; i < NI; i++) if (b[i] == '1') val[i][p >> 6] |= 1ULL << (p & 63);
    if (t) target[p >> 6] |= 1ULL << (p & 63); }
  fclose(tf);
  { int rem = np & 63; if (rem) { uint64_t m = (1ULL << rem) - 1; target[np >> 6] &= m; } }
  NP_ = np;
  FILE *sf = fopen(argv[1], "r"); int n0, o0;
  if (fscanf(sf, "%d %d", &n0, &o0) != 2) return 3;
  if (n0 > G) G = n0;
  for (int j = 0; j < n0; j++) if (fscanf(sf, "%d %d %d", &op[j], &ga[j], &gb[j]) != 3) return 4;
  fclose(sf);
  for (int j = n0; j < G; j++) { op[j] = rnd() % 2; ga[j] = rnd() % (NI + j); gb[j] = rnd() % (NI + j); }
  outw = o0;
  eval_from(0);
  if (!correct()) { fprintf(stderr, "start circuit is wrong\n"); return 5; }
  int cur = active_size(), best = cur;
  printf("start %d (genome %d, slack %d)\n", cur, G, slack); fflush(stdout);
  time_t t0 = time(NULL); unsigned long long it = 0, acc = 0;
  while (difftime(time(NULL), t0) < secs) {
    for (int rep = 0; rep < 4096; rep++) {
      it++;
      int j, which = rnd() % 16;
      int oop, oa, ob, oout = outw;
      if (which == 0) { /* move the output */
        int nw = NI + (int)(rnd() % G); outw = nw;
        if (!correct()) { outw = oout; continue; }
        int s = active_size();
        if (s <= best + slack) { cur = s; acc++; } else { outw = oout; active_size(); }
        goto check;
      }
      /* prefer active nodes half the time */
      if (rnd() & 1) { do j = rnd() % G; while (!act[j]); } else j = rnd() % G;
      oop = op[j]; oa = ga[j]; ob = gb[j];
      int m = rnd() % 3;
      if (m == 0) op[j] = rnd() % 2;
      else if (m == 1) ga[j] = rnd() % (NI + j);
      else gb[j] = rnd() % (NI + j);
      if (op[j] == oop && ga[j] == oa && gb[j] == ob) continue;
      if (!act[j]) { eval_from(j); /* inactive: function unchanged */
        int s = active_size(); cur = s; acc++; goto check; }
      eval_from(j);
      if (correct()) {
        int s = active_size();
        if (s <= best + slack) { cur = s; acc++; goto check; }
      }
      op[j] = oop; ga[j] = oa; gb[j] = ob; eval_from(j); active_size();
      continue;
    check:
      if (cur < best) {
        best = cur; save(argv[7], best, seed);
        printf("best %d at %llu iterations, %.0f s\n", best, it, difftime(time(NULL), t0)); fflush(stdout);
      }
    }
  }
  printf("done best %d, %llu iterations, %llu accepted\n", best, it, acc);
  return 0;
}
