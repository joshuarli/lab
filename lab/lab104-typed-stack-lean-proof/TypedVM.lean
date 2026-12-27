import Std

namespace Lab104

inductive Ty where
  | int | bool
  deriving DecidableEq, Repr

inductive Val where
  | int (v : Int) | bool (v : Bool)
  deriving DecidableEq, Repr

def kind : Val → Ty
  | .int _ => .int
  | .bool _ => .bool

def types (vs : List Val) : List Ty := vs.map kind

inductive Op where
  | pushI (v : Int) | pushB (v : Bool)
  | load (slot : Nat) | store (slot : Nat)
  | add | div | less | not
  | jump (target : Nat) | branchFalse (target : Nat)
  | ret | call (callee : Nat)
  deriving DecidableEq, Repr

structure Program where
  code : List Op
  sigs : List (List Ty)
  slotTypes : List Ty
  retTy : Ty
  deriving DecidableEq, Repr

structure State where
  pc : Nat
  stack : List Val
  slots : List Val
  deriving DecidableEq, Repr

inductive CheckedError where
  | overflow | zeroDivisor
  deriving DecidableEq, Repr

inductive Outcome where
  | next (s : State)
  | done (v : Val)
  | checked (e : CheckedError)
  | stuck
  deriving DecidableEq, Repr

abbrev Edge := Nat × List Ty

/-- Independent static top-first stack transfer. Calls are out of scope. -/
def transfer (p : Program) (pc : Nat) : Op → List Ty → Option (List Edge)
  | .pushI _, ts => some [(pc + 1, .int :: ts)]
  | .pushB _, ts => some [(pc + 1, .bool :: ts)]
  | .load i, ts => (p.slotTypes[i]?).map fun t => [(pc + 1, t :: ts)]
  | .store i, t :: ts =>
      if p.slotTypes[i]? = some t then some [(pc + 1, ts)] else none
  | .add, .int :: .int :: ts => some [(pc + 1, .int :: ts)]
  | .div, .int :: .int :: ts => some [(pc + 1, .int :: ts)]
  | .less, .int :: .int :: ts => some [(pc + 1, .bool :: ts)]
  | .not, .bool :: ts => some [(pc + 1, .bool :: ts)]
  | .jump dst, ts => some [(dst, ts)]
  | .branchFalse dst, .bool :: ts => some [(dst, ts), (pc + 1, ts)]
  | .ret, [t] => if t = p.retTy then some [] else none
  | _, _ => none

def edgeOK (p : Program) (e : Edge) : Bool := decide (p.sigs[e.1]? = some e.2)

def checkAt (p : Program) (pc : Nat) : Bool :=
  match p.code[pc]?, p.sigs[pc]? with
  | some instruction, some signature =>
    match transfer p pc instruction signature with
    | some edges => edges.all (edgeOK p)
    | none => false
  | _, _ => false

/-- Conservative certificate: every mapped PC checked, exact entry signature. -/
def verify (p : Program) : Bool :=
  decide (p.code.length = p.sigs.length) &&
  (decide (p.sigs[0]? = some []) && (List.range p.code.length).all (checkAt p))

/-- Initial slot typing is an explicit precondition, not inferred here. -/
abbrev Typed (p : Program) (s : State) : Prop :=
  p.sigs[s.pc]? = some (types s.stack) ∧ types s.slots = p.slotTypes

def checkedInt (x : Int) : Except CheckedError Int :=
  if -9223372036854775808 ≤ x ∧ x ≤ 9223372036854775807 then .ok x else .error .overflow

def checkedDiv (a b : Int) : Except CheckedError Int :=
  if b = 0 then .error .zeroDivisor else checkedInt (a.tdiv b)

def intResult (s : State) (tail : List Val) : Except CheckedError Int → Outcome
  | .ok n => .next {s with pc := s.pc + 1, stack := .int n :: tail}
  | .error e => .checked e

