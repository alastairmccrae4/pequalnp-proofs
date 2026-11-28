"""Lean oracle: which (Z,L) claims pass okE at a level, given the lower levels' lists."""
import json,re,subprocess,sys,time
from mkfile import make,data_of
M=json.load(open('mine.json')); E=[tuple(e) for e in M['E']]
TPL='/home/user/pequalnp-proofs/lean/PEqualNP/Outside/L_meta_52704.lean'
_,_,_,_,_,roots=data_of(open(TPL).read())
def test(level,lists,cands,tag):
    """level 'g1' (uses ac1) or 'g2' (uses ac2). lists: dict with g0 (and g1) fixed. cands: [(Z,L)]."""
    g={'g0':lists['g0'],'g1':lists.get('g1',[(Z,1) for Z in M['Zs']['2']]),'g2':lists.get('g2',[(Z,1) for Z in M['Zs']['1']])}
    s=make('52680',E,g,13,[('or',[0,1])],8,roots)
    cutname={'g1':'def g1 :','g2':'def g2 :','root':'def rootMask1x0'}[level]
    cut=s.index(cutname)
    ac={'g1':'ac1','g2':'ac2','root':'ac3'}[level]
    body=''
    for i,(Z,L) in enumerate(cands):
        if level=='root':
            body+='set_option maxRecDepth 100000 in\nset_option maxHeartbeats 0 in\nlemma tc%d : okS ac3 0 %d (1, %s, %d) = true := by decide +kernel\n'%(i,L-1,hex(Z[0]),Z[1])
        else:
            body+='set_option maxRecDepth 100000 in\nset_option maxHeartbeats 0 in\nlemma tc%d : okE [] (pr %s %d) (%d,%d) = true := by decide +kernel\n'%(i,ac,Z,Z,L)
    pre=s[:cut]
    if level=='root':
        # need full g lists and ac3 up to before root masks: keep s up to rootMask1x0
        pass
    t=pre+body+'end PEqualNP.Outside.L_meta_52680\n'
    fn='/home/user/pequalnp-proofs/lean/PEqualNP/Outside/T52680%s.lean'%tag
    open(fn,'w').write(t)
    base=pre.count('\n')
    t0=time.time()
    r=subprocess.run(['/root/.elan/bin/lake','env','lean',fn],cwd='/home/user/pequalnp-proofs/lean',capture_output=True,text=True)
    out=r.stdout+r.stderr
    if r.returncode not in (0,1): raise RuntimeError('lean exited %s (killed?)'%r.returncode)
    bad=set()
    for m in re.finditer(r'T52680%s\.lean:(\d+):\d+: error'%tag,out):
        ln=int(m.group(1)); bad.add(ln)
    # map lines to candidates: each candidate takes 3 lines starting at base+1
    res=[]
    for i,c in enumerate(cands):
        l0=base+1+3*i
        failed=any(l0<=ln<=l0+2 for ln in bad)
        res.append((c,not failed))
    other=[ln for ln in bad if ln<=base]
    return res,other,time.time()-t0,out
if __name__=='__main__':
    pass
