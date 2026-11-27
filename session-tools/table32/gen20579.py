"""Write the Lean proof for L-meta-20579 from a circuit file (cgp.c format: 'n out' then 'op a b').
usage: gen20579.py circuit.txt out.lean [bound] [theorem_name]
The bound defaults to 170 (the unit). The circuit is re-simulated on all 1024 inputs first."""
import sys, json
circ, outp = sys.argv[1], sys.argv[2]
bound = int(sys.argv[3]) if len(sys.argv) > 3 else 170
name = sys.argv[4] if len(sys.argv) > 4 else 'PEqualNP.Outside.L_meta_20579'
st = json.load(open('/home/user/pequalnp-proofs/.pnp/L-meta-20579.json'))['gap']['statement']
if bound != 170:
    assert 'C.size ≤ 170' in st
    st = st.replace('C.size ≤ 170', 'C.size ≤ %d' % bound)
lines = open(circ).read().split('\n')
n, out = map(int, lines[0].split())
gates = [tuple(map(int, l.split())) for l in lines[1:1 + n]]
assert n <= bound, (n, bound)
# re-simulate
from table import R
vals = []
for u in range(32):
    for v in range(32):
        w = [1 if i == u else 0 for i in range(32)] + [1 if i == v else 0 for i in range(32)]
        for o, a, b in gates:
            assert a < len(w) and b < len(w)
            w.append(w[a] & w[b] if o == 0 else w[a] | w[b] if o == 1 else 1 - w[a])
        assert w[out] == (R[u] >> v) & 1, (u, v)
assert out == 64 + n - 1 or out < 64 + n
codes = ','.join('(%d,%d,%d)' % g for g in gates)
proof = f"""  let codes : List (ℕ × ℕ × ℕ) := [{codes}]
  let C : PEqualNP.CircuitLowerBounds.Circuit := ⟨codes.map (fun (o,a,b) =>
    ⟨if o = 0 then .and else if o = 1 then .or else .not, if o = 2 then [a] else [a,b]⟩), {out}⟩
  refine ⟨C, PEqualNP.Library.Helpers.Replay.fanInTwoB_sound ?_, ?_, ?_⟩
  · decide +kernel
  · decide +kernel
  · apply PEqualNP.Library.Helpers.PromiseColTree.represents_of_tcols (N := 10) (D := 8) (by decide) C
    · intro r hr
      simp only [List.mem_cons, List.not_mem_nil, or_false] at hr
      omega
    · decide +kernel
    · decide +kernel
    · decide +kernel
"""
src = ("import Mathlib\nimport PEqualNP.Defs\nimport PEqualNP.Library.Helpers.PromiseColTree\n\n"
       f"theorem {name} : ({st}) := by\n" + proof)
open(outp, 'w', encoding='utf-8').write(src)
print('wrote', outp, 'gates', n, 'bound', bound)
