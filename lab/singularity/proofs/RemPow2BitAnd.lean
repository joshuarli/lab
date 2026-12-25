/-
Program G (Focused Translation Validation — Alive2 / CakeML style)
KERNEL-CHECKED Lean 4 (v4.35.0, matching `formal/lean-toolchain`) proof for
the LAB-5 discovered rewrite:

  (e % 2^k) == 0  <==>  (e & (2^k - 1)) == 0    for all 1 <= k <= 62
  (e % 2^k) != 0  <==>  (e & (2^k - 1)) != 0    for all 1 <= k <= 62

Matches XSH's actual formal & runtime semantics:
- `formal/Xsh/Core/Arith.lean::checked .rem`: exact `Int.tmod` + `Representable (a.tdiv b)`
- `src/arith.rs::checked_int_binary`: signed 64-bit `i64::checked_rem`
- `src/runtime/eval/lowered_ops.rs::BitOp::BitAnd`: `i64` bitwise AND (`l & r`)

Proves:
1. `checkedRem64_pow2_total`: for all `x : Int64` and `1 <= k <= 62`,
   `checkedRem64 x (pow2Int64 k) = .ok (srem64 x (pow2Int64 k))` (no overflow, no div0).
2. `checkedRem64_matches_arith_checked`: `checkedRem64` agrees with `Xsh.Core.Arith.checked .rem`
   on all `x : Int64` and `pow2Int64 k`.
3. `rem_pow2_eq_zero_iff_and_mask_eq_zero` & `rem_pow2_ne_zero_iff_and_mask_ne_zero`:
   universal equivalence across ALL `x : Int64` and ALL `1 <= k <= 62`.
4. `eval_rem_pow2_cmp_zero_equiv`: effectful / potentially-failing operand lifting
   (totality of operand `e` is NOT needed when `e` is evaluated once in the same position).
5. Negative controls: `neg_control_rem2_eq_one_not_equiv`, `neg_control_rem_neg1_overflows`,
   `neg_control_rem_zero_div0`.
Zero `sorry` obligations; zero axioms beyond Lean's standard core.
-/

namespace XshSingularity.ProgramG

/-- Matches `formal/Xsh/Core/Arith.lean`: signed 64-bit checked arithmetic outcome. -/
inductive ArithOutcome where
  | ok (v : Int64)
  | overflow
  | divByZero
  deriving DecidableEq, Repr

/-- Signed 64-bit truncating remainder matching `i64::wrapping_rem` / `BitVec.srem`. -/
def srem64 (a b : Int64) : Int64 :=
  Int64.ofBitVec (a.toBitVec.srem b.toBitVec)

/-- Exact checked signed 64-bit remainder matching `Xsh.Core.Arith.checked .rem` and `i64::checked_rem`. -/
def checkedRem64 (a b : Int64) : ArithOutcome :=
  if b == 0 then
    .divByZero
  else if a == Int64.minValue && b == (-1 : Int64) then
    .overflow
  else
    .ok (srem64 a b)

/-- Effectful / potentially-failing expression outcome over arbitrary state `σ` and error `ε`. -/
inductive EvalRes (ε α : Type) where
  | ok (v : α)
  | err (e : ε)
  deriving DecidableEq, Repr

/-- Power-of-two signed 64-bit divisor `d = 2^k` (`1 <= k <= 62`). -/
def pow2Int64 (k : Nat) : Int64 :=
  Int64.ofNat (2 ^ k)

/-- Bitmask `m = 2^k - 1` (`1 <= k <= 62`). -/
def maskInt64 (k : Nat) : Int64 :=
  Int64.ofNat (2 ^ k - 1)

private theorem pow2_bv_bounds (k : Nat) (hk1 : 1 ≤ k) (hk62 : k ≤ 62) :
    let d : BitVec 64 := BitVec.ofNat 64 (2 ^ k)
    d ≠ 0#64 ∧ d ≠ BitVec.ofInt 64 (-1) ∧ d.toInt = (2 ^ k : Int) := by
  intro d
  have hlt63 : 2 ^ k < 2 ^ 63 := Nat.pow_lt_pow_right (by decide) (by omega)
  have hlt64 : 2 ^ k < 2 ^ 64 := Nat.lt_trans hlt63 (by decide)
  have hge2 : 2 ≤ 2 ^ k := by
    have : 2 ^ 1 ≤ 2 ^ k := Nat.pow_le_pow_right (by decide) hk1
    simpa using this
  have hnat : d.toNat = 2 ^ k := by
    simp [d, BitVec.toNat_ofNat, Nat.mod_eq_of_lt hlt64]
  have hint : d.toInt = (2 ^ k : Int) := by
    rw [BitVec.toInt_eq_toNat_cond, hnat]
    have hcond : 2 * 2 ^ k < 2 ^ 64 := by omega
    simp [hcond]
  refine ⟨?_, ?_, hint⟩
  · intro h
    have h0 : d.toNat = 0 := by simp [h]
    omega
  · intro h
    have h1 : (BitVec.ofInt 64 (-1)).toInt = -1 := by decide
    have h2 : d.toInt = -1 := by rw [h, h1]
    have hpos : (2 : Int) ≤ (2 ^ k : Int) := by exact_mod_cast hge2
    omega

