"""SAT window resynthesis with don't-cares for the L-meta-20579 circuit.
Pick a connected window of gates; read the input patterns it actually sees on the 1024 promise
inputs; ask a SAT solver for a replacement with fewer gates that agrees on exactly those
patterns; splice it in. Repeat. Every accepted circuit is re-simulated on all 1024 inputs."""
import sys, random, json, itertools, time, glob
from pysat.formula import IDPool
from pysat.solvers import Cadical153
from resub import Circ, from_codes, TARGET, NI, FULL, fanout_cone
from codes180 import CODES, OUT

def synth(nin, pats, nout_vals, ngates, timeout_conf=20000):
    """pats: list of input tuples; nout_vals: list (per output) of list of values per pattern.
    Find ngates gates (and/or/not, fan-in 2) over nin inputs; each output picks any wire."""
    pool = IDPool(); cl = []
    P = len(pats); W = nin + ngates
    V = lambda w, p: pool.id(('v', w, p))
    for p, pat in enumerate(pats):
        for i in range(nin): cl.append([V(i, p)] if pat[i] else [-V(i, p)])
    def eo(l):
        cl.append(l); cl.extend([[-a, -b] for a, b in itertools.combinations(l, 2)])
    for j in range(ngates):
        w = nin + j
        oa, oo, on = [pool.id((o, j)) for o in ('and', 'or', 'not')]; eo([oa, oo, on])
        Aa = [pool.id(('a', j, k)) for k in range(w)]; Bb = [pool.id(('b', j, k)) for k in range(w)]
        eo(Aa); eo(Bb)
        for ka in range(w):
            for kb in range(ka + 1):
                cl.append([on, -Aa[ka], -Bb[kb]])  # and/or: a < b
        for k in range(w): cl.append([-on, -Aa[k], Bb[k]])
        for p in range(P):
            va, vb, v = pool.id(('va', j, p)), pool.id(('vb', j, p)), V(w, p)
            for k in range(w):
                cl += [[-Aa[k], -V(k, p), va], [-Aa[k], V(k, p), -va], [-Bb[k], -V(k, p), vb], [-Bb[k], V(k, p), -vb]]
            cl += [[-oa, -v, va], [-oa, -v, vb], [-oa, v, -va, -vb], [-oo, v, -va], [-oo, v, -vb], [-oo, -v, va, vb],
                   [-on, v, va], [-on, -v, -va]]
    for o, vals in enumerate(nout_vals):
        sel = [pool.id(('o', o, w)) for w in range(W)]; eo(sel)
        for w in range(W):
            for p in range(P):
                cl.append([-sel[w], V(w, p)] if vals[p] else [-sel[w], -V(w, p)])
    s = Cadical153(bootstrap_with=cl)
    s.conf_budget(timeout_conf)
    r = s.solve_limited()
    if not r: return None
    m = set(l for l in s.get_model() if l > 0)
    gates = []
    for j in range(ngates):
        w = nin + j
        op = [o for o in ('and', 'or', 'not') if pool.id((o, j)) in m][0]
        a = [k for k in range(w) if pool.id(('a', j, k)) in m][0]
        b = [k for k in range(w) if pool.id(('b', j, k)) in m][0]
        gates.append((op, (a,) if op == 'not' else (a, b)))
    outs = [[w for w in range(W) if pool.id(('o', o, w)) in m][0] for o in range(len(nout_vals))]
    return gates, outs

def users_map(c):
    u = {}
    for i, a in c.args.items():
        for x in a: u.setdefault(x, set()).add(i)
    return u

def try_window(c, T, rnd, maxw):
    gates = list(c.op)
    g = rnd.choice(gates)
    U = users_map(c)
    win = {g}; frontier = [g]
    size = rnd.randint(3, maxw)
    # grow mostly backwards (fanins), sometimes forwards
    while len(win) < size:
        cands = set()
        for x in win:
            cands |= {y for y in c.args[x] if y >= NI and y not in win}
            if rnd.random() < 0.3: cands |= {y for y in U.get(x, ()) if y not in win}
        if not cands: break
        win.add(rnd.choice(sorted(cands)))
    # window must be convex: no path out of the window and back in
    outside_users = set()
    for x in win:
        for y in U.get(x, ()):
            if y not in win: outside_users.add(y)
    cone = set()
    for y in outside_users: cone |= fanout_cone(c, y)
    if cone & win: return None
    ins = sorted({y for x in win for y in c.args[x] if y not in win})
    outs = sorted(x for x in win if (U.get(x, set()) - win) or x == c.out)
    if len(ins) > 10: return None
    # patterns seen on the promise inputs
    pat_to_out = {}
    for pt in range(1024):
        key = tuple((T[i] >> pt) & 1 for i in ins)
        val = tuple((T[o] >> pt) & 1 for o in outs)
        pat_to_out.setdefault(key, val)
    pats = list(pat_to_out)
    vals = [[pat_to_out[p][k] for p in pats] for k in range(len(outs))]
    res = synth(len(ins), pats, vals, len(win) - 1)
    if res is None: return None
    sg, so = res
    d = c.copy()
    local = {i: ins[i] for i in range(len(ins))}
    for j, (op, a) in enumerate(sg):
        local[len(ins) + j] = d.new(op, tuple(local[x] for x in a))
    repl = {outs[k]: local[so[k]] for k in range(len(outs))}
    for i in list(d.args):
        d.args[i] = tuple(repl.get(x, x) for x in d.args[i])
    d.out = repl.get(d.out, d.out)
    d.prune()
    # cycles are impossible (window was convex), but check anyway via topo + simulation
    if d.size() >= c.size(): return None
    if d.tables()[d.out] != TARGET: return None
    return d

if __name__ == '__main__':
    seed = int(sys.argv[1]); maxw = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    rnd = random.Random(seed)
    start = sys.argv[3] if len(sys.argv) > 3 else None
    if start:
        J = json.load(open(start)); c = Circ()
        for op, a in J['gates']: c.new(op, tuple(a))
        c.out = J['out']
    else:
        c = from_codes(CODES, OUT)
    T = c.tables(); assert T[c.out] == TARGET
    print('start', c.size(), flush=True)
    t0 = time.time(); tries = 0
    from resub import to_codes
    while True:
        tries += 1
        d = try_window(c, T, rnd, maxw)
        if d is not None:
            c = d; T = c.tables()
            g, o = to_codes(c)
            json.dump({'gates': g, 'out': o}, open('win_%d_s%d.json' % (c.size(), seed), 'w'))
            print('size', c.size(), 'after', tries, 'windows', round(time.time() - t0), 's', flush=True)
        if tries % 500 == 0: print('tries', tries, 'size', c.size(), round(time.time() - t0), 's', flush=True)
