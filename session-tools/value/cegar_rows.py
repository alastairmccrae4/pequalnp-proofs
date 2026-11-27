"""Find a small row set on which no circuit of s gates (enc2 of LinkN) matches the table."""
import os, subprocess, sys, random
from pysat.formula import CNF
from pysat.solvers import Cadical153
n, s, TABLE = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
R = 1 << n; A = R + n + s + 2
f = lambda r: (TABLE >> r) & 1
T = [r for r in range(R) if f(r)]; N = [r for r in range(R) if not f(r)]
mint = [r for r in T if not any(q != r and q & r == q for q in T)]
maxf = [r for r in N if not any(q != r and q & r == r for q in N)]
rows = sorted(set(mint + maxf))
rnd = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 0)
def circuit(m):
    val = set(x for x in m if x > 0)
    t = lambda kd, j, a: ((kd * (s + 1) + j) * A + a + 1) in val
    g = []
    for j in range(s):
        op = [k for k in range(4) if t(0, j, k)][0]
        a = [k for k in range(n + j + 1) if t(1, j, k)][0]; b = [k for k in range(n + j + 1) if t(2, j, k)][0]
        g.append((op, a, b))
    so = [k for k in range(n + s + 1) if t(6, 0, k)][0]
    return g, so
def ev(g, so, r):
    w = [(r >> i) & 1 for i in range(n)]
    for op, a, b in g:
        x = w[a] if a < len(w) else 0; y = w[b] if b < len(w) else 0
        w.append(x & y if op == 0 else x | y if op == 1 else 1 if op == 2 else 1 - x)
    return w[so] if so < len(w) else 0
while True:
    env = dict(os.environ, ROWS=','.join(map(str, rows)))
    subprocess.run(['python3', '-I', 'gentab.py', str(n), str(s), str(TABLE), 'cg.cnf'], env=env, check=True, capture_output=True)
    sol = Cadical153(bootstrap_with=CNF(from_file='cg.cnf').clauses)
    if not sol.solve():
        print('UNSAT with', len(rows), 'rows:', ','.join(map(str, rows))); break
    g, so = circuit(sol.get_model())
    bad = [r for r in range(R) if ev(g, so, r) != f(r)]
    assert bad, 'found a real circuit of size s: the value is lower!'
    rows = sorted(set(rows + [rnd.choice(bad)]))
    print('SAT on', len(rows) - 1, 'rows; wrong on', len(bad), '-> add a row', flush=True)
