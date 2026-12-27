import Std

namespace EagerFusion

-- Typed semantic result and explicit deterministic predicate state/event trace.
inductive Result (E R : Type) where
  | ok (value : R)
  | error (fault : E)
  deriving DecidableEq, Repr

structure Run (S Ev E R : Type) where
  state : S
  events : List Ev
  result : Result E R
  deriving DecidableEq, Repr

abbrev Predicate (S X Ev E : Type) := S → X → Run S Ev E Bool

def materialize {S X Ev E : Type} (predicate : Predicate S X Ev E)
    (state : S) : List X → Run S Ev E (List X)
  | [] => ⟨state, [], .ok []⟩
  | x :: xs =>
    let first := predicate state x
    match first.result with
    | .error e => ⟨first.state, first.events, .error e⟩
    | .ok keep =>
      let tail := materialize predicate first.state xs
      let out := match tail.result with
        | .error e => .error e
        | .ok values => .ok (if keep then x :: values else values)
      ⟨tail.state, first.events ++ tail.events, out⟩

def eagerFold {S X Ev E A : Type} (predicate : Predicate S X Ev E)
    (step : A → X → A) (state : S) (acc : A) (xs : List X) : Run S Ev E A :=
  let produced := materialize predicate state xs
  let out := match produced.result with
    | .error e => .error e
    | .ok values => .ok (values.foldl step acc)
  ⟨produced.state, produced.events, out⟩

-- Sink step is a total mathematical function of private accumulator and an
-- immutable value. It cannot observe producer state, emit events, or fail.
-- Full scan always processes every source item unless the producer fails.
def fusedFold {S X Ev E A : Type} (predicate : Predicate S X Ev E)
    (step : A → X → A) (state : S) (acc : A) : List X → Run S Ev E A
  | [] => ⟨state, [], .ok acc⟩
  | x :: xs =>
    let first := predicate state x
    match first.result with
    | .error e => ⟨first.state, first.events, .error e⟩
    | .ok keep =>
      let tail := fusedFold predicate step first.state (if keep then step acc x else acc) xs
      ⟨tail.state, first.events ++ tail.events, tail.result⟩

theorem eager_fusion_equivalence {S X Ev E A : Type}
    (predicate : Predicate S X Ev E) (step : A → X → A)
    (xs : List X) (state : S) (acc : A) :
    fusedFold predicate step state acc xs = eagerFold predicate step state acc xs := by
  induction xs generalizing state acc with
  | nil => rfl
  | cons x xs ih =>
    cases hfirst : predicate state x with
    | mk s events res =>
      cases res with
      | error fault =>
        simp [fusedFold, eagerFold, materialize, hfirst]
      | ok keep =>
        cases htail : materialize predicate s xs with
        | mk s' events' res' =>
          cases res' <;> cases keep <;>
            simp [fusedFold, eagerFold, materialize, hfirst, ih, htail, List.foldl]

theorem predicate_observations_equal {S X Ev E A : Type}
    (predicate : Predicate S X Ev E) (step : A → X → A)
    (xs : List X) (state : S) (acc : A) :
    (fusedFold predicate step state acc xs).state = (eagerFold predicate step state acc xs).state ∧
    (fusedFold predicate step state acc xs).events = (eagerFold predicate step state acc xs).events ∧
    (fusedFold predicate step state acc xs).result = (eagerFold predicate step state acc xs).result := by
  rw [eager_fusion_equivalence predicate step xs state acc]
  exact ⟨rfl, rfl, rfl⟩

theorem count_fold_length {X : Type} (xs : List X) (n : Nat) :
    xs.foldl (fun a _ => a + 1) n = n + xs.length := by
  induction xs generalizing n with
  | nil => simp
  | cons x xs ih =>
    simp only [List.foldl_cons, ih, List.length_cons]
    rw [Nat.add_assoc, Nat.add_comm 1 xs.length]

def eagerCount {S X Ev E : Type} (predicate : Predicate S X Ev E)
    (state : S) (xs : List X) : Run S Ev E Nat :=
  let produced := materialize predicate state xs
  ⟨produced.state, produced.events, match produced.result with
    | .error e => .error e
    | .ok values => .ok values.length⟩

theorem eager_count_equivalence {S X Ev E : Type}
    (predicate : Predicate S X Ev E) (state : S) (xs : List X) :
    fusedFold predicate (fun n _ => n + 1) state 0 xs = eagerCount predicate state xs := by
  rw [eager_fusion_equivalence predicate (fun n _ => n + 1) xs state 0]
  cases h : materialize predicate state xs with
  | mk s events res =>
    cases res with
    | error e => simp [eagerFold, eagerCount, h]
    | ok values =>
      simp only [eagerFold, eagerCount, h]
      rw [count_fold_length, Nat.zero_add]

