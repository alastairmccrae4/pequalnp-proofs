"""SAT search for unit L-meta-27708: a normal-form fan-in-2 circuit with <= 11 gates
computing 3x3 perfect matching, whose first gates are OR(0,4) then OR(0,8)."""
import itertools, sys, json
from pysat.formula import IDPool
from pysat.solvers import Cadical153

N = 9
X = list(itertools.product([0, 1], repeat=N))  # x[i] = bit i
X = [tuple(t[::-1][i] for i in range(N)) for t in X]
X = [tuple((m >> i) & 1 for i in range(N)) for m in range(1 << N)]

def f(x):
    return int((x[0] and x[4] and x[8]) or (x[0] and x[5] and x[7]) or (x[1] and x[3] and x[8])
               or (x[1] and x[5] and x[6]) or (x[2] and x[3] and x[7]) or (x[2] and x[4] and x[6]))

FIXED = [("or", 0, 4), ("or", 0, 8)]

def solve(S, ROWS):
    pool = IDPool(); cl = []
    V = lambda w, t: pool.id(("v", w, t))  # value of wire w on input t
    W = 9 + S
    # inputs fixed
    for t in ROWS:
        x = X[t]
        for i in range(N):
            cl.append([V(i, t)] if x[i] else [-V(i, t)])
    def exactly_one(lits):
        cl.append(lits)
        for a, b in itertools.combinations(lits, 2): cl.append([-a, -b])
    for j in range(S):
        w = 9 + j
        op_and, op_or, op_not = pool.id(("and", j)), pool.id(("or", j)), pool.id(("not", j))
        exactly_one([op_and, op_or, op_not])
        A = [pool.id(("a", j, k)) for k in range(w)]
        B = [pool.id(("b", j, k)) for k in range(w)]
        exactly_one(A)
        # b is one-hot when op is and/or; with not, force b unused (b := a choice irrelevant; pin b to 0 index? use free)
        exactly_one(B)
        for ka in range(w):
            for kb in range(w):
                if kb <= ka:
                    cl.append([op_not, -A[ka], -B[kb]])  # and/or need a < b
        # not: symmetry-break b = 0... just require b = a for not
        for k in range(w):
            cl.append([-op_not, -A[k], B[k]])
        if j < len(FIXED):
            o, a, b = FIXED[j]
            cl.append([op_or]); cl.append([A[a]]); cl.append([B[b]])
        for t in ROWS:
            va, vb, v = pool.id(("va", j, t)), pool.id(("vb", j, t)), V(w, t)
            for k in range(w):
                cl.append([-A[k], -V(k, t), va]); cl.append([-A[k], V(k, t), -va])
                cl.append([-B[k], -V(k, t), vb]); cl.append([-B[k], V(k, t), -vb])
            # and
            cl += [[-op_and, -v, va], [-op_and, -v, vb], [-op_and, v, -va, -vb]]
            # or
            cl += [[-op_or, v, -va], [-op_or, v, -vb], [-op_or, -v, va, vb]]
            # not
            cl += [[-op_not, v, va], [-op_not, -v, -va]]
        # nonconstant
        cl.append([V(w, t) for t in ROWS])
        cl.append([-V(w, t) for t in ROWS])
        # differs from every earlier wire
        for k in range(w):
            ds = []
            for t in ROWS:
                d = pool.id(("d", j, k, t)); ds.append(d)
                cl.append([-d, V(w, t), V(k, t)]); cl.append([-d, -V(w, t), -V(k, t)])
            cl.append(ds)
        # used later (all but last)
        if j < S - 1:
            uses = []
            for jj in range(j + 1, S):
                uses.append(pool.id(("a", jj, w)))
                u = pool.id(("ub", jj, w))  # b used only for and/or
                cl.append([-u, pool.id(("b", jj, w))]); cl.append([-u, -pool.id(("not", jj))])
                uses.append(u)
            cl.append(uses)
    # symmetry breaking: if gate j+1 (j >= 2) does not read wire 9+j, then (a,b) of gate j+1 >= (a,b) of gate j
    for j in range(2, S - 1):
        w0, w1 = 9 + j, 10 + j
        r = pool.id(("reads", j))  # gate j+1 reads wire 9+j
        cl.append([-r, pool.id(("a", j + 1, w0)), pool.id(("b", j + 1, w0))])
        cl.append([r, -pool.id(("a", j + 1, w0))]); cl.append([r, -pool.id(("b", j + 1, w0))])
        for p in range(w0):
            for q in range(p):
                cl.append([r, -pool.id(("a", j, p)), -pool.id(("a", j + 1, q))])
            for bp in range(w0):
                for bq in range(bp):
                    cl.append([r, -pool.id(("a", j, p)), -pool.id(("a", j + 1, p)), -pool.id(("b", j, bp)), -pool.id(("b", j + 1, bq))])
    for t in ROWS:
        x = X[t]
        cl.append([V(W - 1, t)] if f(x) else [-V(W - 1, t)])
    s = Cadical153(bootstrap_with=cl)
    if not s.solve(): return None
    m = set(l for l in s.get_model() if l > 0)
    gates = []
    for j in range(S):
        w = 9 + j
        op = [o for o in ("and", "or", "not") if pool.id((o, j)) in m][0]
        a = [k for k in range(w) if pool.id(("a", j, k)) in m][0]
        b = [k for k in range(w) if pool.id(("b", j, k)) in m][0]
        gates.append((op, [a] if op == "not" else [a, b]))
    return gates


def run(g):
    w = [list(x) for x in X]
    for t in range(len(X)):
        for op, ins in g:
            a = w[t][ins[0]]; b = w[t][ins[-1]]
            w[t].append(a & b if op == "and" else a | b if op == "or" else 1 - a)
    return w
import random, time
import os; random.seed(int(os.environ.get("SEED", "1")))
for S in [int(a) for a in sys.argv[1:]]:
    rows = sorted(set([0, 511] + [t for t in range(512) if f(X[t])][:20] + random.sample(range(512), 40)))
    it = 0; t0 = time.time()
    while True:
        it += 1
        g = solve(S, rows)
        if g is None:
            print("size", S, "UNSAT (on", len(rows), "rows, so UNSAT overall)", round(time.time()-t0), "s", flush=True); break
        w = run(g)
        bad = [t for t in range(512) if w[t][-1] != f(X[t])]
        if not bad:
            print("size", S, "SAT", json.dumps(g), flush=True); break
        rows = sorted(set(rows + random.sample(bad, min(8, len(bad)))))
        print("size", S, "iter", it, "rows", len(rows), "wrong on", len(bad), round(time.time()-t0), "s", flush=True)
