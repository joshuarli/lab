import Std

namespace FrameReuse

inductive Call where
  | agg (id : Nat)
  | current (id : Nat)
  deriving DecidableEq, Repr

structure Row (K : Type) where
  index : Nat
  key : K
  deriving DecidableEq, Repr

abbrev Cell (V : Type) := Call × V
abbrev Failure (E : Type) := Nat × Call × E
abbrev RowOut (V : Type) := List (Cell V)
abbrev PartitionOut (V : Type) := List (RowOut V)

structure Cache (K V : Type) where
  key : K
  cells : RowOut V

def lookup {V : Type} (id : Nat) : RowOut V → Option V
  | [] => none
  | (Call.agg j, v) :: rest => if id = j then some v else lookup id rest
  | (Call.current _, _) :: rest => lookup id rest

def Sound {K V E : Type} (reduce : K → Nat → Except E V) :
    Option (Cache K V) → Prop
  | none => True
  | some c => ∀ id v, lookup id c.cells = some v → reduce c.key id = .ok v

def raw {K V E : Type} (reduce : K → Nat → Except E V)
    (other : Row K → Nat → Except E V) (row : Row K) : Call → Except E V
  | .agg id => reduce row.key id
  | .current id => other row id

def memoRaw {K V E : Type} [DecidableEq K]
    (reduce : K → Nat → Except E V) (other : Row K → Nat → Except E V)
    (cache : Option (Cache K V)) (row : Row K) : Call → Except E V
  | .current id => other row id
  | .agg id =>
    match cache with
    | none => reduce row.key id
    | some c =>
      if row.key = c.key then
        match lookup id c.cells with
        | some v => .ok v
        | none => reduce row.key id
      else reduce row.key id

theorem memoRaw_eq {K V E : Type} [DecidableEq K]
    (reduce : K → Nat → Except E V) (other : Row K → Nat → Except E V)
    (cache : Option (Cache K V)) (good : Sound reduce cache)
    (row : Row K) (call : Call) :
    memoRaw reduce other cache row call = raw reduce other row call := by
  cases call with
  | current id => rfl
  | agg id =>
    cases cache with
    | none => rfl
    | some c =>
      by_cases eq : row.key = c.key
      · cases found : lookup id c.cells with
        | none => simp [memoRaw, raw, eq, found]
        | some v =>
          have same : reduce c.key id = .ok v := good id v found
          simp [memoRaw, raw, eq, found, same]
      · simp [memoRaw, raw, eq]

def evalCalls {V E : Type} (row : Nat) (evaluate : Call → Except E V) :
    List Call → Except (Failure E) (RowOut V)
  | [] => .ok []
  | c :: rest =>
    match evaluate c with
    | .error e => .error (row, c, e)
    | .ok v =>
      match evalCalls row evaluate rest with
      | .error e => .error e
      | .ok vs => .ok ((c, v) :: vs)

theorem successful_cells_sound {K V E : Type}
    (reduce : K → Nat → Except E V) (other : Row K → Nat → Except E V)
    (row : Row K) (calls : List Call) (cells : RowOut V)
    (success : evalCalls row.index (raw reduce other row) calls = .ok cells) :
    ∀ id v, lookup id cells = some v → reduce row.key id = .ok v := by
  induction calls generalizing cells with
  | nil =>
    simp [evalCalls] at success
    subst cells
    intro id v impossible
    simp [lookup] at impossible
  | cons c cs ih =>
    cases hcall : raw reduce other row c with
    | error error =>
      simp [evalCalls, hcall] at success
    | ok value =>
      cases htail : evalCalls row.index (raw reduce other row) cs with
      | error error =>
        simp [evalCalls, hcall, htail] at success
      | ok tail =>
        simp [evalCalls, hcall, htail] at success
        subst cells
        intro id v hit
        cases c with
        | current j =>
          exact ih tail htail id v (by simpa [lookup] using hit)
        | agg j =>
          by_cases same : id = j
          · have eqv : value = v := by simpa [lookup, same] using hit
            subst v
            rw [same]
            exact hcall
          · exact ih tail htail id v (by simpa [lookup, same] using hit)

def baselineRows {K V E : Type} (reduce : K → Nat → Except E V)
    (other : Row K → Nat → Except E V) (calls : List Call) :
    List (Row K) → Except (Failure E) (PartitionOut V)
  | [] => .ok []
  | row :: rest =>
    match evalCalls row.index (raw reduce other row) calls with
    | .error e => .error e
    | .ok cells =>
      match baselineRows reduce other calls rest with
      | .error e => .error e
      | .ok rows => .ok (cells :: rows)

