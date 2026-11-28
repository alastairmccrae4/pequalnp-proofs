import json,sys
from oracle import test,M
g3=json.load(open('g_3.json'))
g0=sorted((Z,g3[str(Z)]) for Z in M['Zs']['3'])
g1=[tuple(x) for x in json.load(open('g1_final.json'))]
res_all={}
for L in map(int,sys.argv[1].split(',')):
    for Z in sorted(M['Zs']['1']):
        try:
            res,other,t,out=test('g2',{'g0':g0,'g1':g1},[(Z,L)],'g2s')
            ok=res[0][1]; print(Z,L,ok,'%.0fs'%t,'other',other,flush=True)
        except RuntimeError as e:
            print(Z,L,'KILLED',e,flush=True); ok=None
        res_all.setdefault(str(Z),{})[L]=ok
        json.dump(res_all,open('g2s_%s.json'%sys.argv[1].replace(',','_'),'w'))
