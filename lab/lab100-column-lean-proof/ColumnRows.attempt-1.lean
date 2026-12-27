import Std

namespace Lab100
universe u

/-- A compile-time heterogeneous field schema, in declared positional order. -/
def Row : List (Type u) → Type u
  | [] => PUnit
  | α :: σ => α × Row σ

def Columns : List (Type u) → Type u
  | [] => PUnit
  | α :: σ => List α × Columns σ

structure Table (σ : List (Type u)) where
  count : Nat
  columns : Columns σ

inductive Field : List (Type u) → Type u → Type (u + 1)
  | head {α : Type u} {σ : List (Type u)} : Field (α :: σ) α
  | tail {α β : Type u} {σ : List (Type u)} : Field σ α → Field (β :: σ) α

def cell : {σ : List (Type u)} → {α : Type u} → Field σ α → Row σ → α
  | _, _, .head, r => r.1
  | _, _, .tail f, r => cell f r.2

def column : {σ : List (Type u)} → {α : Type u} → Field σ α → Columns σ → List α
  | _, _, .head, c => c.1
  | _, _, .tail f, c => column f c.2

def transpose : (σ : List (Type u)) → List (Row σ) → Columns σ
  | [], _ => PUnit.unit
  | _ :: σ, rows => (rows.map Prod.fst, transpose σ (rows.map Prod.snd))

def validCols : (σ : List (Type u)) → Nat → Columns σ → Bool
  | [], _, _ => true
  | _ :: σ, n, c => decide (c.1.length = n) && validCols σ n c.2

def Table.valid {σ : List (Type u)} (t : Table σ) : Bool :=
  validCols σ t.count t.columns

def ofRows {σ : List (Type u)} (rows : List (Row σ)) : Table σ :=
  ⟨rows.length, transpose σ rows⟩

def readCols : (σ : List (Type u)) → Columns σ → Nat → Option (Row σ)
  | [], _, _ => some PUnit.unit
  | _ :: σ, c, i => do
    let h ← c.1[i]?
    let t ← readCols σ c.2 i
    pure (h, t)

def read {σ : List (Type u)} (t : Table σ) (i : Nat) : Option (Row σ) :=
  if t.valid && decide (i < t.count) then readCols σ t.columns i else none

def appendCols : (σ : List (Type u)) → Columns σ → Row σ → Columns σ
  | [], _, _ => PUnit.unit
  | _ :: σ, c, r => (c.1 ++ [r.1], appendCols σ c.2 r.2)

def append {σ : List (Type u)} (t : Table σ) (r : Row σ) : Option (Table σ) :=
  if t.valid then some ⟨t.count + 1, appendCols σ t.columns r⟩ else none

/-- Preserve requested order and multiplicity; no partial value on failure. -/
def select {α : Type u} (f : Nat → Option α) : List Nat → Option (List α)
  | [] => some []
  | i :: is => do
    let x ← f i
    let xs ← select f is
    pure (x :: xs)

def demand {σ : List (Type u)} (t : Table σ) (is : List Nat) : Option (List (Row σ)) :=
  if t.valid then select (read t) is else none

theorem transpose_valid {σ : List (Type u)} (rows : List (Row σ)) :
    (ofRows rows).valid = true := by
  unfold ofRows Table.valid
  induction σ with
  | nil => rfl
  | cons α σ ih =>
    simp [transpose, validCols, ih (rows.map Prod.snd)]

theorem column_transpose {σ : List (Type u)} {α : Type u}
    (f : Field σ α) (rows : List (Row σ)) :
    column f (transpose σ rows) = rows.map (cell f) := by
  induction f with
  | head => rfl
  | tail f ih =>
    simp [transpose, column, cell, ih, List.map_map, Function.comp_def]

