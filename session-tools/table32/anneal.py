"""Simulated annealing over the 16 cross pairs (X_i, Y_i) of the 180-gate circuit.
X = rows R1 + cols C1, Y = rows R2 + cols C2; the AND covers R1xC2, R2xC1, (R1&R2) x all cols,
all rows x (C1&C2). Valid state: every pair covers only ones, and all pairs together cover every one.
Cost = greedy OR-ensemble gates for the 32 cross sets + 16 ANDs + 15 ORs."""
import sys, random, itertools, json, math, time
from table import A
from crosses import CROSS

ONES = {(u, v) for u in range(32) for v in range(32) if A[u][v]}
ROWS = (1 << 32) - 1

def split(m): return m & ROWS, m >> 32
def cells(X, Y):
    R1, C1 = split(X); R2, C2 = split(Y)
    out = set()
    for u in range(32):
        if (R1 >> u) & 1:
            if (R2 >> u) & 1: out |= {(u, v) for v in range(32)}
            out |= {(u, v) for v in range(32) if (C2 >> v) & 1}
        if (R2 >> u) & 1: out |= {(u, v) for v in range(32) if (C1 >> v) & 1}
    CC = C1 & C2
    if CC: out |= {(u, v) for u in range(32) for v in range(32) if (CC >> v) & 1}
    return out

def paar(targets, rnd=None):
    covers = [[1 << i for i in range(64) if (t >> i) & 1] for t in targets if t]
    n = 0
    while True:
        cnt = {}
        for c in covers:
            for a, b in itertools.combinations(c, 2):
                k = (a, b) if a < b else (b, a); cnt[k] = cnt.get(k, 0) + 1
        if not cnt: break
        best = max(cnt.values())
        pool = [k for k, v in cnt.items() if v == best]
        a, b = (rnd.choice(pool) if rnd else min(pool))
        m = a | b; n += 1
        for c in covers:
            if a in c and b in c: c.remove(a); c.remove(b); c.append(m)
    # a target with one leaf costs nothing; an empty target would be a missing AND input
    return n

def total(st, rnd=None):
    return paar(st, rnd) + 31

seed = int(sys.argv[1]); steps = int(sys.argv[2]); T0 = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
rnd = random.Random(seed)
st = list(CROSS)
cov = {}
pc = [cells(st[2 * i], st[2 * i + 1]) for i in range(16)]
for s in pc:
    for x in s: cov[x] = cov.get(x, 0) + 1
assert set(cov) == ONES
cur = total(st); best = cur
print('start', cur, flush=True)
t0 = time.time()
for step in range(steps):
    T = T0 * (1 - step / steps) + 0.05
    i = rnd.randrange(32); p = i // 2
    leaf = rnd.randrange(64)
    new = st[i] ^ (1 << leaf)
    if new == 0: continue
    X, Y = (new, st[2 * p + 1]) if i % 2 == 0 else (st[2 * p], new)
    nc = cells(X, Y)
    if not nc <= ONES: continue
    # coverage after the change
    lost = pc[p] - nc
    if any(cov[x] == 1 for x in lost): continue
    old = st[i]; st[i] = new
    c2 = total(st)
    if c2 <= cur or rnd.random() < math.exp((cur - c2) / T):
        for x in lost: cov[x] -= 1
        for x in nc - pc[p]: cov[x] = cov.get(x, 0) + 1
        pc[p] = nc; cur = c2
        if cur < best:
            best = cur
            json.dump(st, open('cross_best_%d_s%d.json' % (best, seed), 'w'))
            print('best', best, 'step', step, round(time.time() - t0), 's', flush=True)
    else:
        st[i] = old
    if step % 2000 == 0: print('step', step, 'cur', cur, 'best', best, round(time.time() - t0), 's', flush=True)
print('done best', best)
