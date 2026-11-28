import json,sys
from oracle import test,M
g3=json.load(open('g_3.json'))
g0=sorted((Z,g3[str(Z)]) for Z in M['Zs']['3'])
g1=[tuple(x) for x in json.load(open('g1_final.json'))]
pairs=[(int(a),int(b)) for a,b in (p.split(':') for p in sys.argv[1].split(','))]
for Z,L in pairs:
    try:
        res,other,t,out=test('g2',{'g0':g0,'g1':g1},[(Z,L)],'g2t'); print(Z,L,res[0][1],'%.0fs'%t,flush=True)
    except RuntimeError as e: print(Z,L,'KILLED',flush=True)
