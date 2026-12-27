import ColumnRows
import OwnershipV2

namespace Lab111
open Lab100

/-- Narrow mathematical typed row-edit adapter, not an actual runtime. -/
inductive Edit (σ : List Type) where
  | append (r : Row σ)
  | replace (i : Nat) (r : Row σ)

def replaceCols : (σ : List Type) → Columns σ → Nat → Row σ → Columns σ
  | [], _, _, _ => PUnit.unit
  | _ :: σ, c, i, r => (c.1.set i r.1, replaceCols σ c.2 i r.2)

def editRows {σ : List Type} (rows : List (Row σ)) : Edit σ → Option (List (Row σ))
  | .append r => some (rows ++ [r])
  | .replace i r => if i < rows.length then some (rows.set i r) else none

def editTable {σ : List Type} (t : Table σ) : Edit σ → Option (Table σ)
  | .append r => append t r
  | .replace i r =>
    if t.valid && decide (i < t.count)
      then some ⟨t.count, replaceCols σ t.columns i r⟩ else none

theorem replaceCols_transpose {σ : List Type} (rows : List (Row σ)) (i : Nat) (r : Row σ) :
    replaceCols σ (transpose σ rows) i r = transpose σ (rows.set i r) := by
  induction σ with
  | nil => rfl
  | cons α σ ih =>
    simp [replaceCols, transpose, List.map_set, ih]

theorem replaceCols_valid {σ : List Type} (n : Nat) (c : Columns σ) (i : Nat) (r : Row σ)
    (hv : validCols σ n c = true) :
    validCols σ n (replaceCols σ c i r) = true := by
  induction σ with
  | nil => rfl
  | cons α σ ih =>
    have hd := of_decide_eq_true (Bool.and_eq_true_iff.mp hv).1
    simp [replaceCols, validCols, hd, ih c.2 r.2 (Bool.and_eq_true_iff.mp hv).2]

theorem edit_agrees {σ : List Type} (rows : List (Row σ)) (edit : Edit σ) :
    editTable (ofRows rows) edit = (editRows rows edit).map ofRows := by
  cases edit with
  | append r => exact append_transpose rows r
  | replace i r =>
    unfold editTable editRows
    rw [transpose_valid]
    by_cases hi : i < rows.length
    · simp [ofRows, hi, replaceCols_transpose]
    · simp [ofRows, hi]

theorem edit_valid {σ : List Type} (t out : Table σ) (edit : Edit σ)
    (hv : t.valid = true) (he : editTable t edit = some out) :
    out.valid = true := by
  cases edit with
  | append r =>
    obtain ⟨result, hr, hvalid, _, _, _⟩ := append_valid_result t r hv
    change append t r = some out at he
    have eq : result = out := Option.some.inj (hr.symm.trans he)
    subst result
    exact hvalid
  | replace i r =>
    by_cases hi : i < t.count
    · simp [editTable, hv, hi] at he
      subst out
      exact replaceCols_valid t.count t.columns i r hv
    · simp [editTable, hv, hi] at he

theorem checkRhs_all_ok {V E : Type} (value : V) (checks : List (Except E Unit))
    (h : ∀ item ∈ checks, item = .ok ()) :
    Ownership.checkRhs value checks = .ok value := by
  induction checks with
  | nil => rfl
  | cons c cs ih =>
    have hc := h c (by simp)
    have ht : ∀ item ∈ cs, item = .ok () := fun item hm => h item (by simp [hm])
    rw [hc]
    exact ih ht

/-- Pure prepare; validated owner, table/index, then ordered precomputed check
    results. No effects or intermediate heap publications in this function. -/
def prepare {σ : List Type} {E : Type}
    (h : Ownership.Heap (Table σ)) (owner : Ownership.Ref)
    (edit : Edit σ) (missing invalid : E) (checks : List (Except E Unit)) :
    Except E (Table σ) :=
  match Ownership.read h owner with
  | none => .error missing
  | some t =>
    match editTable t edit with
    | none => .error invalid
    | some out => Ownership.checkRhs out checks