def memoRows {K V E : Type} [DecidableEq K]
    (reduce : K → Nat → Except E V) (other : Row K → Nat → Except E V)
    (calls : List Call) (cache : Option (Cache K V)) :
    List (Row K) → Except (Failure E) (PartitionOut V)
  | [] => .ok []
  | row :: rest =>
    match evalCalls row.index (memoRaw reduce other cache row) calls with
    | .error e => .error e
    | .ok cells =>
      match memoRows reduce other calls (some ⟨row.key, cells⟩) rest with
      | .error e => .error e
      | .ok rows => .ok (cells :: rows)

theorem memoRows_eq {K V E : Type} [DecidableEq K]
    (reduce : K → Nat → Except E V) (other : Row K → Nat → Except E V)
    (calls : List Call) (rows : List (Row K))
    (cache : Option (Cache K V)) (good : Sound reduce cache) :
    memoRows reduce other calls cache rows = baselineRows reduce other calls rows := by
  induction rows generalizing cache with
  | nil => rfl
  | cons row rest ih =>
    have same : memoRaw reduce other cache row = raw reduce other row :=
      funext (memoRaw_eq reduce other cache good row)
    cases hrow : evalCalls row.index (raw reduce other row) calls with
    | error error =>
      simp [memoRows, baselineRows, same, hrow]
    | ok cells =>
      have nextGood : Sound reduce (some (⟨row.key, cells⟩ : Cache K V)) :=
        successful_cells_sound reduce other row calls cells hrow
      simp only [memoRows, same, hrow, baselineRows]
      rw [ih _ nextGood]

structure Published (V E : Type) where
  completed : List (PartitionOut V)
  failure : Option (Failure E)
  deriving DecidableEq, Repr

-- Successful partitions publish in order; failed partitions publish no row.
def publishPartitions {K V E : Type}
    (run : List (Row K) → Except (Failure E) (PartitionOut V)) :
    List (List (Row K)) → Published V E
  | [] => ⟨[], none⟩
  | partition :: rest =>
    match run partition with
    | .error e => ⟨[], some e⟩
    | .ok out =>
      let next := publishPartitions run rest
      ⟨out :: next.completed, next.failure⟩

theorem partition_equivalence {K V E : Type} [DecidableEq K]
    (reduce : K → Nat → Except E V) (other : Row K → Nat → Except E V)
    (calls : List Call) (partitions : List (List (Row K))) :
    publishPartitions (memoRows reduce other calls none) partitions =
      publishPartitions (baselineRows reduce other calls) partitions := by
  have same : memoRows reduce other calls none = baselineRows reduce other calls :=
    funext (fun rows => memoRows_eq reduce other calls rows none True.intro)
  rw [same]

-- Concrete finite executable counterexamples: exact typed keys carry both
-- immutable snapshot identity and ordered source positions, not cardinality.
structure FrameKey where
  version : Nat
  frame : List Nat
  deriving DecidableEq, Repr

def reduceWitness (key : FrameKey) (id : Nat) : Except Nat Nat :=
  if id = 9 then .error 90 else
    .ok (key.version * 100 + key.frame.foldl (fun n x => n * 10 + x) 0 + id)

def otherWitness (row : Row FrameKey) (id : Nat) : Except Nat Nat :=
  if row.index = 5 ∧ id = 8 then .error 58
  else .ok (row.index * 10 + id)

def k1 : FrameKey := ⟨1, [1, 2]⟩
def sameLength : FrameKey := ⟨1, [1, 3]⟩
def reordered : FrameKey := ⟨1, [2, 1]⟩
def changedVersion : FrameKey := ⟨2, [1, 2]⟩
def previous : Cache FrameKey Nat := ⟨k1, [(.agg 1, 113)]⟩

-- A cardinality-only, unordered-set, or snapshot-agnostic cache would return
-- 113 on all these inputs; exact key check correctly recomputes each.
example : sameLength.frame.length = k1.frame.length := by decide
example : memoRaw reduceWitness otherWitness (some previous) ⟨2, sameLength⟩ (.agg 1)
    = .ok 114 := by rfl
example : memoRaw reduceWitness otherWitness (some previous) ⟨2, reordered⟩ (.agg 1)
    = .ok 122 := by rfl
example : memoRaw reduceWitness otherWitness (some previous) ⟨2, changedVersion⟩ (.agg 1)
    = .ok 213 := by rfl

-- Exact call identity, not position, and dynamic calls are never cached.
example : memoRaw reduceWitness otherWitness (some previous) ⟨2, k1⟩ (.agg 2)
    = .ok 114 := by rfl
example : memoRaw reduceWitness otherWitness (some ⟨k1, [(.current 1, 11)]⟩)
    ⟨2, k1⟩ (.current 1) = .ok 21 := by rfl

