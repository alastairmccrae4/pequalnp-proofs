# Session tools (not proofs; nothing here is submitted to the project)

Tools written while working on pequalnp units. Run from a clone of this fork.

## lrat/ — kernel-checked lower bounds for SMALL instances (verified end to end)
`gentab.py n s TABLE out.cnf` is `notes/data/lrat-link/gennot.py` with the target given as a truth
table (bit r of TABLE = value on input r) instead of an edge list. Pipeline that reproduced the
accepted proof V_meta_9924__k5 (no 4-gate circuit for table 43692 on 4 inputs), checked by Lean in 7 s:

    python3 -I gentab.py 4 4 43692 t.cnf
    cadical -q --lrat=true --no-binary t.cnf t.lrat          # CaDiCaL 3.1.0 built from source
    python3 -I notes/data/lrat-link/genrow.py t.cnf t.lrat T.lean NS 4 4 0,1,...,15 \
        "(43692 : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x)" --not
    (cd lean && lake build PEqualNP.Library.LRAT.LinkN2 && lake env lean ../T.lean)

genrow.py writes global `set_option` lines; the outside guard wants `set_option <name> <n> in`
directly above a declaration, so rewrite those before submitting.
LIMIT: 7 inputs / 10 gates produced a certificate over 187 MB (files are capped at 512 KiB), so this
only fits about 4-5 inputs.

## matching3x3/ — 3x3 perfect matching "11-gate circuit opening with gates g1, g2" units
SAT search (with counterexample-guided rows and symmetry breaking) and a generator that turns a
found circuit into a Lean proof. Both units tried (L-meta-27708, L-meta-27278) were UNSAT for sizes
2-10; the "no" side is proved by a counting argument (see the accepted L_meta_27709 pull request):
after the two fixed gates, the remaining gates must re-read all 9 inputs and the 10 earlier gates,
19 reads against 18 slots.

## table32/ — L-meta-20579 (32x32 table, circuit of at most 170 gates wanted)
Starting from the accepted 180-gate circuit (L_meta_20578): resubstitution, SAT window
resynthesis with don't-cares, and annealing over the cross cover. Best found: circ_179.json,
179 gates, verified on all 1024 inputs (not enough for the unit, which needs 170).