theorem prepare_edit {σ : List Type} {E : Type}
    (h : Ownership.Heap (Table σ)) (owner : Ownership.Ref)
    (rows out : List (Row σ)) (edit : Edit σ) (missing invalid : E)
    (checks : List (Except E Unit))
    (ho : Ownership.read h owner = some (ofRows rows))
    (he : editRows rows edit = some out) :
    prepare h owner edit missing invalid checks = Ownership.checkRhs (ofRows out) checks := by
  simp [prepare, ho, edit_agrees, he]

/-- Use exact imported demand and heap reads, not equality on lossy projection. -/
def materialize {σ : List Type} (h : Ownership.Heap (Table σ))
    (owner : Ownership.Ref) (ids : List Nat) : Option (List (Row σ)) :=
  (Ownership.read h owner).bind (fun t => demand t ids)

theorem materialize_written {σ : List Type} (h : Ownership.Heap (Table σ))
    (address : Nat) (owner : Ownership.Ref) (rows : List (Row σ)) (ids : List Nat) :
    materialize (Ownership.write address (Ownership.revised owner (ofRows rows)) h)
      ⟨address, owner.version + 1⟩ ids = select (fun i => rows[i]?) ids := by
  have hr : Ownership.read (Ownership.write address (Ownership.revised owner (ofRows rows)) h)
      ⟨address, owner.version + 1⟩ = some (ofRows rows) :=
    Ownership.owner_reads_written h address (Ownership.revised owner (ofRows rows))
  rw [materialize, hr]
  exact demand_transpose rows ids

theorem materialize_other {σ : List Type} (h : Ownership.Heap (Table σ))
    (a : Nat) (cell : Ownership.Cell (Table σ)) (ref : Ownership.Ref)
    (ids : List Nat) (different : ref.address ≠ a) :
    materialize (Ownership.write a cell h) ref ids = materialize h ref ids := by
  simp [materialize, Ownership.read_write_other h a cell ref different]

/-- Certificate output: exact pre-existing heap observation plus every ordered
    demand from the updated owner and every retained/deferred observer. -/
structure SuccessContract {σ : List Type} {E : Type}
    (h : Ownership.Heap (Table σ)) (owner : Ownership.Ref) (fresh : Nat)
    (live : Ownership.Reachable) (rhs : Except E (Table σ)) (out : List (Row σ)) : Prop where
  freshExact : Ownership.commitFresh h owner fresh rhs =
    .success (Ownership.write fresh (Ownership.revised owner (ofRows out)) h)
      ⟨fresh, owner.version + 1⟩
  reuseExact : Ownership.commitReuse h owner rhs =
    .success (Ownership.write owner.address (Ownership.revised owner (ofRows out)) h)
      ⟨owner.address, owner.version + 1⟩
  observationExact : Ownership.observe (Ownership.commitFresh h owner fresh rhs) live =
    Ownership.observe (Ownership.commitReuse h owner rhs) live
  validTable : (ofRows out).valid = true
  ownerDemands : ∀ ids,
    materialize (Ownership.write fresh (Ownership.revised owner (ofRows out)) h)
      ⟨fresh, owner.version + 1⟩ ids = select (fun i => out[i]?) ids ∧
    materialize (Ownership.write owner.address (Ownership.revised owner (ofRows out)) h)
      ⟨owner.address, owner.version + 1⟩ ids = select (fun i => out[i]?) ids
  otherDemands : ∀ ref ∈ Ownership.roots live, ∀ ids,
    materialize (Ownership.write fresh (Ownership.revised owner (ofRows out)) h)
      ref ids = materialize h ref ids ∧
    materialize (Ownership.write owner.address (Ownership.revised owner (ofRows out)) h)
      ref ids = materialize h ref ids

