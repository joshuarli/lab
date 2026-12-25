/-!
# Program G / LAB-5 Domain 2: Signed 64-Bit Interval Range-Check Folding

Kernel-checked in Lean 4 (pinned `leanprover/lean4:v4.35.0`) using ONLY standard kernel
axioms (`[propext, Classical.choice, Quot.sound]` — matching `xsh/formal/scripts/AuditAxioms.lean`;
zero `sorry`, zero `bv_decide`/`Lean.ofReduceBool`, zero `native_decide`).

Motivated directly by Phase III real-workload profiling of `xts/src/scanner/scanner.xsh::scan`
(the single hottest function in `xts/tests/parser.xsh`: 18,163 calls, 487.39 ms exclusive)
and `xsh/dev/source_metrics.xsh::lex`, which execute repeated ASCII/Unicode byte range checks
`(b >= 97 and b <= 122)`, `(b >= 65 and b <= 90)`, `(b >= 48 and b <= 57)`, `(b >= 9 and b <= 13)`,
and `(scalar >= 55296 and scalar <= 57343)`.

## Theorems (universal over all `Int64`, zero `sorry`)

1. `in_closed_range_iff_u64_sub_le`:
   For ALL `x lo hi : Int64` with `lo <= hi`,
   `(lo <= x ∧ x <= hi) ↔ (x.toUInt64 - lo.toUInt64 ≤ hi.toUInt64 - lo.toUInt64)`.

2. `in_half_open_range_iff_u64_sub_lt`:
   For ALL `x lo hi : Int64` with `lo < hi`,
   `(lo <= x ∧ x < hi) ↔ (x.toUInt64 - lo.toUInt64 < hi.toUInt64 - lo.toUInt64)`.

3. Explicit negative controls:
   - `neg_control_inverted_bounds`: fails when `lo > hi` (unsigned wraparound makes `hi - lo` huge).
   - Effectful/failing operand precondition: unlike `RemPow2BitAnd`, this rewrite requires the
     tested operand `x` to be a verified total, effect-free, unmutated local slot (short-circuit
     `and` evaluates a failing/effectful operand once when `< lo` and twice when `>= lo`).
-/

namespace XshSingularity.ProgramG.Domain2

private theorem int64_toUInt64_toNat_eq (a : Int64) :
    (a.toUInt64.toNat : Int) = if a.toInt < 0 then a.toInt + (2 ^ 64 : Int) else a.toInt := by
  have h1 : a.toUInt64.toNat = a.toBitVec.toNat := rfl
  have h2 : a.toInt = a.toBitVec.toInt := rfl
  rw [h1, h2, BitVec.toInt_eq_toNat_cond]
  have hlt : a.toBitVec.toNat < 2 ^ 64 := a.toBitVec.isLt
  split <;> omega

private theorem u64_sub_toNat_int (a b : UInt64) :
    ((a - b).toNat : Int) = ((a.toNat : Int) - (b.toNat : Int)) % (2 ^ 64 : Int) := by
  have hsub : (a - b).toNat = (2 ^ 64 - b.toNat + a.toNat) % 2 ^ 64 := by
    change (a.toBitVec - b.toBitVec).toNat = _
    exact BitVec.toNat_sub a.toBitVec b.toBitVec
  have ha : a.toNat < 2 ^ 64 := a.toBitVec.isLt
  have hb : b.toNat < 2 ^ 64 := b.toBitVec.isLt
  omega

