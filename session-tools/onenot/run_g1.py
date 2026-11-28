import json,sys
from oracle import test,M
g3=json.load(open('g_3.json'))
g0=sorted((Z,g3[str(Z)]) for Z in M['Zs']['3'])
Ls=list(map(int,sys.argv[1].split(',')))
cands=[(Z,L) for Z in sorted(M['Zs']['2']) for L in Ls]
res,other,t,out=test('g1',{'g0':g0},cands,'g1')
print('secs %.0f other-errors %s'%(t,other))
d={}
for (Z,L),ok in res: d.setdefault(Z,[]).append((L,ok))
json.dump({str(k):v for k,v in d.items()},open('g1_oracle_%s.json'%sys.argv[1].replace(',','_'),'w'))
for Z in sorted(d): print(Z,d[Z])
open('g1_out.txt','w').write(out)
