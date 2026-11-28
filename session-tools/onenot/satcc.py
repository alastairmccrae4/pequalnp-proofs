import json,sys,time,itertools
from pysat.formula import IDPool
from pysat.solvers import Cadical153
import mmin
M=json.load(open('mine.json')); E=M['E']
Z=int(sys.argv[2]) if len(sys.argv)>2 else 0
Es=[e for e in E if not ((Z>>e[0])&1 or (Z>>e[1])&1)]
f=lambda r:int(any((r>>a)&1 and (r>>c)&1 for a,c in Es))
T=[r for r in range(256) if f(r) and r&Z==0]; F=[r for r in range(256) if not f(r) and r&Z==0]
mint=[r for r in T if not any(q!=r and q&r==q for q in T)]
maxf=[r for r in F if not any(q!=r and q&r==r and q&Z==0 for q in F)]
rows=sorted(set(mint+maxf)); tt=[f(r) for r in range(256)]
S=int(sys.argv[1]); t0=time.time()
# reuse mmin.solve but get a model: copy of encoding
pool=IDPool(); cl=[]; V=lambda w,t:pool.id(('v',w,t))
def eo(l): cl.append(l); cl.extend([[-a,-b] for a,b in itertools.combinations(l,2)])
n=8
for t,r in enumerate(rows):
    for i in range(n): cl.append([V(i,t)] if (r>>i)&1 else [-V(i,t)])
for j in range(S):
    w=n+j; oa,oo=pool.id(('A',j)),pool.id(('O',j)); eo([oa,oo])
    Aa=[pool.id(('a',j,k)) for k in range(w)]; Bb=[pool.id(('b',j,k)) for k in range(w)]; eo(Aa); eo(Bb)
    for ka in range(w):
        for kb in range(ka+1): cl.append([-Aa[ka],-Bb[kb]])
    for t in range(len(rows)):
        va,vb,v=pool.id(('va',j,t)),pool.id(('vb',j,t)),V(w,t)
        for k in range(w): cl+=[[-Aa[k],-V(k,t),va],[-Aa[k],V(k,t),-va],[-Bb[k],-V(k,t),vb],[-Bb[k],V(k,t),-vb]]
        cl+=[[-oa,-v,va],[-oa,-v,vb],[-oa,v,-va,-vb],[-oo,v,-va],[-oo,v,-vb],[-oo,-v,va,vb]]
# every gate but the last is read by a later gate
for j in range(S-1):
    w=n+j; cl.append([pool.id(('a',jj,w)) for jj in range(j+1,S)]+[pool.id(('b',jj,w)) for jj in range(j+1,S)])
for t,r in enumerate(rows): cl.append([V(n+S-1,t)] if tt[r] else [-V(n+S-1,t)])
sol=Cadical153(bootstrap_with=cl)
ok=sol.solve()
print('Z',Z,'S',S,'rows',len(rows),'SAT' if ok else 'UNSAT','%.0fs'%(time.time()-t0),flush=True)
if ok:
    m=set(x for x in sol.get_model() if x>0); g=[]
    for j in range(S):
        op='and' if pool.id(('A',j)) in m else 'or'
        a=[k for k in range(n+j) if pool.id(('a',j,k)) in m][0]; b=[k for k in range(n+j) if pool.id(('b',j,k)) in m][0]
        g.append((op,[a,b]))
    def ev(r):
        w=[(r>>i)&1 for i in range(8)]
        for op,(a,b) in g: w.append(w[a]&w[b] if op=='and' else w[a]|w[b])
        return w[-1]
    good=all(ev(r)==f(r) for r in range(256) if r&Z==0)
    print('verified on all rows:',good); json.dump({'Z':Z,'S':S,'CC':g,'out':n+S-1},open('cc_%d_%d.json'%(Z,S),'w')); print(g)
