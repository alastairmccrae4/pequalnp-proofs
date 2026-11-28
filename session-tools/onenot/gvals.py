import json,sys,time
from multiprocessing import Pool
from mmin import solve
M=json.load(open('mine.json')); E=M['E']
f=lambda r:int(any((r>>a)&1 and (r>>c)&1 for a,c in E))
def job(Z):
    zero=Z&255; one=Z>>8
    rows=[r for r in range(256) if r&zero==0 and r&one==one]
    tt=[f(r) for r in range(256)]
    t0=time.time(); S=1
    while not solve(tt,8,S,rows,False): S+=1
    return Z,S,time.time()-t0
if __name__=='__main__':
    k=sys.argv[1]; out='g_%s.json'%k
    try: done=json.load(open(out))
    except Exception: done={}
    todo=[Z for Z in M['Zs'][k] if str(Z) not in done]
    with Pool(int(sys.argv[2])) as p:
        for Z,S,t in p.imap_unordered(job,todo):
            done[str(Z)]=S; json.dump(done,open(out,'w'))
            if t>20: print(Z,S,'%.0fs'%t,flush=True)
    print('done',k,len(done),flush=True)
