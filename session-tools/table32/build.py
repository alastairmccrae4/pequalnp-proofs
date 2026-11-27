"""Cross state (32 masks over 64 leaves, paired) -> explicit circuit, verified on all 1024 inputs,
then polished by resubstitution and window resynthesis. Writes circ_<size>.json."""
import sys, json, random, itertools
from resub import Circ, TARGET, NI, improve, to_codes
import window

def build(st, rnd):
    c = Circ()
    node = {1 << i: i for i in range(64)}
    covers = [[1 << i for i in range(64) if (t >> i) & 1] for t in st]
    while True:
        cnt = {}
        for cv in covers:
            for a, b in itertools.combinations(cv, 2):
                k = (a, b) if a < b else (b, a); cnt[k] = cnt.get(k, 0) + 1
        if not cnt: break
        best = max(cnt.values()); pool = [k for k, v in cnt.items() if v == best]
        a, b = rnd.choice(pool) if rnd else min(pool)
        m = a | b
        if m not in node: node[m] = c.new('or', (node[a], node[b]))
        for cv in covers:
            if a in cv and b in cv: cv.remove(a); cv.remove(b); cv.append(m)
    terms = []
    for p in range(len(st) // 2):
        X, Y = node[st[2 * p]], node[st[2 * p + 1]]
        terms.append(c.new('and', (X, Y)))
    while len(terms) > 1:
        a, b = terms.pop(0), terms.pop(0); terms.append(c.new('or', (a, b)))
    c.out = terms[0]
    c.prune()
    return c

if __name__ == '__main__':
    st = json.load(open(sys.argv[1]))
    bestc = None
    for s in range(int(sys.argv[2]) if len(sys.argv) > 2 else 20):
        c = build(st, random.Random(s) if s else None)
        assert c.tables()[c.out] == TARGET, 'built circuit wrong'
        if bestc is None or c.size() < bestc.size(): bestc = c
    c = bestc; print('built', c.size(), flush=True)
    rnd = random.Random(0)
    while True:
        d = improve(c, rnd)
        if d is None: break
        c = d; print('resub', c.size(), flush=True)
    T = c.tables()
    for k in range(int(sys.argv[3]) if len(sys.argv) > 3 else 3000):
        d = window.try_window(c, T, rnd, 7)
        if d is not None:
            c = d; T = c.tables(); print('window', c.size(), flush=True)
    assert c.tables()[c.out] == TARGET
    g, o = to_codes(c)
    json.dump({'gates': g, 'out': o}, open('circ_%d.json' % c.size(), 'w'))
    print('final', c.size())