/-- The actual imported column and ownership theorem composition. -/
theorem composed_success {σ : List Type} {E : Type}
    (h : Ownership.Heap (Table σ)) (owner : Ownership.Ref) (fresh : Nat)
    (live : Ownership.Reachable) (rows out : List (Row σ)) (edit : Edit σ)
    (missing invalid : E) (checks : List (Except E Unit))
    (ho : Ownership.read h owner = some (ofRows rows))
    (he : editRows rows edit = some out)
    (hc : ∀ item ∈ checks, item = .ok ())
    (absent : Ownership.lookup fresh h = none)
    (valid : Ownership.ValidRoots h live)
    (exclusive : Ownership.Exclusive owner live) :
    SuccessContract h owner fresh live (prepare h owner edit missing invalid checks) out := by
  have hr := prepare_edit h owner rows out edit missing invalid checks ho he
  rw [checkRhs_all_ok (ofRows out) checks hc] at hr
  refine ⟨?_, ?_, ?_, transpose_valid out, ?_, ?_⟩
  · rw [hr]; rfl
  · rw [hr]; rfl
  · exact Ownership.ownership_observational_equality h owner fresh live _ absent valid exclusive
  · intro ids
    exact ⟨materialize_written h fresh owner out ids,
      materialize_written h owner.address owner out ids⟩
  · intro ref hm ids
    exact ⟨materialize_other h fresh _ ref ids
      (Ownership.fresh_not_reachable h fresh live absent valid ref hm),
      materialize_other h owner.address _ ref ids (exclusive ref hm)⟩

structure FailureContract {σ : List Type} {E : Type}
    (h : Ownership.Heap (Table σ)) (owner : Ownership.Ref) (fresh : Nat)
    (live : Ownership.Reachable) (rhs : Except E (Table σ)) (err : E) : Prop where
  freshExact : Ownership.commitFresh h owner fresh rhs = .failed err h owner
  reuseExact : Ownership.commitReuse h owner rhs = .failed err h owner
  freshPublished : (Ownership.observe (Ownership.commitFresh h owner fresh rhs) live).published = false
  reusePublished : (Ownership.observe (Ownership.commitReuse h owner rhs) live).published = false
  freshOwnerValue : (Ownership.observe (Ownership.commitFresh h owner fresh rhs) live).ownerValue =
    Ownership.read h owner
  reuseOwnerValue : (Ownership.observe (Ownership.commitReuse h owner rhs) live).ownerValue =
    Ownership.read h owner
  sameObservation : Ownership.observe (Ownership.commitFresh h owner fresh rhs) live =
    Ownership.observe (Ownership.commitReuse h owner rhs) live

theorem failure_no_publication {σ : List Type} {E : Type}
    (h : Ownership.Heap (Table σ)) (owner : Ownership.Ref) (fresh : Nat)
    (live : Ownership.Reachable) (rhs : Except E (Table σ)) (err : E)
    (he : rhs = .error err) : FailureContract h owner fresh live rhs err := by
  subst rhs
  exact ⟨rfl, rfl, rfl, rfl, rfl, rfl, rfl⟩

/-- First failed semantic check leaves original full heap and old owner, no pub. -/
theorem composed_first_failure {σ : List Type} {E : Type}
    (h : Ownership.Heap (Table σ)) (owner : Ownership.Ref) (fresh : Nat)
    (live : Ownership.Reachable) (rows out : List (Row σ)) (edit : Edit σ)
    (missing invalid err : E) (prior later : List (Except E Unit))
    (ho : Ownership.read h owner = some (ofRows rows))
    (he : editRows rows edit = some out)
    (hc : ∀ item ∈ prior, item = .ok ()) :
    FailureContract h owner fresh live
      (prepare h owner edit missing invalid (prior ++ .error err :: later)) err := by
  apply failure_no_publication
  rw [prepare_edit h owner rows out edit missing invalid _ ho he]
  exact Ownership.first_semantic_failure (ofRows out) err prior later hc

theorem invalid_edit_no_publication {σ : List Type} {E : Type}
    (h : Ownership.Heap (Table σ)) (owner : Ownership.Ref) (fresh : Nat)
    (live : Ownership.Reachable) (t : Table σ) (edit : Edit σ)
    (missing invalid : E) (checks : List (Except E Unit))
    (ho : Ownership.read h owner = some t) (he : editTable t edit = none) :
    FailureContract h owner fresh live (prepare h owner edit missing invalid checks) invalid := by
  apply failure_no_publication
  simp [prepare, ho, he]

