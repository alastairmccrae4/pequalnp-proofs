"""Turn a found circuit (JSON gate list on argv[1]) into the Lean proof file for L-meta-27708."""
import json, sys

gates = json.loads(open(sys.argv[1]).read())
out_path = sys.argv[2]
N = 9; S = len(gates); OUT = N + S - 1

def wires(m):
    w = [(m >> i) & 1 for i in range(N)]
    for op, ins in gates:
        if op == "and": w.append(w[ins[0]] & w[ins[1]])
        elif op == "or": w.append(w[ins[0]] | w[ins[1]])
        else: w.append(1 - w[ins[0]])
    return w

def f(m):
    x = [(m >> i) & 1 for i in range(N)]
    return int((x[0] and x[4] and x[8]) or (x[0] and x[5] and x[7]) or (x[1] and x[3] and x[8])
               or (x[1] and x[5] and x[6]) or (x[2] and x[3] and x[7]) or (x[2] and x[4] and x[6]))

W = [wires(m) for m in range(512)]
assert all(W[m][OUT] == f(m) for m in range(512)), "circuit does not compute f"
Wt = []
for j in range(S):
    w = N + j; row = []
    for k in range(w):
        row.append(next(m for m in range(512) if W[m][w] != W[m][k]))
    row.append(next(m for m in range(512) if W[m][w] == 1))
    row.append(next(m for m in range(512) if W[m][w] == 0))
    Wt.append(row)

opname = {"and": "GateOp.and", "or": "GateOp.or", "not": "GateOp.not"}
gl = ",\n    ".join("⟨%s, [%s]⟩" % (opname[o], ", ".join(map(str, ins))) for o, ins in gates)
wt = ",\n    ".join("[%s]" % ", ".join(map(str, r)) for r in Wt)
F = "(b0 && b4 && b8) || (b0 && b5 && b7) || (b1 && b3 && b8) || (b1 && b5 && b6) || (b2 && b3 && b7) || (b2 && b4 && b6)"
stmt = open(sys.argv[3]).read()  # the skeleton, to copy the statement exactly
head, thm = stmt.split("\ntheorem ", 1)
thm = "theorem " + thm.replace("  sorry\n", "")

lean = f"""{head.rstrip()}

namespace PEqualNP.Outside.L_meta_27708_aux

open PEqualNP.CircuitLowerBounds

def C : Circuit := ⟨[
    {gl}], {OUT}⟩

def bits (m : ℕ) : Fin 9 → Bool := fun i => m.testBit i.val

def wv (m w : ℕ) : Bool := (C.wires (List.ofFn (bits m))).getD w false

def okShape (g : Gate) (w : ℕ) : Bool :=
  match g.op, g.inputs with
  | GateOp.not, [a] => decide (a < w)
  | GateOp.and, [a, b] => decide (a < b) && decide (b < w)
  | GateOp.or, [a, b] => decide (a < b) && decide (b < w)
  | _, _ => false

theorem okShape_spec (g : Gate) (w : ℕ) (h : okShape g w = true) :
    (g.op = GateOp.not ∧ ∃ a, a < w ∧ g.inputs = [a]) ∨
    ((g.op = GateOp.and ∨ g.op = GateOp.or) ∧ ∃ a b, a < b ∧ b < w ∧ g.inputs = [a, b]) := by
  obtain ⟨op, ins⟩ := g
  cases op <;> rcases ins with _ | ⟨a, _ | ⟨b, _ | ⟨c, l⟩⟩⟩ <;> simp_all [okShape]

theorem okShape_fan (g : Gate) (w : ℕ) (h : okShape g w = true) :
    g.op ∈ ({{GateOp.and, GateOp.or, GateOp.not}} : Set GateOp) ∧ g.inputs.length ≤ 2 := by
  rcases okShape_spec g w h with ⟨h1, a, -, h2⟩ | ⟨h1, a, b, -, -, h2⟩
  · simp [h1, h2]
  · rcases h1 with h1 | h1 <;> simp [h1, h2]

theorem shapes : ∀ j : Fin C.gates.length, okShape (C.gates.get j) (9 + j.val) = true := by
  decide +kernel

theorem allb : ∀ b0 b1 b2 b3 b4 b5 b6 b7 b8 : Bool,
    C.eval [b0, b1, b2, b3, b4, b5, b6, b7, b8] = ({F}) := by
  decide +kernel

def Wt : List (List ℕ) := [
    {wt}]

theorem hw : ∀ j : Fin {S}, ∀ k : Fin (9 + j.val),
    wv ((Wt.getD j.val []).getD k.val 0) (9 + j.val) ≠ wv ((Wt.getD j.val []).getD k.val 0) k.val := by
  decide +kernel

theorem hc : ∀ j : Fin {S},
    wv ((Wt.getD j.val []).getD (9 + j.val) 0) (9 + j.val) ≠
      wv ((Wt.getD j.val []).getD (10 + j.val) 0) (9 + j.val) := by
  decide +kernel

end PEqualNP.Outside.L_meta_27708_aux

open PEqualNP.Outside.L_meta_27708_aux

{thm.rstrip()}
  refine ⟨C, ?_, by decide, ?_, rfl, ?_, ?_, ?_, rfl, rfl⟩
  · intro g hg
    obtain ⟨j, rfl⟩ := List.mem_iff_get.1 hg
    exact okShape_fan _ _ (shapes j)
  · intro x
    have hx : List.ofFn x = [x 0, x 1, x 2, x 3, x 4, x 5, x 6, x 7, x 8] := by
      simp [List.ofFn_succ]
    rw [hx]
    exact allb _ _ _ _ _ _ _ _ _
  · intro j
    exact okShape_spec _ _ (shapes j)
  · intro j
    have hj : j.val < {S} := j.isLt
    exact ⟨⟨bits _, bits _, hc ⟨j.val, hj⟩⟩, fun k hk => ⟨bits _, hw ⟨j.val, hj⟩ ⟨k, hk⟩⟩⟩
  · decide +kernel
"""
open(out_path, "w", encoding="utf-8").write(lean)
print("wrote", out_path, "size", S)
