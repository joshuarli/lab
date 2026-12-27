import Std

namespace Lab134Proof

inductive Outcome (Label Payload Value : Type) where
  | success (value : Value)
  | transfer (label : Label) (payload : Payload)
  deriving DecidableEq, Repr

structure Obs (Label Payload Value Note : Type) where
  result : Outcome Label Payload Value
  trace : List Note
  deriving DecidableEq, Repr

abbrev TotalCleanup (Env Note : Type) := Env → List Note

variable {L P V N E : Type}

/-- A total cleanup appends only notes, preserving the immutable outcome.
    Function result encodes successful Unit, not arbitrary outcome. -/
def appendNotes (o : Obs L P V N) (notes : List N) : Obs L P V N :=
  ⟨o.result,o.trace ++ notes⟩

def select (pick : L → Bool) (body : Obs L P V N) (env : E)
    (selected always : TotalCleanup E N) : Obs L P V N :=
  let notes := match body.result with
    | .success _ => []
    | .transfer label _ => if pick label then selected env else []
  appendNotes (appendNotes body notes) (always env)

/-- Handler semantics: exactly one matching arm after body observation,
    original label and payload, extended immutable scope, re-raise. -/
def handleRethrow (pick : L → Bool) (body : Obs L P V N) (env : E)
    (bind : E → L → P → E) (selected : TotalCleanup E N) : Obs L P V N :=
  match body.result with
  | .success _ => body
  | .transfer label payload =>
    if pick label then
      ⟨.transfer label payload, body.trace ++ selected (bind env label payload)⟩
    else body

def core (pick : L → Bool) (body : Obs L P V N) (env : E)
    (bind : E → L → P → E) (selected always : TotalCleanup E N) : Obs L P V N :=
  appendNotes (handleRethrow pick body env bind selected) (always env)

/-- The generated handler binder must be fresh with respect to cleanup's
    actual free variables. This exact noninterference premise is necessary. -/
def Hygienic (pick : L → Bool) (env : E) (bind : E → L → P → E)
    (selected : TotalCleanup E N) : Prop :=
  ∀ label payload, pick label = true →
    selected (bind env label payload) = selected env

theorem observational_equivalence (pick : L → Bool) (body : Obs L P V N) (env : E)
    (bind : E → L → P → E) (selected always : TotalCleanup E N)
    (h : Hygienic pick env bind selected) :
    select pick body env selected always = core pick body env bind selected always := by
  cases body with
  | mk outcome trace =>
    cases outcome with
    | success v => simp [select,core,handleRethrow,appendNotes]
    | transfer l p =>
      cases hp : pick l
      · simp [select,core,handleRethrow,appendNotes,hp]
      · simp [select,core,handleRethrow,appendNotes,hp,h l p hp]

theorem selector_preserves (pick : L → Bool) (body : Obs L P V N) (env : E)
    (selected always : TotalCleanup E N) :
    (select pick body env selected always).result = body.result := by
  rfl

theorem core_preserves (pick : L → Bool) (body : Obs L P V N) (env : E)
    (bind : E → L → P → E) (selected always : TotalCleanup E N) :
    (core pick body env bind selected always).result = body.result := by
  cases body with
  | mk outcome trace =>
    cases outcome with
    | success v => rfl
    | transfer l p => cases hp : pick l <;> simp [core,handleRethrow,appendNotes,hp]

theorem select_success (pick : L → Bool) (v : V) (tr : List N) (env : E)
    (selected always : TotalCleanup E N) :
    select pick (⟨.success v,tr⟩ : Obs L P V N) env selected always =
      ⟨.success v,tr ++ always env⟩ := by
  simp [select,appendNotes]

theorem select_transfer (pick : L → Bool) (label : L) (payload : P)
    (tr : List N) (env : E) (selected always : TotalCleanup E N) :
    select pick (⟨.transfer label payload,tr⟩ : Obs L P V N) env selected always =
      ⟨.transfer label payload,tr ++ (if pick label then selected env else []) ++ always env⟩ := by
  rfl

/-- Immutable cleanup scopes and fresh binders may differ for each wrapper.
    Same full observation preserved by nesting the conditional theorem twice. -/
theorem nested_equivalence
    (outer inner : L → Bool) (body : Obs L P V N) (env : E)
    (bindOuter bindInner : E → L → P → E)
    (selOuter allOuter selInner allInner : TotalCleanup E N)
    (ho : Hygienic outer env bindOuter selOuter) (hi : Hygienic inner env bindInner selInner) :
    select outer (select inner body env selInner allInner) env selOuter allOuter =
      core outer (core inner body env bindInner selInner allInner) env bindOuter selOuter allOuter := by
  rw [observational_equivalence inner body env bindInner selInner allInner hi]
  exact observational_equivalence outer _ env bindOuter selOuter allOuter ho

/-- Already-defined pure ordered computations. A sequence performs only the
    prefix through the first transferred outcome. Later supplied thunks have
    no observed notes/results. No claims about host evaluation cost. -/