/-- Independent untyped execution; raw mismatches can get stuck. -/
def stepOp (s : State) : Op → Outcome
  | .pushI x => .next {s with pc := s.pc + 1, stack := .int x :: s.stack}
  | .pushB x => .next {s with pc := s.pc + 1, stack := .bool x :: s.stack}
  | .load i =>
    match s.slots[i]? with
    | some v => .next {s with pc := s.pc + 1, stack := v :: s.stack}
    | none => .stuck
  | .store i =>
    match s.stack, s.slots[i]? with
    | v :: vs, some _ => .next ⟨s.pc + 1, vs, s.slots.set i v⟩
    | _, _ => .stuck
  | .add =>
    match s.stack with
    | .int b :: .int a :: tail => intResult s tail (checkedInt (a + b))
    | _ => .stuck
  | .div =>
    match s.stack with
    | .int b :: .int a :: tail => intResult s tail (checkedDiv a b)
    | _ => .stuck
  | .less =>
    match s.stack with
    | .int b :: .int a :: tail =>
      .next {s with pc := s.pc + 1, stack := .bool (decide (a < b)) :: tail}
    | _ => .stuck
  | .not =>
    match s.stack with
    | .bool x :: tail => .next {s with pc := s.pc + 1, stack := .bool (!x) :: tail}
    | _ => .stuck
  | .jump dst => .next {s with pc := dst}
  | .branchFalse dst =>
    match s.stack with
    | .bool b :: tail => .next {s with pc := if b then s.pc + 1 else dst, stack := tail}
    | _ => .stuck
  | .ret => match s.stack with | [v] => .done v | _ => .stuck
  | .call _ => .stuck

def step (p : Program) (s : State) : Outcome :=
  match p.code[s.pc]? with
  | some op => stepOp s op
  | none => .stuck

def localSafe (p : Program) (edges : List Edge) : Outcome → Prop
  | .next s => (s.pc, types s.stack) ∈ edges ∧ types s.slots = p.slotTypes
  | .done v => kind v = p.retTy
  | .checked _ => True
  | .stuck => False

theorem slot_type_at (p : Program) (slots : List Val) (i : Nat)
    (h : types slots = p.slotTypes) :
    p.slotTypes[i]? = Option.map kind slots[i]? := by
  rw [← h]
  exact List.getElem?_map

theorem set_preserves_slot_types (slots : List Val) (i : Nat) (v : Val)
    (h : (types slots)[i]? = some (kind v)) :
    types (slots.set i v) = types slots := by
  obtain ⟨hi, hv⟩ := List.getElem?_eq_some_iff.mp h
  simp only [types, List.map_set]
  change (types slots).set i (kind v) = types slots
  rw [← hv, List.set_getElem_self hi]

theorem int_result_safe (p : Program) (s : State) (tail : List Val)
    (h : types s.slots = p.slotTypes) (res : Except CheckedError Int) :
    localSafe p [(s.pc + 1, .int :: types tail)] (intResult s tail res) := by
  cases res <;> simp [intResult, localSafe, types, kind] <;> exact h

/-- Static local transfer proves the independent step's shape, slot typing and
    terminal classification; cannot merely assume dynamic safety. -/
