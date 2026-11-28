"""Quick screen for a one-NOT unit: edges -> depth-3 (OR of ANDs of ORs) upper bound via biclique covers."""
import itertools,sys,re
def parse_edges(s):
    v=list(map(int,re.findall(r'\d+',s))); return [(v[2*i],v[2*i+1]) for i in range(len(v)//2)]
def orcost(sets):
    # exact minimum number of 2-input ORs to build all sets (small: BFS over unions is too big; use greedy + local tries)
    sets=sorted({s for s in sets if bin(s).count('1')>=2},key=lambda s:bin(s).count('1'))
    best=10**9
    import random
    for trial in range(60):
        rnd=random.Random(trial); have={1<<i for i in range(8)}; cost=0
        for s in sets:
            # build s from the largest available pieces inside s
            while s not in have:
                parts=[h for h in have if h&s==h and h!=s]
                rnd.shuffle(parts); parts.sort(key=lambda h:-bin(h).count('1'))
                a=parts[0]; rest=[h for h in parts if h&~a]
                b=max(rest,key=lambda h:bin(h&~a).count('1')+rnd.random()*0.5)
                have.add(a|b); cost+=1
        best=min(best,cost)
    return best
def screen(E):
    idx={frozenset(e):i for i,e in enumerate(E)}; adj=[0]*8
    for a,b in E: adj[a]|=1<<b; adj[b]|=1<<a
    def emask(A,B): return sum(1<<idx[frozenset((a,b))] for a in range(8) if A>>a&1 for b in range(8) if B>>b&1)
    bics=[]
    for A in range(1,256):
        B=255
        for v in range(8):
            if A>>v&1: B&=adj[v]
        if not B or A&B or A>B: continue
        bics.append((A,B,emask(A,B)))
    # also all sub-bicliques with one side shrunk (they can share ORs better)
    allb=set()
    for A,B,m in bics:
        for sub in range(1,256):
            if sub&B==sub: allb.add((A,sub,emask(A,sub)))
    allb=list(allb); full=(1<<len(E))-1
    best=(99,None)
    big=sorted(allb,key=lambda x:-bin(x[2]).count('1'))[:120]
    for k in (2,3,4):
        for combo in itertools.combinations(big,k):
            u=0
            for c in combo: u|=c[2]
            if u!=full: continue
            c=orcost([x for A,B,_ in combo for x in (A,B)])+k+(k-1)
            if c<best[0]: best=(c,combo)
        if best[0]<99 and k>=3: break
    return best
if __name__=='__main__':
    E=parse_edges(sys.argv[1]); b,combo=screen(E)
    S=lambda x:'{'+','.join(str(i) for i in range(8) if x>>i&1)+'}'
    print('edges',len(E),'depth-3 upper bound',b,[(S(A),S(B)) for A,B,_ in combo] if combo else None)