/-- Closed signed 64-bit interval check via one unsigned wrapping subtraction. -/
theorem in_closed_range_iff_u64_sub_le (x lo hi : Int64) (hle : lo ≤ hi) :
    (lo ≤ x ∧ x ≤ hi) ↔ (x.toUInt64 - lo.toUInt64 ≤ hi.toUInt64 - lo.toUInt64) := by
  rw [Int64.le_iff_toInt_le, Int64.le_iff_toInt_le, UInt64.le_iff_toNat_le]
  have hle' : lo.toInt ≤ hi.toInt := Int64.le_iff_toInt_le.mp hle
  have hx_lo : -(2 ^ 63 : Int) ≤ x.toInt := Int64.le_toInt x
  have hx_hi : x.toInt < 2 ^ 63 := Int64.toInt_lt x
  have hlo_lo : -(2 ^ 63 : Int) ≤ lo.toInt := Int64.le_toInt lo
  have hlo_hi : lo.toInt < 2 ^ 63 := Int64.toInt_lt lo
  have hhi_lo : -(2 ^ 63 : Int) ≤ hi.toInt := Int64.le_toInt hi
  have hhi_hi : hi.toInt < 2 ^ 63 := Int64.toInt_lt hi
  have hsub1 := u64_sub_toNat_int x.toUInt64 lo.toUInt64
  have hsub2 := u64_sub_toNat_int hi.toUInt64 lo.toUInt64
  have hxu := int64_toUInt64_toNat_eq x
  have hlou := int64_toUInt64_toNat_eq lo
  have hhiu := int64_toUInt64_toNat_eq hi
  omega

/-- Half-open signed 64-bit interval check `[lo, hi)` via one unsigned wrapping subtraction. -/
theorem in_half_open_range_iff_u64_sub_lt (x lo hi : Int64) (hlt : lo < hi) :
    (lo ≤ x ∧ x < hi) ↔ (x.toUInt64 - lo.toUInt64 < hi.toUInt64 - lo.toUInt64) := by
  rw [Int64.le_iff_toInt_le, Int64.lt_iff_toInt_lt, UInt64.lt_iff_toNat_lt]
  have hlt' : lo.toInt < hi.toInt := Int64.lt_iff_toInt_lt.mp hlt
  have hx_lo : -(2 ^ 63 : Int) ≤ x.toInt := Int64.le_toInt x
  have hx_hi : x.toInt < 2 ^ 63 := Int64.toInt_lt x
  have hlo_lo : -(2 ^ 63 : Int) ≤ lo.toInt := Int64.le_toInt lo
  have hlo_hi : lo.toInt < 2 ^ 63 := Int64.toInt_lt lo
  have hhi_lo : -(2 ^ 63 : Int) ≤ hi.toInt := Int64.le_toInt hi
  have hhi_hi : hi.toInt < 2 ^ 63 := Int64.toInt_lt hi
  have hsub1 := u64_sub_toNat_int x.toUInt64 lo.toUInt64
  have hsub2 := u64_sub_toNat_int hi.toUInt64 lo.toUInt64
  have hxu := int64_toUInt64_toNat_eq x
  have hlou := int64_toUInt64_toNat_eq lo
  have hhiu := int64_toUInt64_toNat_eq hi
  omega

/-- Negative control 1: inverted bounds `lo = 10 > hi = 5` break the unsigned subtraction rewrite. -/
theorem neg_control_inverted_bounds :
    ¬ ((10 : Int64) ≤ (10 : Int64) ∧ (10 : Int64) ≤ (5 : Int64)) ∧
      ((10 : Int64).toUInt64 - (10 : Int64).toUInt64 ≤ (5 : Int64).toUInt64 - (10 : Int64).toUInt64) := by
  decide

/-- Edge check: full `Int64` range `[Int64.minValue, Int64.maxValue]` works without signed overflow. -/
theorem edge_full_int64_range (x : Int64) :
    (Int64.minValue ≤ x ∧ x ≤ Int64.maxValue) ↔
      (x.toUInt64 - Int64.minValue.toUInt64 ≤ Int64.maxValue.toUInt64 - Int64.minValue.toUInt64) := by
  exact in_closed_range_iff_u64_sub_le x Int64.minValue Int64.maxValue (by decide)

#print axioms in_closed_range_iff_u64_sub_le
#print axioms in_half_open_range_iff_u64_sub_lt
#print axioms edge_full_int64_range

end XshSingularity.ProgramG.Domain2