theorem readCols_transpose_some {σ : List (Type u)} (rows : List (Row σ))
    {i : Nat} {r : Row σ} (h : rows[i]? = some r) :
    readCols σ (transpose σ rows) i = some r := by
  induction σ with
  | nil => cases r; rfl
  | cons α σ ih =>
    have ht : (rows.map Prod.snd)[i]? = some r.2 := by
      simp [List.getElem?_map, h]
    have hh : (rows.map Prod.fst)[i]? = some r.1 := by
      simp [List.getElem?_map, h]
    unfold transpose readCols
    rw [hh, ih _ ht]
    rfl

/-- Full product reconstruction for all indices (including refusal out of range). -/
theorem read_transpose {σ : List (Type u)} (rows : List (Row σ)) (i : Nat) :
    read (ofRows rows) i = rows[i]? := by
  unfold read
  rw [transpose_valid]
  by_cases hi : i < rows.length
  · have ho : i < (ofRows rows).count := hi
    simp only [true_and, ho, decide_true, ite_true]
    exact readCols_transpose_some rows (List.getElem?_eq_getElem hi)
  · have ho : ¬ i < (ofRows rows).count := hi
    simp only [true_and, ho, decide_false, ite_false]
    exact (List.getElem?_eq_none (Nat.le_of_not_gt hi)).symm

theorem valid_column_length {σ : List (Type u)} {α : Type u}
    (f : Field σ α) (n : Nat) (c : Columns σ)
    (hv : validCols σ n c = true) : (column f c).length = n := by
  induction f with
  | head => simpa [validCols, column] using (Bool.and_eq_true.mp hv).1
  | tail f ih => exact ih _ (Bool.and_eq_true.mp hv).2

theorem readCols_valid_some {σ : List (Type u)} (c : Columns σ) {n i : Nat}
    (hv : validCols σ n c = true) (hi : i < n) :
    ∃ r, readCols σ c i = some r := by
  induction σ with
  | nil => exact ⟨PUnit.unit, rfl⟩
  | cons α σ ih =>
    have hd : c.1.length = n := of_decide_eq_true (Bool.and_eq_true.mp hv).1
    have hidx : i < c.1.length := hd ▸ hi
    obtain ⟨r, hr⟩ := ih c.2 (Bool.and_eq_true.mp hv).2
    refine ⟨(c.1[i], r), ?_⟩
    unfold readCols
    rw [List.getElem?_eq_getElem hidx, hr]
    rfl

theorem valid_index_some {σ : List (Type u)} (t : Table σ) {i : Nat}
    (hv : t.valid = true) (hi : i < t.count) : ∃ r, read t i = some r := by
  simp only [read, hv, true_and, hi, decide_true, ite_true]
  exact readCols_valid_some t.columns hv hi

theorem invalid_index_none {σ : List (Type u)} (t : Table σ) {i : Nat}
    (hi : t.count ≤ i) : read t i = none := by
  simp [read, Nat.not_lt.mpr hi]

theorem ragged_read_none {σ : List (Type u)} (t : Table σ) (i : Nat)
    (hv : t.valid = false) : read t i = none := by simp [read, hv]

theorem append_transpose_cols {σ : List (Type u)} (rows : List (Row σ)) (r : Row σ) :
    appendCols σ (transpose σ rows) r = transpose σ (rows ++ [r]) := by
  induction σ with
  | nil => rfl
  | cons α σ ih =>
    simp [appendCols, transpose, List.map_append, ih]

theorem append_transpose {σ : List (Type u)} (rows : List (Row σ)) (r : Row σ) :
    append (ofRows rows) r = some (ofRows (rows ++ [r])) := by
  simp only [append, transpose_valid, ite_true, ofRows, List.length_append, List.length_cons,
    List.length_nil, Nat.zero_add, append_transpose_cols]

theorem appendCols_valid {σ : List (Type u)} (n : Nat) (c : Columns σ) (r : Row σ)
    (hv : validCols σ n c = true) :
    validCols σ (n + 1) (appendCols σ c r) = true := by
  induction σ with
  | nil => rfl
  | cons α σ ih =>
    have hd : c.1.length = n := of_decide_eq_true (Bool.and_eq_true.mp hv).1
    simp [appendCols, validCols, hd, ih n c.2 r.2 (Bool.and_eq_true.mp hv).2]