theorem transfer_sound (p : Program) (s : State) (op : Op) (edges : List Edge)
    (hslot : types s.slots = p.slotTypes)
    (h : transfer p s.pc op (types s.stack) = some edges) :
    localSafe p edges (stepOp s op) := by
  rcases s with ⟨pc, stack, slots⟩
  change types slots = p.slotTypes at hslot
  cases op with
  | pushI x => simp [transfer] at h; subst edges; simp [stepOp, localSafe, types, kind] <;> exact hslot
  | pushB x => simp [transfer] at h; subst edges; simp [stepOp, localSafe, types, kind] <;> exact hslot
  | load i =>
    have ht := slot_type_at p slots i hslot
    cases e : slots[i]? with
    | none => simp [transfer, ht, e] at h
    | some v =>
      simp [transfer, ht, e] at h
      subst edges
      simp [stepOp, e, localSafe, types, kind] <;> exact hslot
  | store i =>
    have ht := slot_type_at p slots i hslot
    cases stack with
    | nil => simp [transfer, types] at h
    | cons v vs =>
      cases e : slots[i]? with
      | none => simp [transfer, types, ht, e] at h
      | some old =>
        by_cases hk : kind old = kind v
        · simp [transfer, types, ht, e, hk] at h
          subst edges
          have he : (types slots)[i]? = some (kind v) := by
            rw [hslot, ht, e, Option.map_some, hk]
          simp [stepOp, e, localSafe, set_preserves_slot_types slots i v he, hslot] <;> rfl
        · simp [transfer, types, ht, e, hk] at h
  | add =>
    cases stack with
    | nil => simp [transfer, types] at h
    | cons b rest =>
      cases rest with
      | nil => cases b <;> simp [transfer, types, kind] at h
      | cons a tail =>
        cases b <;> cases a <;> simp [transfer, types, kind] at h
        subst edges
        exact int_result_safe p _ tail hslot _
  | div =>
    cases stack with
    | nil => simp [transfer, types] at h
    | cons b rest =>
      cases rest with
      | nil => cases b <;> simp [transfer, types, kind] at h
      | cons a tail =>
        cases b <;> cases a <;> simp [transfer, types, kind] at h
        subst edges
        exact int_result_safe p _ tail hslot _
  | less =>
    cases stack with
    | nil => simp [transfer, types] at h
    | cons b rest =>
      cases rest with
      | nil => cases b <;> simp [transfer, types, kind] at h
      | cons a tail =>
        cases b <;> cases a <;> simp [transfer, types, kind] at h
        subst edges
        simp [stepOp, localSafe, types, kind] <;> exact hslot
  | not =>
    cases stack with
    | nil => simp [transfer, types] at h
    | cons v vs =>
      cases v <;> simp [transfer, types, kind] at h
      subst edges
      simp [stepOp, localSafe, types, kind] <;> exact hslot
  | jump dst =>
    simp [transfer] at h
    subst edges
    simp [stepOp, localSafe, hslot]
  | branchFalse dst =>
    cases stack with
    | nil => simp [transfer, types] at h
    | cons v vs =>
      cases v with
      | int _ => simp [transfer, types, kind] at h
      | bool b =>
        simp [transfer, types, kind] at h
        subst edges
        cases b <;> simp [stepOp, localSafe, types] <;> exact hslot
  | ret =>
    cases stack with
    | nil => simp [transfer, types] at h
    | cons v vs =>
      cases vs with
      | nil =>
        by_cases ht : kind v = p.retTy
        · simp [transfer, types, ht] at h
          subst edges
          simp [stepOp, localSafe, ht]
        · simp [transfer, types, ht] at h
      | cons w ws => simp [transfer, types] at h
  | call i => simp [transfer] at h

theorem verified_local (p : Program) (s : State) (hv : verify p = true) (ht : Typed p s) :
    ∃ op edges, p.code[s.pc]? = some op ∧
      transfer p s.pc op (types s.stack) = some edges ∧
      ∀ e ∈ edges, p.sigs[e.1]? = some e.2 := by
  obtain ⟨hlen, _, hall⟩ := by simpa [verify, Bool.and_eq_true_iff] using hv
  have hs : s.pc < p.sigs.length := (List.getElem?_eq_some_iff.mp ht.1).1
  have hc : s.pc < p.code.length := by omega
  have hcheck := hall s.pc hc
  rw [checkAt, List.getElem?_eq_getElem hc, ht.1] at hcheck
  cases e : transfer p s.pc p.code[s.pc] (types s.stack) with
  | none => simp [e] at hcheck
  | some edges =>
    simp only [e] at hcheck
    refine ⟨p.code[s.pc], edges, List.getElem?_eq_getElem hc, e, ?_⟩
    intro edge he
    exact of_decide_eq_true (List.all_eq_true.mp hcheck edge he)

