"""acover3 output -> explicit circuit (cgp text format), verified on all 1024 inputs.
usage: build3.py a3_<cost>_s<seed>.txt out.txt"""
import sys, itertools
sys.path.insert(0, '/tmp/claude-0/-home-user/33a98b4a-5db7-52d5-b75d-7016164f237c/scratchpad/u20579')
from resub import Circ, TARGET, NI
lines = open(sys.argv[1]).read().split('\n')
NT = int(lines[0]); terms = []
for l in lines[1:1 + NT]:
    xs = list(map(int, l.split())); k = xs[0]
    terms.append([(xs[1 + 2 * i], xs[2 + 2 * i]) for i in range(k)])
c = Circ(); node = {1 << i: i for i in range(64)}
targets = sorted({m for t in terms for _, m in t if bin(m).count('1') >= 2})
covers = [[1 << i for i in range(64) if (t >> i) & 1] for t in targets]
while True:
    cnt = {}
    for cv in covers:
        for a, b in itertools.combinations(cv, 2):
            k = (a, b) if a < b else (b, a); cnt[k] = cnt.get(k, 0) + 1
    if not cnt: break
    best = max(cnt.values()); a, b = min(k for k, v in cnt.items() if v == best)
    m = a | b
    if m not in node: node[m] = c.new('or', (node[a], node[b]))
    for cv in covers:
        if a in cv and b in cv: cv.remove(a); cv.remove(b); cv.append(m)
negn = {}
outs = []
for t in terms:
    ws = []
    for ng, m in t:
        w = node[m]
        if ng:
            if m not in negn: negn[m] = c.new('not', (w,))
            w = negn[m]
        ws.append(w)
    acc = ws[0]
    for w in ws[1:]: acc = c.new('and', (acc, w))
    outs.append(acc)
while len(outs) > 1:
    a, b = outs.pop(0), outs.pop(0); outs.append(c.new('or', (a, b)))
c.out = outs[0]; c.prune()
assert c.tables()[c.out] == TARGET, 'built circuit is wrong'
order = c.topo(); idx = {i: i for i in range(NI)}
for k, i in enumerate(order): idx[i] = NI + k
with open(sys.argv[2], 'w') as f:
    f.write('%d %d\n' % (len(order), idx[c.out]))
    for i in order:
        a = [idx[x] for x in c.args[i]]
        o = {'and': 0, 'or': 1, 'not': 2}[c.op[i]]
        if o == 2: f.write('2 %d %d\n' % (a[0], a[0]))
        else: f.write('%d %d %d\n' % (o, min(a), max(a)))
print('built', len(order), 'gates, verified on all 1024 inputs ->', sys.argv[2])
