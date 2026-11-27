import itertools, sys
from pysat.formula import IDPool
from pysat.solvers import Cadical153
def minmono(nv, edges, cap, start=1):
    X=[tuple((m>>i)&1 for i in range(nv)) for m in range(1<<nv)]
    vals=[int(any(x[a] and x[b] for a,b in edges)) for x in X]
    for S in range(start,cap+1):
        pool=IDPool(); cl=[]; V=lambda w,t:pool.id(('v',w,t))
        def eo(l): cl.append(l); cl.extend([[-a,-b] for a,b in itertools.combinations(l,2)])
        for t,x in enumerate(X):
            for i in range(nv): cl.append([V(i,t)] if x[i] else [-V(i,t)])
        for j in range(S):
            w=nv+j; oa,oo=pool.id(('AND',j)),pool.id(('OR',j)); eo([oa,oo])
            Aa=[pool.id(('a',j,k)) for k in range(w)]; Bb=[pool.id(('b',j,k)) for k in range(w)]; eo(Aa); eo(Bb)
            for ka in range(w):
                for kb in range(ka+1): cl.append([-Aa[ka],-Bb[kb]])
            for t in range(len(X)):
                va,vb,v=pool.id(('va',j,t)),pool.id(('vb',j,t)),V(w,t)
                for k in range(w): cl+=[[-Aa[k],-V(k,t),va],[-Aa[k],V(k,t),-va],[-Bb[k],-V(k,t),vb],[-Bb[k],V(k,t),-vb]]
                cl+=[[-oa,-v,va],[-oa,-v,vb],[-oa,v,-va,-vb],[-oo,v,-va],[-oo,v,-vb],[-oo,-v,va,vb]]
        for t in range(len(X)): cl.append([V(nv+S-1,t)] if vals[t] else [-V(nv+S-1,t)])
        if Cadical153(bootstrap_with=cl).solve(): return S
    return None
if __name__=='__main__':
    # 6-cycle: points 0,1,2 ; lines 3,4,5 ; each point on 2 lines, no 4-cycle
    C6=[(0,3),(0,4),(1,4),(1,5),(2,5),(2,3)]
    print('C6 (6 edges, 3 stars of 2): naive', 3*2+2, ' exact', minmono(6,C6,9))
    # 8-cycle: points 0-3, lines 4-7
    C8=[(0,4),(0,5),(1,5),(1,6),(2,6),(2,7),(3,7),(3,4)]
    print('C8 (8 edges, 4 stars of 2): naive', 4*2+3, ' exact', minmono(8,C8,12,start=8))