def sequence (env : E) : List (E → Obs L P V N) → Obs L P (List V) N
  | [] => ⟨.success [],[]⟩
  | f :: rest =>
    let o := f env
    match o.result with
    | .transfer l p => ⟨.transfer l p,o.trace⟩
    | .success v =>
      let tail := sequence env rest
      let result := match tail.result with
        | .transfer l p => .transfer l p
        | .success vs => .success (v :: vs)
      ⟨result,o.trace ++ tail.trace⟩

theorem sequence_stops (env : E) (f : E → Obs L P V N) (rest : List (E → Obs L P V N))
    (label : L) (payload : P) (h : (f env).result = .transfer label payload) :
    sequence env (f :: rest) = ⟨.transfer label payload,(f env).trace⟩ := by
  simp [sequence,h]

theorem sequence_replace (env : E) (before after : List (E → Obs L P V N))
    (f g : E → Obs L P V N) (h : f env = g env) :
    sequence env (before ++ f :: after) = sequence env (before ++ g :: after) := by
  induction before with
  | nil => simp [sequence,h]
  | cons x xs ih =>
    simp only [List.cons_append,sequence]
    cases hx : (x env).result with
    | success v => simp [ih]
    | transfer l p => rfl

theorem sequence_translation (env : E) (before after : List (E → Obs L P V N))
    (pick : L → Bool) (body : E → Obs L P V N)
    (bind : E → L → P → E) (selected always : TotalCleanup E N)
    (h : Hygienic pick env bind selected) :
    sequence env (before ++ (fun e => select pick (body e) e selected always) :: after) =
      sequence env (before ++ (fun e => core pick (body e) e bind selected always) :: after) :=
  sequence_replace env before after _ _ (observational_equivalence pick (body env) env bind selected always h)

/-- Concrete controls use fictional labels and synthetic notes, not real IO. -/
abbrev O := Obs String Int Int String
def chooseA (l : String) : Bool := l == "Flow.A"
def sel (_ : Nat) : List String := ["selected"]
def al (_ : Nat) : List String := ["always"]
def binding (e : Nat) (_ : String) (_ : Int) : Nat := e
def succeeded : O := ⟨.success 5,["body"]⟩
def matched : O := ⟨.transfer "Flow.A" 17,["body"]⟩
def unmatched : O := ⟨.transfer "Flow.B" 19,["body"]⟩
def late (_ : Nat) : O := ⟨.success 99,["later"]⟩

example : select chooseA succeeded 1 sel al = ⟨.success 5,["body","always"]⟩ := by decide
example : core chooseA matched 1 binding sel al = ⟨.transfer "Flow.A" 17,["body","selected","always"]⟩ := by decide
example : select chooseA unmatched 1 sel al = ⟨.transfer "Flow.B" 19,["body","always"]⟩ := by decide
example : core chooseA unmatched 1 binding sel al = select chooseA unmatched 1 sel al := by decide
example : select chooseA (select chooseA matched 1 (fun _ => ["inner"]) (fun _ => ["inner-always"]))
    1 (fun _ => ["outer"]) (fun _ => ["outer-always"]) =
    ⟨.transfer "Flow.A" 17,["body","inner","inner-always","outer","outer-always"]⟩ := by decide
example : sequence 1 [fun _ => select chooseA matched 1 sel al,late] =
    ⟨.transfer "Flow.A" 17,["body","selected","always"]⟩ := by decide
example : sequence 1 [fun _ => succeeded,fun _ => core chooseA matched 1 binding sel al,late] =
    ⟨.transfer "Flow.A" 17,["body","body","selected","always"]⟩ := by decide
-- Wrong selector, wrong order, and rethrowing wrong payload are distinguishable.
example : core (fun _ => true) unmatched 1 binding sel al ≠ select chooseA unmatched 1 sel al := by decide
example : core chooseA matched 1 binding sel al ≠
    appendNotes (appendNotes matched (al 1)) (sel 1) := by decide
example : core chooseA matched 1 binding sel al ≠
    (⟨.transfer "Flow.A" 18,["body","selected","always"]⟩ : O) := by decide
example : core chooseA matched 1 binding sel al ≠
    (⟨.success 17,["body","selected","always"]⟩ : O) := by decide
-- Improper binder captures cleanup's preexisting value; totality alone
-- does not make that translation valid.
def capture (_ : Nat) (_ : String) (_ : Int) : Nat := 2
def observes (e : Nat) : List String := if e == 1 then ["old-scope"] else ["new-scope"]
example : core chooseA matched 1 capture observes al ≠ select chooseA matched 1 observes al := by decide
example : ¬ Hygienic chooseA 1 capture observes := by
  intro h; have hh := h "Flow.A" 17 rfl
  exact (show observes (capture 1 "Flow.A" 17) ≠ observes 1 by decide) hh

#print axioms observational_equivalence
#print axioms selector_preserves
#print axioms core_preserves
#print axioms select_success
#print axioms select_transfer
#print axioms nested_equivalence
#print axioms sequence_stops
#print axioms sequence_replace
#print axioms sequence_translation

end Lab134Proof
