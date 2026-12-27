import Std

namespace Ownership

structure Cell (V : Type) where
  version : Nat
  value : V
  deriving DecidableEq, Repr

structure Ref where
  address : Nat
  version : Nat
  deriving DecidableEq, Repr

abbrev Heap (V : Type) := List (Nat × Cell V)

-- Finite physical slots. First lookup wins even on malformed duplicate
-- addresses; the theorems require no hidden uniqueness assumption.
def lookup {V : Type} (address : Nat) : Heap V → Option (Cell V)
  | [] => none
  | (a, cell) :: rest => if address = a then some cell else lookup address rest

def write {V : Type} (address : Nat) (cell : Cell V) : Heap V → Heap V
  | [] => [(address, cell)]
  | (a, old) :: rest =>
    if address = a then (a, cell) :: rest else (a, old) :: write address cell rest

theorem lookup_write_same {V : Type} (h : Heap V) (a : Nat) (cell : Cell V) :
    lookup a (write a cell h) = some cell := by
  induction h with
  | nil => simp [lookup, write]
  | cons first rest ih =>
    rcases first with ⟨address, old⟩
    by_cases same : a = address
    · simp [lookup, write, same]
    · simp [lookup, write, same, ih]

theorem lookup_write_other {V : Type} (h : Heap V) (a q : Nat)
    (cell : Cell V) (different : q ≠ a) :
    lookup q (write a cell h) = lookup q h := by
  induction h with
  | nil => simp [lookup, write, different]
  | cons first rest ih =>
    rcases first with ⟨address, old⟩
    by_cases same : a = address
    · subst address
      simp [lookup, write, different]
    · by_cases query : q = address
      · simp [lookup, write, same, query]
      · simp [lookup, write, same, query, ih]

-- These are structural slot counts in the model, not allocator metrics.
theorem fresh_adds_cell {V : Type} (h : Heap V) (a : Nat) (cell : Cell V)
    (absent : lookup a h = none) :
    (write a cell h).length = h.length + 1 := by
  induction h with
  | nil => rfl
  | cons first rest ih =>
    rcases first with ⟨address, old⟩
    by_cases same : a = address
    · simp [lookup, same] at absent
    · have tailAbsent : lookup a rest = none := by simpa [lookup, same] using absent
      simp [write, same, ih tailAbsent, Nat.add_assoc]

theorem reuse_keeps_cell_count {V : Type} (h : Heap V) (a : Nat) (cell old : Cell V)
    (present : lookup a h = some old) :
    (write a cell h).length = h.length := by
  induction h with
  | nil => simp [lookup] at present
  | cons first rest ih =>
    rcases first with ⟨address, existing⟩
    by_cases same : a = address
    · simp [write, same]
    · have tailPresent : lookup a rest = some old := by simpa [lookup, same] using present
      simp [write, same, ih tailPresent]

def read {V : Type} (h : Heap V) (ref : Ref) : Option V :=
  match lookup ref.address h with
  | none => none
  | some cell => if cell.version = ref.version then some cell.value else none

theorem owner_reads_written {V : Type} (h : Heap V) (a : Nat) (cell : Cell V) :
    read (write a cell h) ⟨a, cell.version⟩ = some cell.value := by
  simp [read, lookup_write_same]

theorem read_write_other {V : Type} (h : Heap V) (a : Nat) (cell : Cell V)
    (ref : Ref) (different : ref.address ≠ a) :
    read (write a cell h) ref = read h ref := by
  simp [read, lookup_write_other h a ref.address cell different]

structure Reachable where
  retained : List Ref
  deferred : List Ref
  deriving Repr

def roots (live : Reachable) : List Ref := live.retained ++ live.deferred

def ValidRoots {V : Type} (h : Heap V) (live : Reachable) : Prop :=
  ∀ r ∈ roots live, ∃ value, read h r = some value

def Exclusive (owner : Ref) (live : Reachable) : Prop :=
  ∀ r ∈ roots live, r.address ≠ owner.address

def project {V : Type} (h : Heap V) (refs : List Ref) : List (Option V) :=
  refs.map (read h)

theorem project_noninterference {V : Type} (h : Heap V) (a : Nat) (cell : Cell V)
    (refs : List Ref) (safe : ∀ r ∈ refs, r.address ≠ a) :
    project (write a cell h) refs = project h refs := by
  induction refs with
  | nil => rfl
  | cons r rest ih =>
    have headSafe : r.address ≠ a := safe r (by simp)
    have tailSafe : ∀ t ∈ rest, t.address ≠ a := by
      intro t ht
      exact safe t (by simp [ht])
    change read (write a cell h) r :: project (write a cell h) rest =
      read h r :: project h rest
    rw [read_write_other h a cell r headSafe, ih tailSafe]

-- Fresh-address noninterference follows from actual live root validity plus
-- absent slot, rather than imposing the desired observation equality.
theorem fresh_not_reachable {V : Type} (h : Heap V) (a : Nat) (live : Reachable)
    (fresh : lookup a h = none) (valid : ValidRoots h live) :
    ∀ r ∈ roots live, r.address ≠ a := by
  intro r mem same
  obtain ⟨v, found⟩ := valid r mem
  simp [read, same, fresh] at found

