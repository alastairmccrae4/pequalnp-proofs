"""Shrink a circuit that represents the 32x32 table on the 1024 one-row/one-column inputs.
Each wire is a 1024-bit int (bit 32*u+v = value on input row u, column v).
Moves: replace a gate's function by an existing wire (0 new gates) or by op(a, b) / NOT a of
existing wires (1 new gate), then drop dead gates; keep the move if the gate count falls.
Gates are kept as a DAG of node ids and re-sorted topologically when written out."""
import sys, random, json
from table import A
from codes180 import CODES, OUT

NI = 64
FULL = (1 << 1024) - 1
TARGET = sum(A[u][v] << (32 * u + v) for u in range(32) for v in range(32))
IN = [0] * NI
for u in range(32):
    for v in range(32):
        IN[u] |= 1 << (32 * u + v)
        IN[32 + v] |= 1 << (32 * u + v)

class Circ:
    def __init__(self):
        self.op = {}; self.args = {}  # node id -> op ('and'|'or'|'not'), args tuple of node ids
        self.out = None; self.nid = NI
    def new(self, op, args):
        i = self.nid; self.nid += 1; self.op[i] = op; self.args[i] = tuple(args); return i
    def tables(self):
        T = {i: IN[i] for i in range(NI)}
        for i in self.topo():
            a = [T[x] for x in self.args[i]]
            T[i] = (a[0] & a[1]) if self.op[i] == 'and' else (a[0] | a[1]) if self.op[i] == 'or' else (FULL ^ a[0])
        return T
    def live(self):
        seen = set(); st = [self.out]
        while st:
            x = st.pop()
            if x in seen or x < NI: continue
            seen.add(x); st.extend(self.args[x])
        return seen
    def prune(self):
        L = self.live()
        for i in list(self.op):
            if i not in L: del self.op[i]; del self.args[i]
    def topo(self):
        order = []; state = {}
        for r in sorted(self.op):
            if r in state: continue
            st = [(r, 0)]
            while st:
                x, k = st.pop()
                if k == 0:
                    if x in state or x < NI: continue
                    state[x] = 1; st.append((x, 1)); st.extend((y, 0) for y in self.args[x] if y >= NI and y not in state)
                else:
                    order.append(x); state[x] = 2
        return order
    def size(self): return len(self.op)
    def copy(self):
        c = Circ(); c.op = dict(self.op); c.args = dict(self.args); c.out = self.out; c.nid = self.nid; return c

def from_codes(codes, out):
    c = Circ()
    for o, a, b in codes: c.new('and' if o == 0 else 'or', (a, b))
    c.out = out; return c

def fanout_cone(c, g):
    users = {}
    for i, a in c.args.items():
        for x in a: users.setdefault(x, []).append(i)
    seen = set([g]); st = [g]
    while st:
        x = st.pop()
        for y in users.get(x, []):
            if y not in seen: seen.add(y); st.append(y)
    return seen

def replace(c, g, newnode):
    for i, a in c.args.items():
        if g in a: c.args[i] = tuple(newnode if x == g else x for x in a)
    if c.out == g: c.out = newnode
    c.prune()

def improve(c, rnd):
    T = c.tables()
    gates = list(c.op); rnd.shuffle(gates)
    for g in gates:
        if g not in c.op: continue
        t = T[g]; cone = fanout_cone(c, g)
        cand = [w for w in T if w not in cone]
        # 0-gate: an existing wire already equals t
        for w in cand:
            if T[w] == t:
                d = c.copy(); replace(d, g, w)
                if d.size() < c.size(): return d
        sub = [w for w in cand if T[w] & ~t & FULL == 0]
        sup = [w for w in cand if t & ~T[w] & FULL == 0]
        tries = []
        comp = FULL ^ t
        for w in cand:
            if T[w] == comp: tries.append(('not', (w,)))
        su = {}
        for w in sub: su.setdefault(T[w], w)
        sl = list(su.items())
        for i in range(len(sl)):
            ti, wi = sl[i]
            need = t & ~ti
            for j in range(i + 1, len(sl)):
                if (ti | sl[j][0]) == t: tries.append(('or', (wi, sl[j][1])))
        sp = {}
        for w in sup: sp.setdefault(T[w], w)
        pl = list(sp.items())
        for i in range(len(pl)):
            for j in range(i + 1, len(pl)):
                if (pl[i][0] & pl[j][0]) == t: tries.append(('and', (pl[i][1], pl[j][1])))
        rnd.shuffle(tries)
        for op, args in tries[:200]:
            d = c.copy(); n = d.new(op, args); replace(d, g, n)
            if d.size() < c.size(): return d
    return None

def to_codes(c):
    order = c.topo(); idx = {i: i for i in range(NI)}
    for k, i in enumerate(order): idx[i] = NI + k
    out = []
    for i in order:
        a = [idx[x] for x in c.args[i]]
        if c.op[i] != 'not': a = sorted(a)
        out.append((c.op[i], a))
    return out, idx[c.out]

if __name__ == '__main__':
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    rnd = random.Random(seed)
    c = from_codes(CODES, OUT)
    assert c.tables()[c.out] == TARGET, 'start circuit wrong'
    print('start', c.size(), flush=True)
    best = c.size()
    while True:
        d = improve(c, rnd)
        if d is None: break
        c = d
        assert c.tables()[c.out] == TARGET
        print('size', c.size(), flush=True)
        if c.size() < best:
            best = c.size(); g, o = to_codes(c)
            json.dump({'gates': g, 'out': o}, open('best_%d_seed%d.json' % (best, seed), 'w'))
    print('local optimum', c.size(), flush=True)