theorem seen_fold_true {X : Type} (xs : List X) :
    xs.foldl (fun _ _ => true) true = true := by
  induction xs with
  | nil => rfl
  | cons x xs ih => exact ih

theorem seen_fold_nonempty {X : Type} (xs : List X) :
    xs.foldl (fun _ _ => true) false = !xs.isEmpty := by
  cases xs with
  | nil => rfl
  | cons x xs => simp [List.foldl, seen_fold_true]

def eagerNonempty {S X Ev E : Type} (predicate : Predicate S X Ev E)
    (state : S) (xs : List X) : Run S Ev E Bool :=
  let produced := materialize predicate state xs
  ⟨produced.state, produced.events, match produced.result with
    | .error e => .error e
    | .ok values => .ok (!values.isEmpty)⟩

theorem eager_nonempty_equivalence {S X Ev E : Type}
    (predicate : Predicate S X Ev E) (state : S) (xs : List X) :
    fusedFold predicate (fun _ _ => true) state false xs = eagerNonempty predicate state xs := by
  rw [eager_fusion_equivalence predicate (fun _ _ => true) xs state false]
  cases h : materialize predicate state xs with
  | mk s events res =>
    cases res <;> simp [eagerFold, eagerNonempty, h, seen_fold_nonempty]

-- Broken short-circuit: valid on a different lazy/total specification, not
-- on an eager checked materialization followed by a total nonempty sink.
def shortAny {S X Ev E : Type} (predicate : Predicate S X Ev E)
    (state : S) : List X → Run S Ev E Bool
  | [] => ⟨state, [], .ok false⟩
  | x :: xs =>
    let first := predicate state x
    match first.result with
    | .error e => ⟨first.state, first.events, .error e⟩
    | .ok true => ⟨first.state, first.events, .ok true⟩
    | .ok false =>
      let tail := shortAny predicate first.state xs
      ⟨tail.state, first.events ++ tail.events, tail.result⟩

-- Additional closed counterexample language, explicitly OUTSIDE theorem:
-- consumer can observe producer state, emit an event, or fail.
abbrev Consumer (S X Ev E A : Type) := S → A → X → Run S Ev E A

def consumeAll {S X Ev E A : Type} (consume : Consumer S X Ev E A)
    (state : S) (acc : A) : List X → Run S Ev E A
  | [] => ⟨state, [], .ok acc⟩
  | x :: xs =>
    let first := consume state acc x
    match first.result with
    | .error e => ⟨first.state, first.events, .error e⟩
    | .ok next =>
      let tail := consumeAll consume first.state next xs
      ⟨tail.state, first.events ++ tail.events, tail.result⟩

def stagedConsumer {S X Ev E A : Type} (predicate : Predicate S X Ev E)
    (consume : Consumer S X Ev E A) (state : S) (acc : A)
    (xs : List X) : Run S Ev E A :=
  let produced := materialize predicate state xs
  match produced.result with
  | .error e => ⟨produced.state, produced.events, .error e⟩
  | .ok selected =>
    let out := consumeAll consume produced.state acc selected
    ⟨out.state, produced.events ++ out.events, out.result⟩

def interleavedConsumer {S X Ev E A : Type} (predicate : Predicate S X Ev E)
    (consume : Consumer S X Ev E A) (state : S) (acc : A) : List X → Run S Ev E A
  | [] => ⟨state, [], .ok acc⟩
  | x :: xs =>
    let first := predicate state x
    match first.result with
    | .error e => ⟨first.state, first.events, .error e⟩
    | .ok keep =>
      let consumed := if keep then consume first.state acc x else ⟨first.state, [], .ok acc⟩
      match consumed.result with
      | .error e => ⟨consumed.state, first.events ++ consumed.events, .error e⟩
      | .ok next =>
        let tail := interleavedConsumer predicate consume consumed.state next xs
        ⟨tail.state, first.events ++ consumed.events ++ tail.events, tail.result⟩

inductive Fault where
  | predicateBad | consumerBad
  deriving DecidableEq, Repr
inductive Event where
  | predicate (id : Nat) (priorState : Nat)
  | predicateCleanup (id : Nat)
  | consume (id : Nat)
  deriving DecidableEq, Repr

def predFail (s x : Nat) : Run Nat Event Fault Bool :=
  ⟨s + 1, [.predicate x s, .predicateCleanup x],
    if x = 2 then .error .predicateBad else .ok (decide (x = 1))⟩

def predAll (s x : Nat) : Run Nat Event Fault Bool :=
  ⟨s + 1, [.predicate x s, .predicateCleanup x], .ok true⟩