theorem owner_present {V : Type} (h : Heap V) (owner : Ref) (v : V)
    (valid : read h owner = some v) :
    ∃ cell, lookup owner.address h = some cell := by
  cases observed : lookup owner.address h with
  | none => simp [read, observed] at valid
  | some cell => exact ⟨cell, rfl⟩

inductive Outcome (V E : Type) where
  | failed (error : E) (heap : Heap V) (owner : Ref)
  | success (heap : Heap V) (owner : Ref)

structure Observation (V E : Type) where
  failure : Option E
  published : Bool
  ownerVersion : Nat
  ownerValue : Option V
  live : List (Option V)
  deriving DecidableEq, Repr

def observe {V E : Type} (outcome : Outcome V E) (live : Reachable) : Observation V E :=
  match outcome with
  | .failed error h owner => ⟨some error, false, owner.version, read h owner, project h (roots live)⟩
  | .success h owner => ⟨none, true, owner.version, read h owner, project h (roots live)⟩

def revised {V : Type} (owner : Ref) (value : V) : Cell V := ⟨owner.version + 1, value⟩

def commitFresh {V E : Type} (h : Heap V) (owner : Ref) (fresh : Nat)
    (rhs : Except E V) : Outcome V E :=
  match rhs with
  | .error error => .failed error h owner
  | .ok value => .success (write fresh (revised owner value) h) ⟨fresh, owner.version + 1⟩

def commitReuse {V E : Type} (h : Heap V) (owner : Ref)
    (rhs : Except E V) : Outcome V E :=
  match rhs with
  | .error error => .failed error h owner
  | .ok value => .success (write owner.address (revised owner value) h)
      ⟨owner.address, owner.version + 1⟩

theorem success_noninterference {V : Type} (h : Heap V) (owner : Ref)
    (fresh : Nat) (live : Reachable) (value : V)
    (absent : lookup fresh h = none) (valid : ValidRoots h live)
    (exclusive : Exclusive owner live) :
    read (write fresh (revised owner value) h) ⟨fresh, owner.version + 1⟩ = some value ∧
    read (write owner.address (revised owner value) h) ⟨owner.address, owner.version + 1⟩ = some value ∧
    project (write fresh (revised owner value) h) (roots live) = project h (roots live) ∧
    project (write owner.address (revised owner value) h) (roots live) = project h (roots live) := by
  exact ⟨owner_reads_written h fresh (revised owner value),
    owner_reads_written h owner.address (revised owner value),
    project_noninterference h fresh (revised owner value) (roots live)
      (fresh_not_reachable h fresh live absent valid),
    project_noninterference h owner.address (revised owner value) (roots live) exclusive⟩

theorem ownership_observational_equality {V E : Type}
    (h : Heap V) (owner : Ref) (fresh : Nat) (live : Reachable)
    (rhs : Except E V)
    (absent : lookup fresh h = none) (valid : ValidRoots h live)
    (exclusive : Exclusive owner live) :
    observe (commitFresh h owner fresh rhs) live = observe (commitReuse h owner rhs) live := by
  cases rhs with
  | error error => rfl
  | ok value =>
    obtain ⟨freshOwner, reuseOwner, freshLive, reuseLive⟩ :=
      success_noninterference h owner fresh live value absent valid exclusive
    simp [commitFresh, commitReuse, observe, freshOwner, reuseOwner, freshLive, reuseLive]

theorem structural_difference {V : Type} (h : Heap V) (owner : Ref)
    (fresh : Nat) (oldValue value : V) (absent : lookup fresh h = none)
    (ownerValid : read h owner = some oldValue) :
    (write fresh (revised owner value) h).length = h.length + 1 ∧
    (write owner.address (revised owner value) h).length = h.length := by
  obtain ⟨oldCell, present⟩ := owner_present h owner oldValue ownerValid
  exact ⟨fresh_adds_cell h fresh (revised owner value) absent,
    reuse_keeps_cell_count h owner.address (revised owner value) oldCell present⟩

theorem exclusive_last_use_update {V E : Type} (h : Heap V) (owner : Ref)
    (fresh : Nat) (live : Reachable) (oldValue value : V)
    (absent : lookup fresh h = none) (ownerValid : read h owner = some oldValue)
    (valid : ValidRoots h live) (exclusive : Exclusive owner live) :
    observe (commitFresh h owner fresh (.ok value : Except E V)) live =
      observe (commitReuse h owner (.ok value : Except E V)) live ∧
    (write fresh (revised owner value) h).length = h.length + 1 ∧
    (write owner.address (revised owner value) h).length = h.length := by
  obtain ⟨copySize, reuseSize⟩ := structural_difference h owner fresh oldValue value absent ownerValid
  exact ⟨ownership_observational_equality h owner fresh live (.ok value : Except E V)
      absent valid exclusive, copySize, reuseSize⟩

-- Ordered explicit semantic checks. The list denotes their deterministic
-- typed outcomes; this abstraction does not prove external check effects.
def checkRhs {V E : Type} (value : V) : List (Except E Unit) → Except E V
  | [] => .ok value
  | .error error :: _ => .error error
  | .ok () :: rest => checkRhs value rest

