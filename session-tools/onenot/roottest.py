"""Time single root cases without re-proving the g lists (data only, for measurement)."""
import json,re,subprocess,sys,time
from mkfile import make,data_of
M=json.load(open('mine.json')); E=[tuple(e) for e in M['E']]
g3=json.load(open('g_3.json'))
g0=sorted((Z,g3[str(Z)]) for Z in M['Zs']['3'])
g1=[tuple(x) for x in json.load(open('g1_final.json'))]
g2=[tuple(x) for x in json.load(open('g2_final.json'))]
TPL='/home/user/pequalnp-proofs/lean/PEqualNP/Outside/L_meta_52704.lean'
_,_,_,_,_,roots=data_of(open(TPL).read())
s=make('52680',E,{'g0':g0,'g1':g1,'g2':g2},16,[('or',[0,1])],8,roots)
pre=s[:s.index('def ac0')]
pl=lambda l:'['+', '.join('(%d, %d)'%p for p in l)+']'
pre+='def ac0 : List (ℕ × ℕ) := []\ndef g0 : List (ℕ × ℕ) := %s\ndef ac1 : List (ℕ × ℕ) := g0 ++ ac0\ndef g1 : List (ℕ × ℕ) := %s\ndef ac2 : List (ℕ × ℕ) := g1 ++ ac1\ndef g2 : List (ℕ × ℕ) := %s\ndef ac3 : List (ℕ × ℕ) := g2 ++ ac2\n'%(pl(g0),pl(g1),pl(g2))
L=int(sys.argv[1]); bits=list(map(int,sys.argv[2].split(',')))
body=''
for i,b in enumerate(bits):
    body+='set_option maxRecDepth 100000 in\nset_option maxHeartbeats 0 in\nlemma tc%d : okS ac3 0 %d (1, %s, %d) = true := by decide +kernel\n'%(i,L-1,hex(1<<b),1 if b==0 else 0)
fn='/home/user/pequalnp-proofs/lean/PEqualNP/Outside/T52680rt.lean'
open(fn,'w').write(pre+body+'end PEqualNP.Outside.L_meta_52680\n')
t0=time.time()
r=subprocess.run(['/root/.elan/bin/lake','env','lean',fn],cwd='/home/user/pequalnp-proofs/lean',capture_output=True,text=True)
out=r.stdout+r.stderr
errs=[int(m.group(1)) for m in re.finditer(r'T52680rt\.lean:(\d+):\d+: error',out)]
print('exit',r.returncode,'secs %.0f'%(time.time()-t0),'error lines',errs[:10],flush=True)