theorem missing_owner_no_publication {σ : List Type} {E : Type}
    (h : Ownership.Heap (Table σ)) (owner : Ownership.Ref) (fresh : Nat)
    (live : Ownership.Reachable) (edit : Edit σ)
    (missing invalid : E) (checks : List (Except E Unit))
    (ho : Ownership.read h owner = none) :
    FailureContract h owner fresh live (prepare h owner edit missing invalid checks) missing := by
  apply failure_no_publication
  simp [prepare, ho]

-- Concrete heterogeneous fixture, original imported LAB100 r0/r1/r2.
inductive Fault where
  | missing | invalid | first | later
  deriving DecidableEq, Repr

def heap : Ownership.Heap (Table Schema) :=
  [(1,⟨7,ofRows [r0,r1]⟩), (2,⟨4,ofRows [r2]⟩)]
def owner : Ownership.Ref := ⟨1,7⟩
def otherRef : Ownership.Ref := ⟨2,4⟩
def freshRef : Ownership.Ref := ⟨3,8⟩
def reuseRef : Ownership.Ref := ⟨1,8⟩
def live : Ownership.Reachable := ⟨[otherRef],[otherRef]⟩

theorem liveValid : Ownership.ValidRoots heap live := by
  intro r hr
  simp [Ownership.roots, live] at hr
  subst r
  exact ⟨ofRows [r2], rfl⟩

theorem liveExclusive : Ownership.Exclusive owner live := by
  intro r hr
  simp [Ownership.roots, live] at hr
  subst r
  decide

def appended := Ownership.revised owner (ofRows [r0,r1,r2])
def replaced := Ownership.revised owner (ofRows [r2,r1])

theorem append_composed_fixture :
    SuccessContract heap owner 3 live (prepare heap owner (.append r2) Fault.missing Fault.invalid [])
      [r0,r1,r2] :=
  composed_success heap owner 3 live [r0,r1] [r0,r1,r2] (.append r2)
    Fault.missing Fault.invalid [] rfl rfl (by simp) rfl liveValid liveExclusive

theorem replace_composed_fixture :
    SuccessContract heap owner 3 live (prepare heap owner (.replace 0 r2) Fault.missing Fault.invalid [])
      [r2,r1] :=
  composed_success heap owner 3 live [r0,r1] [r2,r1] (.replace 0 r2)
    Fault.missing Fault.invalid [] rfl rfl (by simp) rfl liveValid liveExclusive

example : materialize (Ownership.write 3 appended heap) freshRef [2,0,2,1] = some [r2,r0,r2,r1] := rfl
example : materialize (Ownership.write 1 appended heap) reuseRef [2,0,2,1] = some [r2,r0,r2,r1] := rfl
example : materialize (Ownership.write 3 replaced heap) freshRef [1,0,1] = some [r1,r2,r1] := rfl
example : materialize (Ownership.write 1 replaced heap) reuseRef [1,0,1] = some [r1,r2,r1] := rfl
example : materialize (Ownership.write 3 replaced heap) otherRef [0,0] = some [r2,r2] := rfl
example : materialize (Ownership.write 1 replaced heap) otherRef [0,0] = some [r2,r2] := rfl
example : materialize (Ownership.write 1 replaced heap) reuseRef [2] = none := rfl

-- Wrong replacement position preserves table length but not the demanded row.
def wrongPosition := Ownership.revised owner (ofRows [r0,r2])
example : materialize (Ownership.write 1 wrongPosition heap) reuseRef [0] = some [r0] := rfl
example : materialize (Ownership.write 1 replaced heap) reuseRef [0] = some [r2] := rfl
example : materialize (Ownership.write 1 wrongPosition heap) reuseRef [0] ≠
    materialize (Ownership.write 1 replaced heap) reuseRef [0] := by
  change (some [r0] : Option (List (Row Schema))) ≠ some [r2]
  intro h
  have e := (List.cons.inj (Option.some.inj h)).1
  have nameEq : ("same" : String) = "last" :=
    congrArg (cell (.head : Field Schema String)) e
  exact (by decide : ("same" : String) ≠ "last") nameEq

