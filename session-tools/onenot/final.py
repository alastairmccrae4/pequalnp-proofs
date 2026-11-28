import json,sys
from mkfile import make,data_of
M=json.load(open('mine.json')); E=[tuple(e) for e in M['E']]
g3=json.load(open('g_3.json'))
g0=sorted((Z,g3[str(Z)]) for Z in M['Zs']['3'])
g1=[tuple(x) for x in json.load(open('g1_final.json'))]
g2=[tuple(x) for x in json.load(open('g2_final.json'))]
cc=json.load(open(sys.argv[1]))
CC=[(op,ins) for op,ins in cc['CC']]; out=cc['out']; bound=len(CC)
f=lambda r:int(any((r>>a)&1 and (r>>c)&1 for a,c in E))
def ev(r):
    w=[(r>>i)&1 for i in range(8)]
    for op,(a,b) in CC: w.append(w[a]&w[b] if op=='and' else w[a]|w[b])
    return w[out]
assert all(ev(r)==f(r) for r in range(256)), 'CC wrong'
TPL='/home/user/pequalnp-proofs/lean/PEqualNP/Outside/L_meta_52704.lean'
_,_,_,_,_,roots=data_of(open(TPL).read())
s=make('52680',E,{'g0':g0,'g1':g1,'g2':g2},bound,CC,out,roots)
dst=sys.argv[2] if len(sys.argv)>2 else '/home/user/pequalnp-proofs/lean/PEqualNP/Outside/L_meta_52680.lean'
open(dst,'w').write(s); print('wrote',dst,len(s),'bytes; bound',bound)