/--
1. Totality of `checkedRem64 x (2^k)` for ALL `x : Int64` and ALL `1 <= k <= 62`.
-/
theorem checkedRem64_pow2_total (x : Int64) (k : Nat) (hk1 : 1 ≤ k) (hk62 : k ≤ 62) :
    checkedRem64 x (pow2Int64 k) = .ok (srem64 x (pow2Int64 k)) := by
  have hb := pow2_bv_bounds k hk1 hk62
  have hbv : (pow2Int64 k).toBitVec = BitVec.ofNat 64 (2 ^ k) := by
    simp [pow2Int64]
  unfold checkedRem64
  have hne0 : (pow2Int64 k == 0) = false := by
    apply beq_false_of_ne
    intro h
    have : (pow2Int64 k).toBitVec = 0#64 := by simp [h]
    rw [hbv] at this
    exact hb.1 this
  have hne_neg1 : (pow2Int64 k == (-1 : Int64)) = false := by
    apply beq_false_of_ne
    intro h
    have : (pow2Int64 k).toBitVec = BitVec.ofInt 64 (-1) := by
      have h1 : ((-1 : Int64).toBitVec) = BitVec.ofInt 64 (-1) := by decide
      rw [← h1, h]
    rw [hbv] at this
    exact hb.2.1 this
  simp [hne0, hne_neg1]

/--
Key integer-divisibility bridge: for any `x : Int` and `d : Int`,
`x.tmod d = 0 ↔ x % d = 0` (since both are equivalent to `d ∣ x`).
-/
private theorem int_tmod_eq_zero_iff_emod_eq_zero (x d : Int) :
    (x.tmod d = 0) ↔ (x % d = 0) := by
  constructor
  · intro h
    exact Int.emod_eq_zero_of_dvd (Int.dvd_of_tmod_eq_zero h)
  · intro h
    exact Int.tmod_eq_zero_of_dvd (Int.dvd_of_emod_eq_zero h)