def orderSensitiveStep (acc x : Nat) : Nat := acc * 10 + x

-- The entire predicate state and ordered events, including failing
-- predicate event/cleanup, survive a total fold's eager→fused rewrite.
example : eagerFold predFail orderSensitiveStep 0 0 [1, 2, 3] =
    ⟨2, [.predicate 1 0, .predicateCleanup 1, .predicate 2 1, .predicateCleanup 2],
      .error .predicateBad⟩ := by decide
example : fusedFold predFail orderSensitiveStep 0 0 [1, 2, 3] =
    eagerFold predFail orderSensitiveStep 0 0 [1, 2, 3] := by decide
example : fusedFold predAll orderSensitiveStep 0 0 [3, 1, 3] =
    ⟨3, [.predicate 3 0, .predicateCleanup 3, .predicate 1 1, .predicateCleanup 1,
      .predicate 3 2, .predicateCleanup 3], .ok 313⟩ := by decide
example : eagerCount predAll 0 [3, 1, 3] = ⟨3,
    [.predicate 3 0, .predicateCleanup 3, .predicate 1 1, .predicateCleanup 1,
      .predicate 3 2, .predicateCleanup 3], .ok 3⟩ := by decide

example : shortAny predFail 0 [1, 2] ≠ eagerNonempty predFail 0 [1, 2] := by decide
example : (shortAny predFail 0 [1, 2]).result = .ok true := by decide
example : (eagerNonempty predFail 0 [1, 2]).result = .error .predicateBad := by decide
example : (shortAny predAll 0 [1, 2]).result = (eagerNonempty predAll 0 [1, 2]).result := by decide
example : (shortAny predAll 0 [1, 2]).events ≠ (eagerNonempty predAll 0 [1, 2]).events := by decide

def consumeVisible (s acc x : Nat) : Run Nat Event Fault Nat :=
  ⟨s, [.consume x], .ok (acc + x)⟩
def consumeFails (s acc x : Nat) : Run Nat Event Fault Nat :=
  ⟨s, [.consume x], if x = 1 then .error .consumerBad else .ok (acc + x)⟩

example : stagedConsumer predFail consumeVisible 0 0 [1, 2] ≠
    interleavedConsumer predFail consumeVisible 0 0 [1, 2] := by decide
example : (stagedConsumer predFail consumeVisible 0 0 [1, 2]).result =
    (interleavedConsumer predFail consumeVisible 0 0 [1, 2]).result := by decide
example : (interleavedConsumer predFail consumeVisible 0 0 [1, 2]).events =
    [.predicate 1 0, .predicateCleanup 1, .consume 1, .predicate 2 1, .predicateCleanup 2] := by decide
example : (stagedConsumer predFail consumeFails 0 0 [1, 2]).result = .error .predicateBad := by decide
example : (interleavedConsumer predFail consumeFails 0 0 [1, 2]).result = .error .consumerBad := by decide

-- Retained mutable referent: state is its store, selected x=1 denotes a
-- reference rather than immutable value. Later predicate x=2 changes the
-- referent. Both consumers are total, neither emits new events, but the
-- consumer reads shared state. Thus the pure immutable-value sink premise
-- is essential even with identical producer event sequence and final state.
def aliasPredicate (s x : Nat) : Run Nat Event Fault Bool :=
  ⟨if x = 2 then 20 else s, [.predicate x s], .ok (decide (x = 1))⟩
def consumeReferent (s acc _x : Nat) : Run Nat Event Fault Nat :=
  ⟨s, [], .ok (acc + s)⟩

example : (stagedConsumer aliasPredicate consumeReferent 10 0 [1, 2]).result = .ok 20 := by decide
example : (interleavedConsumer aliasPredicate consumeReferent 10 0 [1, 2]).result = .ok 10 := by decide
example : (stagedConsumer aliasPredicate consumeReferent 10 0 [1, 2]).events =
    (interleavedConsumer aliasPredicate consumeReferent 10 0 [1, 2]).events := by decide
example : (stagedConsumer aliasPredicate consumeReferent 10 0 [1, 2]).state =
    (interleavedConsumer aliasPredicate consumeReferent 10 0 [1, 2]).state := by decide
example : stagedConsumer aliasPredicate consumeReferent 10 0 [1, 2] ≠
    interleavedConsumer aliasPredicate consumeReferent 10 0 [1, 2] := by decide

#print axioms eager_fusion_equivalence
#print axioms predicate_observations_equal
#print axioms count_fold_length
#print axioms eager_count_equivalence
#print axioms seen_fold_true
#print axioms seen_fold_nonempty
#print axioms eager_nonempty_equivalence

end EagerFusion
