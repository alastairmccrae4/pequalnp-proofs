"""Exact least fan-in-2 AND/OR (optionally one NOT) circuit size for a function on 8 inputs, by SAT."""
import itertools
from pysat.formula import IDPool
from pysat.solvers import Cadical153
def minsize(tt, n=8, lo=0, hi=20, allow_not=False, rows=None):
    R=1<<n
    if rows is None: rows=list(range(R))
    vals=set(tt[r] for r in rows)
    if len(vals)==1: return 0
    for S in range(max(lo,1),hi+1):
        if solve(tt,n,S,rows,allow_not): return S
    return None
def solve(tt,n,S,rows,allow_not):
    pool=IDPool(); cl=[]; V=lambda w,t:pool.id(('v',w,t))
    def eo(l): cl.append(l); cl.extend([[-a,-b] for a,b in itertools.combinations(l,2)])
    for t,r in enumerate(rows):
        for i in range(n): cl.append([V(i,t)] if (r>>i)&1 else [-V(i,t)])
    # input wires can also be output directly: allow out among all wires
    nots=[]
    for j in range(S):
        w=n+j; oa,oo,on=pool.id(('A',j)),pool.id(('O',j)),pool.id(('N',j))
        eo([oa,oo,on]); nots.append(on)
        if not allow_not: cl.append([-on])
        Aa=[pool.id(('a',j,k)) for k in range(w)]; Bb=[pool.id(('b',j,k)) for k in range(w)]; eo(Aa); eo(Bb)
        for ka in range(w):
            for kb in range(ka+1): cl.append([on,-Aa[ka],-Bb[kb]])
        for t in range(len(rows)):
            va,vb,v=pool.id(('va',j,t)),pool.id(('vb',j,t)),V(w,t)
            for k in range(w): cl+=[[-Aa[k],-V(k,t),va],[-Aa[k],V(k,t),-va],[-Bb[k],-V(k,t),vb],[-Bb[k],V(k,t),-vb]]
            cl+=[[-oa,-v,va],[-oa,-v,vb],[-oa,v,-va,-vb],[-oo,v,-va],[-oo,v,-vb],[-oo,-v,va,vb],[-on,v,va],[-on,-v,-va]]
    if allow_not: cl.extend([[-a,-b] for a,b in itertools.combinations(nots,2)])
    for t,r in enumerate(rows): cl.append([V(n+S-1,t)] if tt[r] else [-V(n+S-1,t)])
    return Cadical153(bootstrap_with=cl).solve()