theorem append_column {σ : List (Type u)} {α : Type u} (f : Field σ α)
    (c : Columns σ) (r : Row σ) :
    column f (appendCols σ c r) = column f c ++ [cell f r] := by
  induction f with
  | head => rfl
  | tail f ih => exact ih c.2 r.2

theorem appendCols_old {σ : List (Type u)} (c : Columns σ) (r : Row σ)
    {n i : Nat} (hv : validCols σ n c = true) (hi : i < n) :
    readCols σ (appendCols σ c r) i = readCols σ c i := by
  induction σ with
  | nil => rfl
  | cons α σ ih =>
    have hd : c.1.length = n := of_decide_eq_true (Bool.and_eq_true.mp hv).1
    have ht : i < c.1.length := hd ▸ hi
    unfold appendCols
    simp only [readCols, List.getElem?_append_left ht, ih c.2 r.2 (Bool.and_eq_true.mp hv).2]

theorem appendCols_new {σ : List (Type u)} (c : Columns σ) (r : Row σ)
    {n : Nat} (hv : validCols σ n c = true) :
    readCols σ (appendCols σ c r) n = some r := by
  induction σ with
  | nil => cases r; rfl
  | cons α σ ih =>
    have hd : c.1.length = n := of_decide_eq_true (Bool.and_eq_true.mp hv).1
    unfold appendCols readCols
    rw [List.getElem?_append_right (by omega), hd, Nat.sub_self, ih c.2 r.2 (Bool.and_eq_true.mp hv).2]
    rfl