def safeOutcome (p : Program) : Outcome → Prop
  | .next s => Typed p s
  | .done v => kind v = p.retTy
  | .checked _ => True
  | .stuck => False

/-- The real model's next-step progress/type preservation (or typed terminal). -/
theorem step_safe (p : Program) (s : State) (hv : verify p = true)
    (ht : Typed p s) : safeOutcome p (step p s) := by
  obtain ⟨op, edges, hop, htr, hedge⟩ := verified_local p s hv ht
  rw [step, hop]
  change safeOutcome p (stepOp s op)
  have h := transfer_sound p s op edges ht.2 htr
  cases e : stepOp s op with
  | next t =>
    rw [e] at h
    exact ⟨hedge _ h.1, h.2⟩
  | done v => rw [e] at h; exact h
  | checked err => trivial
  | stuck => rw [e] at h; exact h

inductive RunResult where
  | returned (v : Val)
  | checked (e : CheckedError)
  | budget (s : State)
  | stuck
  deriving DecidableEq, Repr

def run (p : Program) : Nat → State → RunResult
  | 0, s => .budget s
  | fuel + 1, s =>
    match step p s with
    | .next t => run p fuel t
    | .done v => .returned v
    | .checked e => .checked e
    | .stuck => .stuck

def safeRun (p : Program) : RunResult → Prop
  | .returned v => kind v = p.retTy
  | .checked _ => True
  | .budget s => Typed p s
  | .stuck => False

theorem bounded_run_safe (p : Program) (fuel : Nat) (s : State)
    (hv : verify p = true) (ht : Typed p s) : safeRun p (run p fuel s) := by
  induction fuel generalizing s with
  | zero => exact ht
  | succ fuel ih =>
    have hs := step_safe p s hv ht
    cases e : step p s with
    | next t =>
      rw [e] at hs
      simp only [run, e]
      exact ih t hs
    | done v => simpa [run, e, safeRun, safeOutcome] using hs
    | checked err => simp [run, e, safeRun]
    | stuck => rw [e] at hs; exact False.elim hs

-- Actual finite certificates and independent executable controls.
def branchProgram (b : Bool) : Program :=
  ⟨[.pushB b, .branchFalse 4, .pushI 1, .jump 5, .pushI 2, .store 0, .load 0, .ret],
   [[], [.bool], [], [.int], [], [.int], [], [.int]], [.int], .int⟩
def initial : State := ⟨0, [], [.int 0]⟩
example : verify (branchProgram true) = true := by decide
example : verify (branchProgram false) = true := by decide
example : Typed (branchProgram true) initial := by decide
example : run (branchProgram true) 9 initial = .returned (.int 1) := by decide
example : run (branchProgram false) 9 initial = .returned (.int 2) := by decide

def wrongTarget : Program := {branchProgram true with code := (branchProgram true).code.set 3 (.jump 99)}
def wrongJoin : Program := {branchProgram true with code := (branchProgram true).code.set 2 (.pushB false)}
def wrongDepth : Program := {branchProgram true with code := (branchProgram true).code.set 2 (.jump 5)}
def wrongCondition : Program := {branchProgram true with code := (branchProgram true).code.set 0 (.pushI 1)}
def wrongSlot : Program := {branchProgram true with code := (branchProgram true).code.set 5 (.store 1)}
def wrongSlotKind : Program := {branchProgram true with slotTypes := [.bool]}
def wrongRet : Program := {branchProgram true with retTy := .bool}
def fallthrough : Program := ⟨[.pushI 0], [[]], [], .int⟩
example : verify wrongTarget = false := by decide
example : verify wrongJoin = false := by decide
example : verify wrongDepth = false := by decide
example : verify wrongCondition = false := by decide
example : verify wrongSlot = false := by decide
example : verify wrongSlotKind = false := by decide
example : verify wrongRet = false := by decide
example : verify fallthrough = false := by decide
example : ¬ Typed (branchProgram true) ⟨0, [], [.bool false]⟩ := by decide