def alignedThree : Ownership.Heap (Table Schema) := [(1,⟨7,ofRows [r0,r1,r2]⟩)]
def misalignedThree : Ownership.Heap (Table Schema) := [(1,⟨7,misordered⟩)]
example : misordered.valid = true := by decide
example : materialize alignedThree owner [0] = some [r0] := rfl
example : materialize misalignedThree owner [0] ≠ materialize alignedThree owner [0] := by
  change (some [("same",9,false,none,Place.section 2,PUnit.unit)] : Option (List (Row Schema))) ≠ some [r0]
  intro h
  have e := (List.cons.inj (Option.some.inj h)).1
  have valueEq : (9 : Int) = -7 := congrArg (cell (.tail .head : Field Schema Int)) e
  exact (by decide : (9 : Int) ≠ -7) valueEq

-- Retained or deferred reference at original physical address prevents reuse.
def retainedAlias : Ownership.Reachable := ⟨[owner],[]⟩
def deferredAlias : Ownership.Reachable := ⟨[],[owner]⟩
example : ¬ Ownership.Exclusive owner retainedAlias := by
  intro h
  exact (h owner (by simp [Ownership.roots, retainedAlias])) rfl
example : ¬ Ownership.Exclusive owner deferredAlias := by
  intro h
  exact (h owner (by simp [Ownership.roots, deferredAlias])) rfl
example : materialize (Ownership.write 3 replaced heap) owner [0] = some [r0] := rfl
example : materialize (Ownership.write 1 replaced heap) owner [0] = none := rfl
example : materialize (Ownership.write 3 replaced heap) owner [0] ≠
    materialize (Ownership.write 1 replaced heap) owner [0] := by
  intro h
  have e : true = false := congrArg Option.isSome h
  contradiction

theorem ordered_failure_fixture :
    FailureContract heap owner 3 live
      (prepare heap owner (.append r2) Fault.missing Fault.invalid
        [.ok (), .error Fault.first, .error Fault.later]) Fault.first :=
  composed_first_failure heap owner 3 live [r0,r1] [r0,r1,r2] (.append r2)
    Fault.missing Fault.invalid Fault.first [.ok ()] [.error Fault.later] rfl rfl (by simp)

example : FailureContract heap owner 3 live
    (prepare heap owner (.replace 2 r2) Fault.missing Fault.invalid []) Fault.invalid :=
  invalid_edit_no_publication heap owner 3 live (ofRows [r0,r1]) (.replace 2 r2)
    Fault.missing Fault.invalid [] rfl rfl

def raggedHeap : Ownership.Heap (Table Schema) := [(1,⟨7,ragged⟩)]
example : FailureContract raggedHeap owner 3 live
    (prepare raggedHeap owner (.append r2) Fault.missing Fault.invalid []) Fault.invalid :=
  invalid_edit_no_publication raggedHeap owner 3 live ragged (.append r2)
    Fault.missing Fault.invalid [] rfl rfl

example : FailureContract ([] : Ownership.Heap (Table Schema)) owner 3 live
    (prepare [] owner (.append r2) Fault.missing Fault.invalid []) Fault.missing :=
  missing_owner_no_publication [] owner 3 live (.append r2)
    Fault.missing Fault.invalid [] rfl

-- Zero-field schema preserves row count and checked position despite no cells.
example : editTable (ofRows emptySchemaRows) (.append PUnit.unit) =
    some (ofRows (emptySchemaRows ++ [PUnit.unit])) := rfl
example : editTable (ofRows emptySchemaRows) (.replace 2 PUnit.unit) = none := rfl

#print axioms replaceCols_transpose
#print axioms replaceCols_valid
#print axioms edit_agrees
#print axioms edit_valid
#print axioms composed_success
#print axioms composed_first_failure
#print axioms invalid_edit_no_publication
#print axioms missing_owner_no_publication
#print axioms append_composed_fixture
#print axioms replace_composed_fixture
#print axioms ordered_failure_fixture

end Lab111
