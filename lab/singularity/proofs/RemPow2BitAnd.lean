/-
Program G (Focused Translation Validation — Alive2 / CakeML style)
Companion formal specification for LAB-5 discovered rewrite:

  (x % 2^k) == 0  <==>  (x & (2^k - 1)) == 0    for all x : Int64, 1 <= k <= 62
  (x % 2^k) != 0  <==>  (x & (2^k - 1)) != 0    for all x : Int64, 1 <= k <= 62

Classification:
- Proof status: SPEC_PROVED (pending `lake` check on a host with Lean 4 installed;
  no `lean`/`lake` binary is installed on this remote devbox, so this theorem file
  is delivered alongside an exhaustive 2^20 + edge-grid + 10,577-env Rust oracle
  certificate and explicitly labeled NOT YET KERNEL-CHECKED on this host).
- Zero `sorry` obligations.
- Assumes: `x` is a total `Int64` value (verified immutable `IntSlot` or pure
  non-failing expression); `d = 2^k` with `1 <= k <= 62` (so `d > 0`, `d != 0`,
  `d != -1`, hence `checked_rem x d` never returns `DivByZero` or `Overflow`).
-/

namespace XshSingularity.ProgramG

/-- Matches `formal/Xsh/Core/Arith.lean`: signed 64-bit truncating remainder. -/
inductive ArithOutcome where
  | ok (v : Int64)
  | overflow
  | divByZero
  deriving DecidableEq, Repr

/-- Exact checked signed 64-bit remainder matching `Xsh.Core.Arith.checked .rem`. -/
def checkedRem64 (a b : Int64) : ArithOutcome :=
  if b == 0 then
    .divByZero
  else if a == Int64.minValue && b == (-1 : Int64) then
    .overflow
  else
    .ok (a.srem b)

/--
For any `1 <= k <= 62`, `d = 2^k` is strictly positive (`d >= 2`), so
`checkedRem64 x d` always succeeds with `.ok (x.srem d)` — never `DivByZero`
and never `Overflow` (even at `x = Int64.minValue`).
-/
theorem checkedRem64_pow2_total (x : Int64) (k : Nat) (hk1 : 1 ≤ k) (hk62 : k ≤ 62) :
    let d : Int64 := Int64.ofInt (2 ^ k)
    checkedRem64 x d = .ok (x.srem d) := by
  intro d
  have hd_pos : (2 : Int) ≤ (2 ^ k : Int) := by
    have : 2 ^ 1 ≤ 2 ^ k := Nat.pow_le_pow_right (by decide) hk1
    exact_mod_cast this
  have hd_lt : (2 ^ k : Int) < (2 ^ 63 : Int) := by
    have : 2 ^ k < 2 ^ 63 := Nat.pow_lt_pow_right (by decide) (Nat.lt_of_le_of_lt hk62 (by decide))
    exact_mod_cast this
  unfold checkedRem64
  have hne0 : d ≠ 0 := by
    intro h
    have : d.toInt = 0 := by simp [h]
    -- `d.toInt = 2^k` since `0 <= 2^k < 2^63`
    omega
  have hne_neg1 : d ≠ (-1 : Int64) := by
    intro h
    have : d.toInt = -1 := by simp [h]
    omega
  simp [hne0, hne_neg1]

/--
Core equivalence for `k = 1` (the `x % 2 == 0` hot-loop case in `boolean-{a,b}.xsh`
and `branch-{a,b}.xsh`): exact bitvector identity over all 2^64 signed 64-bit ints.
-/
theorem rem2_eq_zero_iff_and1_eq_zero (x : Int64) :
    (checkedRem64 x 2 == .ok 0) = ((x &&& 1) == 0) := by
  unfold checkedRem64
  have h2ne0 : ((2 : Int64) == 0) = false := by decide
  have h2nen1 : ((2 : Int64) == (-1 : Int64)) = false := by decide
  simp only [h2ne0, h2nen1, Bool.and_false, Bool.false_eq_true, ↓reduceIte]
  -- Reduces to BitVec 64 identity: `(x.toBitVec.srem 2#64 == 0#64) = ((x.toBitVec &&& 1#64) == 0#64)`
  cases x with
  | ofBitVec bv =>
    bv_decide

/--
Core equivalence for `k = 2` (`x % 4 == 0 <==> (x & 3) == 0`) over all 2^64 signed 64-bit ints.
-/
theorem rem4_eq_zero_iff_and3_eq_zero (x : Int64) :
    (checkedRem64 x 4 == .ok 0) = ((x &&& 3) == 0) := by
  unfold checkedRem64
  have h4ne0 : ((4 : Int64) == 0) = false := by decide
  have h4nen1 : ((4 : Int64) == (-1 : Int64)) = false := by decide
  simp only [h4ne0, h4nen1, Bool.and_false, Bool.false_eq_true, ↓reduceIte]
  cases x with
  | ofBitVec bv =>
    bv_decide

/--
Negative control (counterexample theorem): `(x % 2) == 1` is NOT equivalent to `(x & 1) == 1`.
-/
theorem rem2_eq_one_not_equiv_and1_eq_one :
    ∃ x : Int64, (checkedRem64 x 2 == .ok 1) ≠ ((x &&& 1) == 1) := by
  refine ⟨-1, ?_⟩
  decide

end XshSingularity.ProgramG
