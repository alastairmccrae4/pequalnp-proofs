"""Penalty annealing with optional NOT on one side of each pair.
Term p = AND(X_p or NOT X_p, Y_p), X, Y crosses (row set + column set) built by a shared OR ensemble.
On a one-row/one-column input (u,v): cross(u,v) = u in R or v in C; NOT cross = u not in R and v not in C.
cost = ensemble ORs + #pairs ANDs + (#pairs - 1) ORs + #NOTs + lam * (zeros covered + ones missed).
Only states with no error are saved."""
import sys, random, itertools, json, math, time
from table import A
from crosses import CROSS

ONE = 0
for u in range(32):
    for v in range(32):
        if A[u][v]: ONE |= 1 << (32 * u + v)
FULL = (1 << 1024) - 1
ROWW = [0] * 32; COLW = [0] * 32
for u in range(32):
    for v in range(32):
        ROWW[u] |= 1 << (32 * u + v); COLW[v] |= 1 << (32 * u + v)
def crosstab(m):
    t = 0
    for i in range(64):
        if (m >> i) & 1: t |= ROWW[i] if i < 32 else COLW[i - 32]
    return t

def paar(targets):
    covers = [[1 << i for i in range(64) if (t >> i) & 1] for t in targets if t]
    n = 0
    while True:
        cnt = {}
        for c in covers:
            for a, b in itertools.combinations(c, 2):
                k = (a, b) if a < b else (b, a); cnt[k] = cnt.get(k, 0) + 1
        if not cnt: break
        best = max(cnt.values()); a, b = min(k for k, v in cnt.items() if v == best)
        m = a | b; n += 1
        for c in covers:
            if a in c and b in c: c.remove(a); c.remove(b); c.append(m)
    return n

seed = int(sys.argv[1]); steps = int(sys.argv[2]); T0 = float(sys.argv[3]); lam = float(sys.argv[4])
rnd = random.Random(seed)
st = list(CROSS); neg = [0] * 16
if len(sys.argv) > 5: st = json.load(open(sys.argv[5]))
P = len(st) // 2
tabs = [crosstab(m) for m in st]
def term(p):
    X = tabs[2 * p]; X = (FULL ^ X) if neg[p] else X
    return X & tabs[2 * p + 1]
terms = [term(p) for p in range(P)]
def err_of(terms):
    u = 0
    for t in terms: u |= t
    return bin(u ^ ONE).count('1')
ens = paar(st)
def cost(ens, err): return ens + P + (P - 1) + sum(neg) + lam * err
err = err_of(terms); cur = cost(ens, err); best = 10 ** 9
t0 = time.time()
for step in range(steps):
    T = T0 * (1 - step / steps) + 0.05
    r = rnd.random()
    if r < 0.03:
        p = rnd.randrange(P); neg[p] ^= 1; old = terms[p]; terms[p] = term(p)
        e2 = err_of(terms); c2 = cost(ens, e2)
        if c2 <= cur or rnd.random() < math.exp((cur - c2) / T): err, cur = e2, c2
        else: neg[p] ^= 1; terms[p] = old
    else:
        i = rnd.randrange(2 * P); p = i // 2; leaf = rnd.randrange(64)
        new = st[i] ^ (1 << leaf)
        if new == 0: continue
        old, oldt, oldterm = st[i], tabs[i], terms[p]
        st[i] = new; tabs[i] = crosstab(new); terms[p] = term(p)
        e2 = err_of(terms)
        # cheap reject before the ensemble recount
        if lam * (e2 - err) > 6 * T + 3:
            st[i], tabs[i], terms[p] = old, oldt, oldterm; continue
        en2 = paar(st); c2 = cost(en2, e2)
        if c2 <= cur or rnd.random() < math.exp((cur - c2) / T): ens, err, cur = en2, e2, c2
        else: st[i], tabs[i], terms[p] = old, oldt, oldterm
    if err == 0 and cur < best:
        best = cur
        json.dump({'st': st, 'neg': neg}, open('n_best_%d_s%d.json' % (int(best), seed), 'w'))
        print('best', int(best), 'nots', sum(neg), 'step', step, round(time.time() - t0), 's', flush=True)
    if step % 5000 == 0: print('step', step, 'cur', round(cur, 1), 'err', err, 'best', best, 'nots', sum(neg), round(time.time() - t0), 's', flush=True)
