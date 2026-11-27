import itertools, sys
from pysat.formula import IDPool
from pysat.solvers import Cadical153
TABLE=18374403832151735944; n=6
f=lambda x:(TABLE>>sum(b<<i for i,b in enumerate(x)))&1
def minsize(fn, nv, cap):
    X=list(itertools.product([0,1],repeat=nv)); X=[tuple(reversed(t)) for t in X]
    vals=[fn(x) for x in X]
    if len(set(vals))==1: return 0
    for S in range(1,cap+1):
        pool=IDPool(); cl=[]; V=lambda w,t:pool.id(('v',w,t))
        def eo(l): cl.append(l); cl.extend([[-a,-b] for a,b in itertools.combinations(l,2)])
        for t,x in enumerate(X):
            for i in range(nv): cl.append([V(i,t)] if x[i] else [-V(i,t)])
        for j in range(S):
            w=nv+j; ops=[pool.id((o,j)) for o in 'aon']; eo(ops)
            Aa=[pool.id(('a',j,k)) for k in range(w)]; Bb=[pool.id(('b',j,k)) for k in range(w)]; eo(Aa); eo(Bb)
            for ka in range(w):
                for kb in range(ka+1): cl.append([ops[2],-Aa[ka],-Bb[kb]])
            for k in range(w): cl.append([-ops[2],-Aa[k],Bb[k]])
            oa,oo,on=ops
            for t in range(len(X)):
                va,vb,v=pool.id(('va',j,t)),pool.id(('vb',j,t)),V(w,t)
                for k in range(w): cl+=[[-Aa[k],-V(k,t),va],[-Aa[k],V(k,t),-va],[-Bb[k],-V(k,t),vb],[-Bb[k],V(k,t),-vb]]
                cl+=[[-oa,-v,va],[-oa,-v,vb],[-oa,v,-va,-vb],[-oo,v,-va],[-oo,v,-vb],[-oo,-v,va,vb],[-on,v,va],[-on,-v,-va]]
        outs=[pool.id(('out',w)) for w in range(nv+S)]; eo(outs)
        for w in range(nv+S):
            for t in range(len(X)): cl.append([-outs[w],V(w,t)] if vals[t] else [-outs[w],-V(w,t)])
        if Cadical153(bootstrap_with=cl).solve(): return S
    return cap+1
for i in range(n):
    for b in (0,1):
        others=[k for k in range(n) if k!=i]
        def g(y, i=i, b=b, others=others):
            x=[0]*n; x[i]=b
            for k,v in zip(others,y): x[k]=v
            return f(x)
        print('fix x%d=%d: min size %s'%(i,b,minsize(g,5,8)), flush=True)