theorem first_semantic_failure {V E : Type} (value : V) (error : E)
    (priorChecks laterChecks : List (Except E Unit))
    (priorOK : ∀ item ∈ priorChecks, item = .ok ()) :
    checkRhs value (priorChecks ++ .error error :: laterChecks) = .error error := by
  induction priorChecks with
  | nil => rfl
  | cons item rest ih =>
    have headOK := priorOK item (by simp)
    have tailOK : ∀ x ∈ rest, x = .ok () := by
      intro x h
      exact priorOK x (by simp [h])
    change checkRhs value (item :: (rest ++ .error error :: laterChecks)) = .error error
    rw [headOK]
    exact ih tailOK

theorem checked_failure_preserves_heap {V E : Type} (h : Heap V) (owner : Ref)
    (fresh : Nat) (value : V) (error : E)
    (priorChecks laterChecks : List (Except E Unit))
    (priorOK : ∀ item ∈ priorChecks, item = .ok ()) :
    commitFresh h owner fresh (checkRhs value (priorChecks ++ .error error :: laterChecks)) =
      Outcome.failed error h owner ∧
    commitReuse h owner (checkRhs value (priorChecks ++ .error error :: laterChecks)) =
      Outcome.failed error h owner := by
  rw [first_semantic_failure value error priorChecks laterChecks priorOK]
  exact ⟨rfl, rfl⟩

-- Concrete safe and unsafe witnesses. Deferred reads treated as explicit
-- retained observations, not guessed from source liveness.
inductive Fault where
  | badIndex | denied
  deriving DecidableEq, Repr

def heap : Heap Nat := [(1, ⟨7, 10⟩), (2, ⟨1, 20⟩)]
def owner : Ref := ⟨1, 7⟩
def otherRef : Ref := ⟨2, 1⟩
def safe : Reachable := ⟨[otherRef], [otherRef]⟩
def retainedAlias : Reachable := ⟨[owner], []⟩
def delayed : Reachable := ⟨[], [owner]⟩
def dangling : Reachable := ⟨[⟨3, 8⟩], []⟩
def okRhs : Except Fault Nat := .ok 99
def badRhs : Except Fault Nat := checkRhs 99 [.ok (), .error .badIndex, .error .denied]

example : observe (commitFresh heap owner 3 okRhs) safe =
    observe (commitReuse heap owner okRhs) safe := by decide
example : (observe (commitReuse heap owner okRhs) safe).ownerValue = some 99 := by decide
example : (observe (commitReuse heap owner okRhs) safe).ownerVersion = 8 := by decide
example : (observe (commitReuse heap owner okRhs) safe).live = [some 20, some 20] := by decide
example : (write 3 (revised owner 99) heap).length = 3 := by decide
example : (write owner.address (revised owner 99) heap).length = 2 := by decide

-- Retained old-version or deferred old-version storage makes reuse invalid.
example : observe (commitFresh heap owner 3 okRhs) retainedAlias ≠
    observe (commitReuse heap owner okRhs) retainedAlias := by decide
example : observe (commitFresh heap owner 3 okRhs) delayed ≠
    observe (commitReuse heap owner okRhs) delayed := by decide
-- A dangling, future-address observer violates ValidRoots; freshness alone
-- does not make it observationally absent after allocating that address.
example : observe (commitFresh heap owner 3 okRhs) dangling ≠
    observe (commitReuse heap owner okRhs) dangling := by decide

example : badRhs = Except.error .badIndex := by rfl
example : (observe (commitReuse heap owner badRhs) retainedAlias).published = false := by decide
example : (observe (commitReuse heap owner badRhs) retainedAlias).ownerValue = some 10 := by decide
example : (observe (commitReuse heap owner badRhs) delayed).live = [some 10] := by decide

-- Deliberate ordering mutant: destructive provisional update before RHS
-- succeeds. Returning the typed error still exposes altered owner storage.
def earlyReuse (h : Heap Nat) (old : Ref) (provisional : Nat)
    (rhs : Except Fault Nat) : Outcome Nat Fault :=
  match rhs with
  | .error error => .failed error (write old.address (revised old provisional) h) old
  | .ok value => commitReuse h old (.ok value)

example : (observe (earlyReuse heap owner 99 badRhs) safe).failure = some .badIndex := by decide
example : (observe (earlyReuse heap owner 99 badRhs) safe).published = false := by decide
example : observe (earlyReuse heap owner 99 badRhs) safe ≠
    observe (commitReuse heap owner badRhs) safe := by decide
example : observe (earlyReuse heap owner 99 badRhs) delayed ≠
    observe (commitFresh heap owner 3 badRhs) delayed := by decide

#print axioms lookup_write_same
#print axioms lookup_write_other
#print axioms project_noninterference
#print axioms fresh_not_reachable
#print axioms success_noninterference
#print axioms ownership_observational_equality
#print axioms structural_difference
#print axioms exclusive_last_use_update
#print axioms first_semantic_failure
#print axioms checked_failure_preserves_heap

end Ownership