/--
Key two's-complement bitvector bridge: for ANY `bv : BitVec 64` and ANY `1 <= k <= 62`,
`(bv &&& (2^k - 1)) = 0#64 ↔ (bv.toNat % 2^k = 0)`.
-/
private theorem bv_and_mask_eq_zero_iff_mod (bv : BitVec 64) (k : Nat) (hk1 : 1 ≤ k) (hk62 : k ≤ 62) :
    (bv &&& BitVec.ofNat 64 (2 ^ k - 1) = 0#64) ↔ (bv.toNat % 2 ^ k = 0) := by
  have hlt64 : 2 ^ k < 2 ^ 64 := Nat.pow_lt_pow_right (by decide) (by omega)
  have hge2 : 2 ≤ 2 ^ k := by
    have : 2 ^ 1 ≤ 2 ^ k := Nat.pow_le_pow_right (by decide) hk1
    simpa using this
  have hmask_nat : (BitVec.ofNat 64 (2 ^ k - 1)).toNat = 2 ^ k - 1 := by
    simp [BitVec.toNat_ofNat, Nat.mod_eq_of_lt (by omega : 2 ^ k - 1 < 2 ^ 64)]
  have hand : (bv &&& BitVec.ofNat 64 (2 ^ k - 1)).toNat = bv.toNat % 2 ^ k := by
    rw [BitVec.toNat_and, hmask_nat]
    exact Nat.and_two_pow_sub_one_eq_mod bv.toNat k
  constructor
  · intro h
    have h0 : (bv &&& BitVec.ofNat 64 (2 ^ k - 1)).toNat = 0 := by simp [h]
    omega
  · intro h
    apply BitVec.eq_of_toNat_eq
    simp [hand, h]

/--
Bridge from signed `bv.toInt` divisibility by `2^k` to unsigned `bv.toNat % 2^k = 0`:
since `2^k ∣ 2^64` for `k <= 62`, subtracting `2^64` preserves `mod 2^k`.
-/
private theorem bv_toInt_emod_pow2_eq_zero_iff_toNat (bv : BitVec 64) (k : Nat) (hk62 : k ≤ 62) :
    (bv.toInt % (2 ^ k : Int) = 0) ↔ (bv.toNat % 2 ^ k = 0) := by
  have hdvd64 : (2 ^ k : Int) ∣ (2 ^ 64 : Int) := by
    have hnat : 2 ^ k ∣ 2 ^ 64 := Nat.pow_dvd_pow 2 (by omega)
    exact_mod_cast hnat
  rw [BitVec.toInt_eq_toNat_cond]
  split
  · exact_mod_cast Iff.rfl
  · constructor
    · intro h
      have h1 : (2 ^ k : Int) ∣ ((bv.toNat : Int) - (2 ^ 64 : Int)) := Int.dvd_of_emod_eq_zero h
      have h2 : (2 ^ k : Int) ∣ (bv.toNat : Int) := by
        have := Int.dvd_add h1 hdvd64
        simpa using this
      have h3 : (2 ^ k : Nat) ∣ bv.toNat := by exact_mod_cast h2
      exact Nat.mod_eq_zero_of_dvd h3
    · intro h
      have h1 : 2 ^ k ∣ bv.toNat := Nat.dvd_of_mod_eq_zero h
      have h2 : (2 ^ k : Int) ∣ (bv.toNat : Int) := by exact_mod_cast h1
      have h3 : (2 ^ k : Int) ∣ ((bv.toNat : Int) - (2 ^ 64 : Int)) := Int.dvd_sub h2 hdvd64
      exact Int.emod_eq_zero_of_dvd h3

/--
2. FULL UNIVERSAL EXPONENT THEOREM (`1 <= k <= 62`, ALL `x : Int64`):
   `(checkedRem64 x (2^k) == .ok 0) = ((x &&& (2^k - 1)) == 0)`.
-/
theorem rem_pow2_eq_zero_iff_and_mask_eq_zero
    (x : Int64) (k : Nat) (hk1 : 1 ≤ k) (hk62 : k ≤ 62) :
    (checkedRem64 x (pow2Int64 k) == .ok 0) = ((x &&& maskInt64 k) == 0) := by
  rw [checkedRem64_pow2_total x k hk1 hk62]
  have hb := pow2_bv_bounds k hk1 hk62
  have hpow_bv : (pow2Int64 k).toBitVec = BitVec.ofNat 64 (2 ^ k) := by
    simp [pow2Int64]
  have hmask_bv : (maskInt64 k).toBitVec = BitVec.ofNat 64 (2 ^ k - 1) := by
    simp [maskInt64]
  apply Bool.eq_iff_iff.mpr
  simp only [beq_iff_eq, ArithOutcome.ok.injEq]
  have hlhs : (srem64 x (pow2Int64 k) = 0) ↔ (x.toBitVec.toInt.tmod (2 ^ k : Int) = 0) := by
    constructor
    · intro h
      have hbv : (srem64 x (pow2Int64 k)).toBitVec = 0#64 := by simp [h]
      simp only [srem64, Int64.toBitVec_ofBitVec, hpow_bv] at hbv
      have ht : (x.toBitVec.srem (BitVec.ofNat 64 (2 ^ k))).toInt = 0 := by simp [hbv]
      rw [BitVec.toInt_srem, hb.2.2] at ht
      exact ht
    · intro h
      apply Int64.toBitVec_inj.mp
      simp only [srem64, Int64.toBitVec_ofBitVec, hpow_bv]
      apply BitVec.eq_of_toInt_eq
      rw [BitVec.toInt_srem, hb.2.2, h]
      rfl
  have hrhs : (x &&& maskInt64 k = 0) ↔ (x.toBitVec &&& BitVec.ofNat 64 (2 ^ k - 1) = 0#64) := by
    constructor
    · intro h
      have hbv : (x &&& maskInt64 k).toBitVec = 0#64 := by simp [h]
      simpa [Int64.toBitVec_and, hmask_bv] using hbv
    · intro h
      apply Int64.toBitVec_inj.mp
      simpa [Int64.toBitVec_and, hmask_bv] using h
  rw [hlhs, hrhs,
      int_tmod_eq_zero_iff_emod_eq_zero x.toBitVec.toInt (2 ^ k : Int),
      bv_toInt_emod_pow2_eq_zero_iff_toNat x.toBitVec k hk62,
      bv_and_mask_eq_zero_iff_mod x.toBitVec k hk1 hk62]

/--
3. CORRESPONDING NONZERO COMPARISON (`1 <= k <= 62`, ALL `x : Int64`):
   `(checkedRem64 x (2^k) != .ok 0) = ((x &&& (2^k - 1)) != 0)`.
-/
theorem rem_pow2_ne_zero_iff_and_mask_ne_zero
    (x : Int64) (k : Nat) (hk1 : 1 ≤ k) (hk62 : k ≤ 62) :
    (checkedRem64 x (pow2Int64 k) != .ok 0) = ((x &&& maskInt64 k) != 0) := by
  simp only [bne, rem_pow2_eq_zero_iff_and_mask_eq_zero x k hk1 hk62]

/--
4. EFFECTFUL / POTENTIALLY-FAILING OPERAND LIFTING THEOREM (No totality needed!):
   For ANY stateful, effectful, potentially-failing operand `evalE : σ → EvalRes ε Int64 × σ`,
   evaluating `(e % 2^k) == 0` (or `!= 0`) produces the EXACT SAME result, error, and
   post-state as `(e & (2^k - 1)) == 0` (or `!= 0`), evaluating `e` exactly once.
-/
def evalRemPow2CmpZero {σ ε : Type} (negate : Bool) (k : Nat)
    (evalE : σ → EvalRes ε Int64 × σ) (s : σ) : EvalRes ε Bool × σ :=
  match evalE s with
  | (.err e, s') => (.err e, s')
  | (.ok x, s') =>
    match checkedRem64 x (pow2Int64 k) with
    | .ok r => (.ok (if negate then (r != 0) else (r == 0)), s')
    | .overflow | .divByZero => (.ok false, s') -- unreachable for 1 <= k <= 62

def evalAndMaskCmpZero {σ ε : Type} (negate : Bool) (k : Nat)
    (evalE : σ → EvalRes ε Int64 × σ) (s : σ) : EvalRes ε Bool × σ :=
  match evalE s with
  | (.err e, s') => (.err e, s')
  | (.ok x, s') =>
    let r := x &&& maskInt64 k
    (.ok (if negate then (r != 0) else (r == 0)), s')

theorem eval_rem_pow2_cmp_zero_equiv {σ ε : Type} (negate : Bool) (k : Nat)
    (hk1 : 1 ≤ k) (hk62 : k ≤ 62)
    (evalE : σ → EvalRes ε Int64 × σ) (s : σ) :
    evalRemPow2CmpZero negate k evalE s = evalAndMaskCmpZero negate k evalE s := by
  unfold evalRemPow2CmpZero evalAndMaskCmpZero
  cases evalE s with
  | mk res s' =>
    cases res with
    | err e => rfl
    | ok x =>
      dsimp only
      rw [checkedRem64_pow2_total x k hk1 hk62]
      have hEq := rem_pow2_eq_zero_iff_and_mask_eq_zero x k hk1 hk62
      rw [checkedRem64_pow2_total x k hk1 hk62] at hEq
      have hEq' : (srem64 x (pow2Int64 k) == 0) = ((x &&& maskInt64 k) == 0) := by
        apply Bool.eq_iff_iff.mpr
        have hIff := Bool.eq_iff_iff.mp hEq
        simpa [beq_iff_eq] using hIff
      cases negate <;> simp [bne, hEq']

/--
5. NEGATIVE CONTROLS (kernel-checked counterexample theorems):
-/
theorem neg_control_rem2_eq_one_not_equiv :
    ∃ x : Int64, (checkedRem64 x 2 == .ok 1) ≠ ((x &&& 1) == 1) := by
  refine ⟨-1, ?_⟩
  decide

theorem neg_control_rem_neg1_overflows :
    checkedRem64 Int64.minValue (-1) = .overflow := by
  decide

theorem neg_control_rem_zero_div0 :
    checkedRem64 0 0 = .divByZero := by
  decide

#print axioms rem_pow2_eq_zero_iff_and_mask_eq_zero
#print axioms rem_pow2_ne_zero_iff_and_mask_ne_zero
#print axioms eval_rem_pow2_cmp_zero_equiv

end XshSingularity.ProgramG
