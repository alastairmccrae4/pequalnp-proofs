"""Build a one-NOT positive proof from the L_meta_52704 template and graph data."""
import re
from rows import build
TPL='/home/user/pequalnp-proofs/lean/PEqualNP/Outside/L_meta_52704.lean'
def hx(x): return '0x%x'%x
def plist(l): return '['+', '.join('(%d, %d)'%p for p in l)+']'
def make(unit, E, g, bound, CC, out_idx, roots=None):
    """E: edge list in statement order; g: {'g0':[(Z,L)],'g1':..,'g2':..}; CC: list of (op,[a,b])."""
    s=open(TPL).read()
    s=s.replace('L_meta_52704','L_meta_%s'%unit)
    d=build(E)
    def sub(pat,rep):
        nonlocal s
        s2,n=re.subn(pat,lambda m:rep,s,count=1,flags=re.M)
        assert n==1,pat; s=s2
    sub(r'^def NN : Nat := \d+$','def NN : Nat := %d'%d['NN'])
    for k in ('AA','HX','HY'): sub(r'^def %s : Nat := 0x[0-9a-f]+$'%k,'def %s : Nat := %s'%(k,hx(d[k])))
    sub(r'^def TG : ℕ := 0x[0-9a-f]+$','def TG : ℕ := %s'%hx(d['TG']))
    sub(r'^def segsX : List \(ℕ × ℕ\) := \[.*\]$','def segsX : List (ℕ × ℕ) := '+plist(d['segsX']))
    sub(r'^def segsY : List \(ℕ × ℕ\) := \[.*\]$','def segsY : List (ℕ × ℕ) := '+plist(d['segsY']))
    sub(r'^def rawP : List ℕ := \[.*\]$','def rawP : List ℕ := ['+', '.join(hx(x) for x in d['rawP'])+']')
    for k in ('g0','g1','g2'): sub(r'^def %s : List \(ℕ × ℕ\) := \[.*\]$'%k,'def %s : List (ℕ × ℕ) := '%k+plist(g[k]))
    for Z,L in g['g2']:
        sub(r'^lemma singleProjection%d : okE \[\] \(pr ac2 %d\) \(%d,\d+\) = true'%(Z,Z,Z),'lemma singleProjection%d : okE [] (pr ac2 %d) (%d,%d) = true'%(Z,Z,Z,L))
    s=re.sub(r'okS ac3 0 \d+ ','okS ac3 0 %d '%(bound-1),s)
    s=re.sub(r'okS ac3 0 \d+\)','okS ac3 0 %d)'%(bound-1),s)
    sub(r'okP1 ac3 0 \d+ mroot_0','okP1 ac3 0 %d mroot_0'%bound)
    sub(r'^lemma rootPositive : ∀ q < \d+,','lemma rootPositive : ∀ q < %d,'%bound)
    sub(r'by_cases enough : \d+ ≤','by_cases enough : %d ≤'%bound)
    if roots is not None:
        # replace the root block: masks list [(mask,flag)]
        a=s.index('def rootMask1x0'); b=s.index('def mroot_0')
        blk=''
        for i,(m,fl) in enumerate(roots):
            blk+='def rootMask1x%d : ℕ := %s\nset_option maxRecDepth 100000 in\nset_option maxHeartbeats 0 in\nlemma rootCase1x%d : okS ac3 0 %d (1, rootMask1x%d, %d) = true := by decide +kernel\n'%(i,hx(m),i,bound-1,i,fl)
        s=s[:a]+blk+s[b:]
        names=['rootMask1x%d'%i for i in range(len(roots))]
        sub(r'^def mroot_0 : List \(ℕ × ℕ × ℕ\) := \[.*\]$','def mroot_0 : List (ℕ × ℕ × ℕ) := ['+', '.join('(1, %s, %d)'%(nm,fl) for nm,(m,fl) in zip(names,roots))+']')
        sub(r'(theorem hroot_0 : mroot_0\.all \(okS ac3 0 \d+\) = true := by\n  simp only \[mroot_0, List\.all_cons, List\.all_nil, )[^\]]*\]', None) if False else None
        s=re.sub(r'(theorem hroot_0 : mroot_0\.all \(okS ac3 0 \d+\) = true := by\n  simp only \[mroot_0, List\.all_cons, List\.all_nil, )[^\]]*\]',lambda m:m.group(1)+', '.join('rootCase1x%d'%i for i in range(len(roots)))+', Bool.true_and]',s)
    # graph function
    fl=' || '.join('(x %d && x %d)'%e for e in E)
    sub(r'^def f \(x : Fin 8 → Bool\) : Bool := .*$','def f (x : Fin 8 → Bool) : Bool := '+fl)
    ef=' ||| '.join('(rawP.getD %d 0 &&& rawP.getD %d 0)'%e for e in E)
    sub(r'^def EF : ℕ := .*$','def EF : ℕ := '+ef)
    old=re.search(r'decide \(∃ i < \((\[[0-9, ]+\]) : List ℕ\)',s).group(1)
    new='['+', '.join('%d, %d'%e for e in E)+']'
    s=s.replace(old,new)
    cc='['+', '.join('⟨PEqualNP.CircuitLowerBounds.GateOp.%s, [%s]⟩'%(op,', '.join(map(str,ins))) for op,ins in CC)+']'
    sub(r'^def CC : List PEqualNP\.CircuitLowerBounds\.Gate := \[.*\]$','def CC : List PEqualNP.CircuitLowerBounds.Gate := '+cc)
    s=re.sub(r'Circuit\.eval ⟨CC, \d+⟩','Circuit.eval ⟨CC, %d⟩'%out_idx,s)
    sub(r'exact ⟨CC, \d+, by simp \[CC\]','exact ⟨CC, %d, by simp [CC]'%out_idx)
    return s
