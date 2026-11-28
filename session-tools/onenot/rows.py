"""Row data for the one-NOT engine (L_meta_52074 family), from an edge list on 8 vertices."""
import re
def build(E):
    f=lambda r:int(any((r>>a)&1 and (r>>c)&1 for a,c in E))
    ind=[r for r in range(256) if not f(r)]
    mis=[r for r in ind if all(f(r|1<<v) for v in range(8) if not r>>v&1)]
    edges=sorted(sum(1<<x for x in e) for e in E)
    lows=[b for b in range(256)]; highs=[0]*256
    AA=0; HX=0; HY=0
    segX=[]; segY=[]
    pos=255
    def add(lo,hi):
        nonlocal AA
        lows.append(lo); highs.append(hi); AA|=1<<(len(lows)-1)
    def marker():
        lows.append(0); highs.append(0); return len(lows)-1
    # X segments: true t with some false t-v
    X=[t for t in range(256) if f(t) and any(t>>v&1 and not f(t&~(1<<v)) for v in range(8))]
    for t in X:
        hs={t&~(1<<v) for v in range(8) if t>>v&1 and not f(t&~(1<<v))}
        if t in edges: hs|={0}|set(mis)
        s=pos
        for h in sorted(hs): add(t,h)
        pos=marker(); HX|=1<<pos; segX.append((s,pos))
    for y in ind:
        ls={y|1<<v for v in range(8) if not y>>v&1 and f(y|1<<v)}
        if y in mis or y==0: ls|=set(edges)
        s=pos
        for l in sorted(ls): add(l,y)
        pos=marker(); HY|=1<<pos; segY.append((s,pos))
    NN=len(lows)
    rawP=[sum(((lows[b]>>i)&1)<<b for b in range(NN))|sum(((highs[b]>>i)&1)<<(b+NN) for b in range(NN)) for i in range(8)]
    TG=sum(f(lows[b])<<b for b in range(NN))|sum(f(highs[b])<<(b+NN) for b in range(NN))
    return dict(NN=NN,AA=AA,HX=HX,HY=HY,segsX=segX,segsY=segY,rawP=rawP,TG=TG)
def parse(src):
    nat=lambda n:int(re.search(r'^def %s : (?:Nat|ℕ) := (0x[0-9a-f]+|\d+)'%n,src,re.M).group(1),0)
    lst=lambda n:[int(x,0) for x in re.search(r'^def %s : List ℕ := \[(.*?)\]'%n,src,re.M).group(1).split(',')]
    prs=lambda n:[tuple(map(int,p)) for p in re.findall(r'\((\d+), (\d+)\)',re.search(r'^def %s : List \(ℕ × ℕ\) := \[(.*?)\]$'%n,src,re.M).group(1))]
    E=[tuple(map(int,p)) for p in re.findall(r'x (\d) && x (\d)',re.search(r'^def f .*$',src,re.M).group(0))]
    return E,dict(NN=nat('NN'),AA=nat('AA'),HX=nat('HX'),HY=nat('HY'),segsX=prs('segsX'),segsY=prs('segsY'),rawP=lst('rawP'),TG=nat('TG'))
if __name__=='__main__':
    import sys
    D='/home/user/pequalnp-proofs/lean/PEqualNP/Outside/'
    for n in sys.argv[1:]:
        E,d=parse(open(D+'L_meta_%s.lean'%n).read()); g=build(E)
        bad=[k for k in d if d[k]!=g[k]]
        print(n,'edges',len(E),'NN',d['NN'],g['NN'],'mismatch:',bad)