-- Fabricating a cached success for a failed reduction violates Sound; the
-- theorem explicitly requires this premise. This is not a valid cache.
def forged : Cache FrameKey Nat := ⟨k1, [(.agg 9, 0)]⟩
example : memoRaw reduceWitness otherWitness (some forged) ⟨2, k1⟩ (.agg 9)
    ≠ raw reduceWitness otherWitness ⟨2, k1⟩ (.agg 9) := by
  change (Except.ok 0 : Except Nat Nat) ≠ Except.error 90
  intro h
  cases h
example : ¬ Sound reduceWitness (some forged) := by
  intro h
  have impossible := h 9 0 (by decide)
  contradiction

-- Aggregate error and dynamic error retain original earliest call order.
example : memoRows reduceWitness otherWitness [.agg 9, .current 8] none [⟨5, k1⟩]
    = .error (5, .agg 9, 90) := by rfl
example : memoRows reduceWitness otherWitness [.current 8, .agg 9] none [⟨5, k1⟩]
    = .error (5, .current 8, 58) := by rfl

-- A successful first row of a failing partition remains unpublished even
-- when the next row reuses its aggregate; previously completed partition
-- stays visible and later partition is never published.
def publishWitness : Published Nat Nat :=
  publishPartitions
    (memoRows reduceWitness otherWitness [.agg 1, .current 8, .agg 2] none)
    [[⟨0, k1⟩], [⟨4, k1⟩, ⟨5, k1⟩], [⟨6, k1⟩]]
example : publishWitness.completed = [[[ (.agg 1, 113), (.current 8, 8), (.agg 2, 114) ]]]
    := by decide
example : publishWitness.failure = some (5, .current 8, 58) := by decide

-- Explicit broken admission mutants. These are not candidate implementations:
-- they omit exactly one required identity condition and disagree with raw.
def badIgnoreKey (cache : Cache FrameKey Nat) (row : Row FrameKey) (call : Call) :
    Except Nat Nat :=
  match call with
  | .agg id =>
    match lookup id cache.cells with
    | some v => .ok v
    | none => raw reduceWitness otherWitness row call
  | .current _ => raw reduceWitness otherWitness row call

def badPosition (cache : Cache FrameKey Nat) (row : Row FrameKey) (call : Call) :
    Except Nat Nat :=
  if row.key = cache.key then
    match cache.cells with
    | (_, v) :: _ => .ok v
    | [] => raw reduceWitness otherWitness row call
  else raw reduceWitness otherWitness row call

theorem previous_sound : Sound reduceWitness (some previous) :=
  successful_cells_sound reduceWitness otherWitness ⟨1, k1⟩ [.agg 1]
    previous.cells (by rfl)

example : memoRaw reduceWitness otherWitness (some previous) ⟨2, k1⟩ (.agg 1)
    = .ok 113 := by rfl

example : badIgnoreKey previous ⟨2, sameLength⟩ (.agg 1) ≠
    raw reduceWitness otherWitness ⟨2, sameLength⟩ (.agg 1) := by
  change (Except.ok 113 : Except Nat Nat) ≠ Except.ok 114
  intro h
  have impossible : (113 : Nat) = 114 := Except.ok.inj h
  omega

example : badIgnoreKey previous ⟨2, reordered⟩ (.agg 1) ≠
    raw reduceWitness otherWitness ⟨2, reordered⟩ (.agg 1) := by
  change (Except.ok 113 : Except Nat Nat) ≠ Except.ok 122
  intro h
  have impossible : (113 : Nat) = 122 := Except.ok.inj h
  omega

example : badIgnoreKey previous ⟨2, changedVersion⟩ (.agg 1) ≠
    raw reduceWitness otherWitness ⟨2, changedVersion⟩ (.agg 1) := by
  change (Except.ok 113 : Except Nat Nat) ≠ Except.ok 213
  intro h
  have impossible : (113 : Nat) = 213 := Except.ok.inj h
  omega

example : badPosition previous ⟨2, k1⟩ (.agg 2) ≠
    raw reduceWitness otherWitness ⟨2, k1⟩ (.agg 2) := by
  change (Except.ok 113 : Except Nat Nat) ≠ Except.ok 114
  intro h
  have impossible : (113 : Nat) = 114 := Except.ok.inj h
  omega

example : badPosition ⟨k1, [(.current 1, 11)]⟩ ⟨2, k1⟩ (.current 1) ≠
    raw reduceWitness otherWitness ⟨2, k1⟩ (.current 1) := by
  change (Except.ok 11 : Except Nat Nat) ≠ Except.ok 21
  intro h
  have impossible : (11 : Nat) = 21 := Except.ok.inj h
  omega

#print axioms memoRaw_eq
#print axioms previous_sound
#print axioms successful_cells_sound
#print axioms memoRows_eq
#print axioms partition_equivalence

end FrameReuse
