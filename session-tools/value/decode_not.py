"""Decode a CaDiCaL model of gentab.py/gennot.py (LinkN enc2) into a circuit, drop padding gates,
and check it on all 2^n inputs with the Lean semantics (AND/OR over listed wires, NOT of the
first wire, a missing wire reads false).  usage: decode_not.py n s TABLE model.out out.json"""
import sys, json
n, s, TABLE = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
R = 1 << n; A = R + n + s + 2
val = set()
for line in open(sys.argv[4]):
    if line.startswith('v'):
        val |= {int(x) for x in line.split()[1:] if int(x) > 0}
def T(kd, j, a): return ((kd * (s + 1) + j) * A + a + 1) in val
raw = []
for j in range(s):
    op = [t for t in range(4) if T(0, j, t)]
    s1 = [k for k in range(n + j + 1) if T(1, j, k)]
    s2 = [k for k in range(n + j + 1) if T(2, j, k)]
    pad = T(7, j, 0)
    raw.append((op[0], s1[0], s2[0], pad))
so = [k for k in range(n + s + 1) if T(6, 0, k)][0]
# drop padding gates (they come first and are never read); renumber wires
keep = [j for j in range(s) if not raw[j][3]]
newidx = {i: i for i in range(n)}
for k, j in enumerate(keep): newidx[n + j] = n + k
gates = []
for j in keep:
    op, a, b, _ = raw[j]
    assert op in (0, 1, 3), ('unexpected op', op)
    a2, b2 = newidx[a], newidx[b]
    gates.append(['and', [a2, b2]] if op == 0 else ['or', [a2, b2]] if op == 1 else ['not', [a2]])
out = newidx[so]
def ev(r):
    w = [(r >> i) & 1 for i in range(n)]
    for op, ins in gates:
        v = [w[i] if i < len(w) else 0 for i in ins]
        w.append((v[0] & v[1]) if op == 'and' else (v[0] | v[1]) if op == 'or' else 1 - v[0])
    return w[out] if out < len(w) else 0
ok = all(ev(r) == (TABLE >> r) & 1 for r in range(R))
print('gates', len(gates), 'out', out, 'correct on all', R, 'inputs:', ok)
for g in gates: print(' ', g)
assert ok
json.dump({'gates': gates, 'out': out}, open(sys.argv[5], 'w'))
