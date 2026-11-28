import json,sys,random
M=json.load(open('mine.json')); E=[tuple(e) for e in M['E']]
f=lambda r:int(any((r>>a)&1 and (r>>c)&1 for a,c in E))
def build(combo,seed):
    rnd=random.Random(seed); g=[]; node={1<<i:i for i in range(8)}
    def new(op,a,b): g.append((op,[a,b])); return 8+len(g)-1
    sets=sorted({x for A,B in combo for x in (A,B) if bin(x).count('1')>=2},key=lambda s:bin(s).count('1'))
    for s in sets:
        while s not in node:
            parts=[h for h in node if h&s==h and h!=s]; rnd.shuffle(parts); parts.sort(key=lambda h:-bin(h).count('1'))
            a=parts[0]; b=max([h for h in parts if h&~a],key=lambda h:bin(h&~a).count('1')+rnd.random()*0.5)
            node[a|b]=new('or',node[a],node[b])
    terms=[new('and',node[A],node[B]) for A,B in combo]
    w=terms[0]
    for t in terms[1:]: w=new('or',w,t)
    return g,w
def ok(g,out):
    for r in range(256):
        w=[(r>>i)&1 for i in range(8)]
        for op,(a,b) in g: w.append(w[a]&w[b] if op=='and' else w[a]|w[b])
        if w[out]!=f(r): return False
    return True
P=lambda s:sum(1<<int(x) for x in s.split(','))
combo=[(P(a),P(b)) for a,b in json.loads(sys.argv[1])]
best=None
for sd in range(200):
    g,w=build(combo,sd)
    if ok(g,w) and (best is None or len(g)<len(best[0])): best=(g,w)
print(len(best[0]),'gates, correct'); json.dump({'CC':best[0],'out':best[1]},open(sys.argv[2],'w'))