theorem append_valid_result {σ : List (Type u)} (t : Table σ) (r : Row σ)
    (hv : t.valid = true) :
    ∃ out, append t r = some out ∧ out.valid = true ∧
      out.count = t.count + 1 ∧
      (∀ i, i < t.count → read out i = read t i) ∧ read out t.count = some r := by
  let out : Table σ := ⟨t.count + 1, appendCols σ t.columns r⟩
  have ho : out.valid = true := appendCols_valid t.count t.columns r hv
  refine ⟨out, by simp [append, hv, out], ho, rfl, ?_, ?_⟩
  · intro i hi
    have hi' : i < out.count := by simp [out]; omega
    simp only [read, ho, hv, true_and, hi, hi', decide_true, ite_true]
    exact appendCols_old t.columns r hv hi
  · have ht : t.count < out.count := by simp [out]
    simp only [read, ho, true_and, ht, decide_true, ite_true]
    exact appendCols_new t.columns r hv

theorem ragged_append_none {σ : List (Type u)} (t : Table σ) (r : Row σ)
    (hv : t.valid = false) : append t r = none := by simp [append, hv]

theorem select_member_none {α : Type u} (f : Nat → Option α) (is : List Nat)
    {i : Nat} (hi : i ∈ is) (hf : f i = none) : select f is = none := by
  induction is with
  | nil => simp at hi
  | cons j js ih =>
    rcases List.mem_cons.mp hi with h | h
    · subst j
      simp [select, hf]
    · simp [select, ih h]
      cases f j <;> rfl

theorem demand_transpose {σ : List (Type u)} (rows : List (Row σ)) (is : List Nat) :
    demand (ofRows rows) is = select (fun i => rows[i]?) is := by
  simp only [demand, transpose_valid, ite_true]
  congr 1
  funext i
  exact read_transpose rows i

theorem source_order_filter_transpose {σ : List (Type u)} (rows : List (Row σ))
    (keep : Nat → Bool) :
    demand (ofRows rows) ((List.range rows.length).filter keep) =
    select (fun i => rows[i]?) ((List.range rows.length).filter keep) :=
  demand_transpose rows _

theorem ragged_demand_none {σ : List (Type u)} (t : Table σ) (is : List Nat)
    (hv : t.valid = false) : demand t is = none := by simp [demand, hv]

theorem demand_out_of_range {σ : List (Type u)} (t : Table σ) (is : List Nat)
    {i : Nat} (hi : i ∈ is) (hb : t.count ≤ i) :
    demand t is = none := by
  unfold demand
  by_cases hv : t.valid = true
  · simp only [hv, ite_true]
    exact select_member_none (read t) is hi (invalid_index_none t hb)
  · simp [show t.valid = false by cases h : t.valid <;> simp_all]

-- Concrete typed donor-shaped controls: full ordered heterogeneous product,
-- not homogeneous cells or row equality projected onto just names.
inductive Place where
  | undefined
  | section (index : Nat)
  | absolute (value : Int)
  deriving DecidableEq, Repr

def Schema : List Type := [String, Int, Bool, Option Int, Place]

def r0 : Row Schema := ("same", -7, false, none, Place.section 2, PUnit.unit)
def r1 : Row Schema := ("same", 9, true, some (-5), Place.undefined, PUnit.unit)
def r2 : Row Schema := ("last", 13, false, some 0, Place.absolute 7, PUnit.unit)

-- An actual universal pointwise instantiation for heterogeneous rows.
example (i : Nat) : read (ofRows [r0, r1, r2]) i = [r0, r1, r2][i]? :=
  read_transpose _ i

example : demand (ofRows [r0,r1,r2]) [2,0,2,1] = some [r2,r0,r2,r1] := by decide
example : demand (ofRows [r0,r1,r2]) ([0,1,2].filter (· ≠ 1)) = some [r0,r2] := by decide
example : demand (ofRows [r0,r1,r2]) [2,3,0] = none := by decide
example : append (ofRows [r0,r1]) r2 = some (ofRows [r0,r1,r2]) := by
  exact append_transpose _ _

-- Same visible projected name, but the other exact fields differ.
example : cell (.head : Field Schema String) r0 = cell .head r1 := rfl
example : r0 ≠ r1 := by decide

-- Dropping an unobserved Bool can preserve name while changing full row.
def dropped : Row Schema := ("same", -7, true, none, Place.section 2, PUnit.unit)
example : cell (.head : Field Schema String) r0 = cell .head dropped := rfl
example : r0 ≠ dropped := by decide

-- Equal length alone cannot authenticate correct field alignment.
def misordered : Table Schema :=
  let good := ofRows [r0,r1,r2]
  ⟨good.count, (good.columns.1, ([9,-7,13], good.columns.2.2))⟩
example : misordered.valid = true := by decide
example : read misordered 0 ≠ read (ofRows [r0,r1,r2]) 0 := by decide

def ragged : Table Schema :=
  let good := ofRows [r0,r1,r2]
  ⟨good.count, (["same"], good.columns.2)⟩
example : ragged.valid = false := by decide
example : read ragged 0 = none := by decide
example : demand ragged [] = none := by decide
example : append ragged r0 = none := by rfl

example : demand (ofRows [r0,r1,r2]) [2,0,2] ≠ demand (ofRows [r0,r1,r2]) [0,2] := by decide

-- An empty field schema still has a real row count; no phantom rows allowed.
def emptySchemaRows : List (Row ([] : List Type)) := [PUnit.unit,PUnit.unit]
example : (ofRows emptySchemaRows).count = 2 := rfl
example : read (ofRows emptySchemaRows) 1 = some PUnit.unit := by decide
example : read (ofRows emptySchemaRows) 2 = none := by decide
example : append (ofRows emptySchemaRows) PUnit.unit =
    some (ofRows (emptySchemaRows ++ [PUnit.unit])) := append_transpose _ _

#print axioms read_transpose
#print axioms column_transpose
#print axioms append_valid_result
#print axioms append_column
#print axioms append_transpose
#print axioms demand_transpose
#print axioms source_order_filter_transpose
#print axioms demand_out_of_range
#print axioms ragged_demand_none
#print axioms ragged_append_none

end Lab100