-- Same earlier-signature-shaped check, not admitted call execution.
def callSignature (parameters : List Ty) (ret : Ty) (ts : List Ty) : Option (List Ty) :=
  if ts.take parameters.length = parameters.reverse && parameters.length ≤ ts.length
    then some (ret :: ts.drop parameters.length) else none
example : callSignature [.int,.bool] .int [.bool,.int,.bool] = some [.int,.bool] := by decide
example : callSignature [.int,.bool] .int [.int,.int] = none := by decide
example : callSignature [.int,.bool] .int [.bool] = none := by decide
example : verify ⟨[.call 0,.ret], [[],[.int]], [],.int⟩ = false := by decide

def loopProgram : Program :=
  ⟨[.pushB false,.branchFalse 0,.pushI 1,.ret],
   [[],[.bool],[],[.int]], [], .int⟩
example : verify loopProgram = true := by decide
example : run loopProgram 3 ⟨0,[],[]⟩ = .budget ⟨1,[.bool false],[]⟩ := by decide
example : safeRun loopProgram (run loopProgram 100 ⟨0,[],[]⟩) :=
  bounded_run_safe _ _ _ (by decide) (by decide)

def arithmeticProgram (op : Op) (a b : Int) : Program :=
  ⟨[.pushI a,.pushI b, op,.ret], [[],[.int],[.int,.int],[.int]], [], .int⟩
example : verify (arithmeticProgram .add 9223372036854775807 1) = true := by decide
example : run (arithmeticProgram .add 9223372036854775807 1) 4 ⟨0,[],[]⟩ = .checked .overflow := by decide
example : verify (arithmeticProgram .div 3 0) = true := by decide
example : run (arithmeticProgram .div 3 0) 4 ⟨0,[],[]⟩ = .checked .zeroDivisor := by decide
example : run (arithmeticProgram .div (-7) 2) 4 ⟨0,[],[]⟩ = .returned (.int (-3)) := by decide

-- A real admission boundary: valid declared slot signature is not a proof
-- that the runtime slot file started with matching tags.
def boolSlotRead : Program :=
  ⟨[.load 0,.not,.ret], [[],[.bool],[.bool]], [.bool], .bool⟩
def badInitial : State := ⟨0,[],[.int 0]⟩
example : verify boolSlotRead = true := by decide
example : Typed boolSlotRead ⟨0,[],[.bool false]⟩ := by decide
example : ¬ Typed boolSlotRead badInitial := by decide
example : run boolSlotRead 3 ⟨0,[],[.bool false]⟩ = .returned (.bool true) := by decide
example : run boolSlotRead 3 badInitial = .stuck := by decide

def compareProgram : Program :=
  ⟨[.pushI 4,.pushI 9,.less,.not,.ret],
   [[],[.int],[.int,.int],[.bool],[.bool]], [], .bool⟩
example : verify compareProgram = true := by decide
example : run compareProgram 5 ⟨0,[],[]⟩ = .returned (.bool false) := by decide
example : verify ⟨[.add,.ret],[[],[.int]],[],.int⟩ = false := by decide

-- Certifying the entry is useful, but the theorem explicitly takes an arbitrary
-- typed state and does not prove the caller establishes initialized slots.
theorem verified_entry (p : Program) (slots : List Val)
    (hv : verify p = true) (hs : types slots = p.slotTypes) :
    Typed p ⟨0,[],slots⟩ := by
  obtain ⟨_, he, _⟩ := by simpa [verify, Bool.and_eq_true_iff] using hv
  exact ⟨he,hs⟩

theorem bounded_entry_safe (p : Program) (slots : List Val) (fuel : Nat)
    (hv : verify p = true) (hs : types slots = p.slotTypes) :
    safeRun p (run p fuel ⟨0,[],slots⟩) :=
  bounded_run_safe p fuel _ hv (verified_entry p slots hv hs)

#print axioms verified_entry
#print axioms bounded_entry_safe

#print axioms transfer_sound
#print axioms verified_local
#print axioms step_safe
#print axioms bounded_run_safe

end Lab104
