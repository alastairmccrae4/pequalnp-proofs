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

def solve(S):
    pool = IDPool(); cl = []
    V = lambda w, t: pool.id(("v", w, t))  # value of wire w on input t
    W = 9 + S
    # inputs fixed
    for t, x in enumerate(X):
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
        for t in range(len(X)):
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
        cl.append([V(w, t) for t in range(len(X))])
        cl.append([-V(w, t) for t in range(len(X))])
        # differs from every earlier wire
        for k in range(w):
            ds = []
            for t in range(len(X)):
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
    for t, x in enumerate(X):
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

for S in range(2, 12):
    g = solve(S)
    print("size", S, "SAT" if g else "UNSAT", flush=True)
    if g:
        print(json.dumps(g)); break