def data_of(src):
    g={k:[(int(a),int(b)) for a,b in re.findall(r'\((\d+), (\d+)\)',re.search(r'^def %s : List \(ℕ × ℕ\) := \[(.*?)\]$'%k,src,re.M).group(1))] for k in ('g0','g1','g2')}
    E=[tuple(map(int,p)) for p in re.findall(r'x (\d) && x (\d)',re.search(r'^def f .*$',src,re.M).group(0))]
    bound=int(re.search(r'by_cases enough : (\d+) ≤',src).group(1))
    CC=[(op,list(map(int,ins.split(', ')))) for op,ins in re.findall(r'GateOp\.(and|or), \[([0-9, ]+)\]⟩',re.search(r'^def CC : .*$',src,re.M).group(0))]
    out=int(re.search(r'Circuit\.eval ⟨CC, (\d+)⟩',src).group(1))
    masks=re.findall(r'^def rootMask1x\d+ : ℕ := (0x[0-9a-f]+)$',src,re.M)
    flags=re.findall(r'^lemma rootCase1x\d+ : okS ac3 0 \d+ \(1, rootMask1x\d+, (\d)\)',src,re.M)
    return E,g,bound,CC,out,[(int(m,0),int(fl)) for m,fl in zip(masks,flags)]
if __name__=='__main__':
    import sys,difflib
    D='/home/user/pequalnp-proofs/lean/PEqualNP/Outside/'
    for n in sys.argv[1:]:
        src=open(D+'L_meta_%s.lean'%n).read()
        E,g,bound,CC,out,roots=data_of(src)
        mine=make(n,E,g,bound,CC,out,roots)
        a=src.split('\n'); b=mine.split('\n')
        dl=[l for l in difflib.unified_diff(a,b,lineterm='',n=0) if l[:1] in '+-' and l[:3] not in ('+++','---')]
        print(n,'identical' if src==mine else 'DIFF lines %d'%len(dl))
        for l in dl[:6]: print('   ',l[:200])
