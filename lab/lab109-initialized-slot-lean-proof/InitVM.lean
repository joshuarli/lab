import TypedVM

namespace Lab109
open Lab104

abbrev InitSet := List Nat

structure CertifiedProgram where
  base : Program
  args : Nat
  initAt : List InitSet
  deriving DecidableEq, Repr

def subset (a b : InitSet) : Bool := a.all fun i => decide (i ∈ b)

theorem subset_spec {a b : InitSet} (h : subset a b = true) :
    ∀ i ∈ a, i ∈ b := by
  simpa [subset] using h

/-- Every shared successor fact is available on both incoming post-states.
    A certificate may deliberately forget intersection members; it cannot invent one. -/
theorem join_intersection (dst left right : InitSet)
    (hl : subset dst left = true) (hr : subset dst right = true) :
    ∀ j ∈ dst, j ∈ left ∧ j ∈ right :=
  fun j hj => ⟨subset_spec hl j hj, subset_spec hr j hj⟩

def afterInit (op : Op) (is : InitSet) : Option InitSet :=
  match op with
  | .load i => if i ∈ is then some is else none
  | .store i => some (i :: is)
  | _ => some is

def initEdge (p : CertifiedProgram) (post : InitSet) (e : Edge) : Bool :=
  match p.initAt[e.1]? with
  | some target => subset target post
  | none => false

def checkInitAt (p : CertifiedProgram) (pc : Nat) : Bool :=
  match p.base.code[pc]?, p.base.sigs[pc]?, p.initAt[pc]? with
  | some op, some ts, some is =>
    is.all (fun i => decide (i < p.base.slotTypes.length)) &&
    (match afterInit op is, transfer p.base pc op ts with
    | some post, some edges => edges.all (initEdge p post)
    | _, _ => false)
  | _, _, _ => false

def entryInit (p : CertifiedProgram) : Bool :=
  match p.initAt[0]? with
  | some is => subset is (List.range p.args)
  | none => false

def verifyInit (p : CertifiedProgram) : Bool :=
  verify p.base &&
  (decide (p.initAt.length = p.base.code.length) &&
   (decide (p.args ≤ p.base.slotTypes.length) &&
    (entryInit p && (List.range p.base.code.length).all (checkInitAt p))))

/-- Only claimed initialized cells need correct tags, not the complete file. -/
def SlotsGood (p : Program) (is : InitSet) (slots : List Val) : Prop :=
  slots.length = p.slotTypes.length ∧
  ∀ i ∈ is, ∃ v, slots[i]? = some v ∧ p.slotTypes[i]? = some (kind v)

def StateOK (p : CertifiedProgram) (s : State) : Prop :=
  ∃ is, p.initAt[s.pc]? = some is ∧
    p.base.sigs[s.pc]? = some (types s.stack) ∧ SlotsGood p.base is s.slots

def ArgsGood (p : CertifiedProgram) (slots : List Val) : Prop :=
  SlotsGood p.base (List.range p.args) slots

theorem slots_subset (p : Program) (a b : InitSet) (slots : List Val)
    (hsub : ∀ i ∈ a, i ∈ b) (h : SlotsGood p b slots) :
    SlotsGood p a slots :=
  ⟨h.1, fun i hi => h.2 i (hsub i hi)⟩

theorem store_good (p : Program) (is : InitSet) (slots : List Val) (i : Nat) (v : Val)
    (h : SlotsGood p is slots) (hv : p.slotTypes[i]? = some (kind v)) :
    SlotsGood p (i :: is) (slots.set i v) := by
  have hb := (List.getElem?_eq_some_iff.mp hv).1
  have hi : i < slots.length := by rw [h.1]; exact hb
  refine ⟨by simp [h.1], ?_⟩
  intro j hj
  by_cases he : j = i
  · subst j
    exact ⟨v, List.getElem?_set_self hi, hv⟩
  · have hm : j ∈ is := (List.mem_cons.mp hj).resolve_left he
    obtain ⟨old, hold, ht⟩ := h.2 j hm
    refine ⟨old, ?_, ht⟩
    rw [List.getElem?_set_ne (Ne.symm he)]
    exact hold

def localSafe (p : Program) (edges : List Edge) (post : InitSet) : Outcome → Prop
  | .next s => (s.pc, types s.stack) ∈ edges ∧ SlotsGood p post s.slots
  | .done v => kind v = p.retTy
  | .checked _ => True
  | .stuck => False

theorem int_result_safe_init (p : Program) (s : State) (tail : List Val)
    (is : InitSet) (h : SlotsGood p is s.slots) (res : Except CheckedError Int) :
    localSafe p [(s.pc + 1, .int :: types tail)] is (intResult s tail res) := by
  cases res <;> simp [intResult, localSafe, types, kind, h]

/-- Refined local preservation uses the exact imported LAB104 transfer and
    independent step, but no longer requires all actual slot tags to match. -/
theorem transfer_sound_init (p : Program) (s : State) (op : Op) (edges : List Edge)
    (is post : InitSet) (hslot : SlotsGood p is s.slots)
    (h : transfer p s.pc op (types s.stack) = some edges)
    (ha : afterInit op is = some post) :
    localSafe p edges post (stepOp s op) := by
  rcases s with ⟨pc, stack, slots⟩
  change SlotsGood p is slots at hslot
  cases op with
  | pushI x =>
    simp [transfer] at h
    simp [afterInit] at ha
    subst edges; subst post
    simp [stepOp, localSafe, types, kind, hslot]
  | pushB x =>
    simp [transfer] at h
    simp [afterInit] at ha
    subst edges; subst post
    simp [stepOp, localSafe, types, kind, hslot]
  | load i =>
    by_cases hm : i ∈ is
    · simp [afterInit, hm] at ha
      subst post
      obtain ⟨v, hv, ht⟩ := hslot.2 i hm
      simp [transfer, ht] at h
      subst edges
      simp [stepOp, hv, localSafe, types, kind, hslot]
    · simp [afterInit, hm] at ha
  | store i =>
    simp [afterInit] at ha
    subst post
    cases stack with
    | nil => simp [transfer, types] at h
    | cons v vs =>
      by_cases ht : p.slotTypes[i]? = some (kind v)
      · simp [transfer, types, ht] at h
        subst edges
        have hb := (List.getElem?_eq_some_iff.mp ht).1
        have hi : i < slots.length := by rw [hslot.1]; exact hb
        simp [stepOp, List.getElem?_eq_getElem hi, localSafe, store_good p is slots i v hslot ht] <;> rfl
      · simp [transfer, types, ht] at h
  | add =>
    simp [afterInit] at ha
    subst post
    cases stack with
    | nil => simp [transfer, types] at h
    | cons b rest =>
      cases rest with
      | nil => cases b <;> simp [transfer, types, kind] at h
      | cons a tail =>
        cases b <;> cases a <;> simp [transfer, types, kind] at h
        subst edges
        exact int_result_safe_init p _ tail is hslot _
  | div =>
    simp [afterInit] at ha
    subst post
    cases stack with
    | nil => simp [transfer, types] at h
    | cons b rest =>
      cases rest with
      | nil => cases b <;> simp [transfer, types, kind] at h
      | cons a tail =>
        cases b <;> cases a <;> simp [transfer, types, kind] at h
        subst edges
        exact int_result_safe_init p _ tail is hslot _
  | less =>
    simp [afterInit] at ha
    subst post
    cases stack with
    | nil => simp [transfer, types] at h
    | cons b rest =>
      cases rest with
      | nil => cases b <;> simp [transfer, types, kind] at h
      | cons a tail =>
        cases b <;> cases a <;> simp [transfer, types, kind] at h
        subst edges
        simp [stepOp, localSafe, types, kind, hslot]
  | not =>
    simp [afterInit] at ha
    subst post
    cases stack with
    | nil => simp [transfer, types] at h
    | cons v vs =>
      cases v <;> simp [transfer, types, kind] at h
      subst edges
      simp [stepOp, localSafe, types, kind, hslot]
  | jump dst =>
    simp [afterInit] at ha
    simp [transfer] at h
    subst post; subst edges
    simp [stepOp, localSafe, hslot]
  | branchFalse dst =>
    simp [afterInit] at ha
    subst post
    cases stack with
    | nil => simp [transfer, types] at h
    | cons v vs =>
      cases v with
      | int _ => simp [transfer, types, kind] at h
      | bool b =>
        simp [transfer, types, kind] at h
        subst edges
        cases b <;> simp [stepOp, localSafe, types, hslot]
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

/-- LAB104's verified_local needs full Typed. This direct extraction needs
    only the stack signature, so it does not assume the stronger slot invariant. -/
theorem static_certificate (p : Program) (s : State) (hv : verify p = true)
    (hs : p.sigs[s.pc]? = some (types s.stack)) :
    ∃ op edges, p.code[s.pc]? = some op ∧
      transfer p s.pc op (types s.stack) = some edges ∧
      ∀ e ∈ edges, p.sigs[e.1]? = some e.2 := by
  obtain ⟨hlen, _, hall⟩ := by simpa [verify, Bool.and_eq_true_iff] using hv
  have hi : s.pc < p.sigs.length := (List.getElem?_eq_some_iff.mp hs).1
  have hc : s.pc < p.code.length := by omega
  have hcheck := hall s.pc hc
  rw [checkAt, List.getElem?_eq_getElem hc, hs] at hcheck
  cases e : transfer p s.pc p.code[s.pc] (types s.stack) with
  | none => simp [e] at hcheck
  | some edges =>
    simp only [e] at hcheck
    refine ⟨p.code[s.pc], edges, List.getElem?_eq_getElem hc, e, ?_⟩
    intro edge he
    exact of_decide_eq_true (List.all_eq_true.mp hcheck edge he)

theorem verified_init_local (p : CertifiedProgram) (s : State) (is : InitSet)
    (hv : verifyInit p = true) (hi : p.initAt[s.pc]? = some is)
    (hs : p.base.sigs[s.pc]? = some (types s.stack)) :
    ∃ op edges post, p.base.code[s.pc]? = some op ∧
      transfer p.base s.pc op (types s.stack) = some edges ∧
      afterInit op is = some post ∧
      (∀ i ∈ is, i < p.base.slotTypes.length) ∧
      ∀ e ∈ edges, p.base.sigs[e.1]? = some e.2 ∧
        ∃ dst, p.initAt[e.1]? = some dst ∧ ∀ j ∈ dst, j ∈ post := by
  obtain ⟨hb, hlen, _, _, hall⟩ := by simpa [verifyInit, Bool.and_eq_true_iff] using hv
  obtain ⟨op, edges, hop, htr, hedge⟩ := static_certificate p.base s hb hs
  have hc : s.pc < p.base.code.length := (List.getElem?_eq_some_iff.mp hop).1
  have hcheck := hall s.pc hc
  simp only [checkInitAt, hop, hs, hi, htr] at hcheck
  cases e : afterInit op is with
  | none => simp [e] at hcheck
  | some post =>
    simp only [e, Bool.and_eq_true_iff] at hcheck
    refine ⟨op, edges, post, hop, htr, e, ?_, ?_⟩
    · intro j hj
      exact of_decide_eq_true (List.all_eq_true.mp hcheck.1 j hj)
    · intro edge he
      have hinit := List.all_eq_true.mp hcheck.2 edge he
      refine ⟨hedge edge he, ?_⟩
      unfold initEdge at hinit
      cases hd : p.initAt[edge.1]? with
      | none => simp [hd] at hinit
      | some dst =>
        rw [hd] at hinit
        exact ⟨dst, rfl, subset_spec hinit⟩

/-- Every executed load at an admitted partial state has a witnessed real
    present cell matching its declared tag, not only metadata. -/
theorem executed_load_initialized (p : CertifiedProgram) (s : State) (i : Nat)
    (hv : verifyInit p = true) (ht : StateOK p s)
    (hop : p.base.code[s.pc]? = some (.load i)) :
    ∃ is v, p.initAt[s.pc]? = some is ∧ i ∈ is ∧
      s.slots[i]? = some v ∧ p.base.slotTypes[i]? = some (kind v) := by
  obtain ⟨is, hi, hs, hg⟩ := ht
  obtain ⟨op, edges, post, hop', _, ha, _, _⟩ := verified_init_local p s is hv hi hs
  have he : op = .load i := Option.some.inj (hop'.symm.trans hop)
  subst op
  have hm : i ∈ is := by
    by_cases h : i ∈ is
    · exact h
    · simp [afterInit, h] at ha
  obtain ⟨v, hval, hty⟩ := hg.2 i hm
  exact ⟨is, v, hi, hm, hval, hty⟩

theorem executed_load_value (p : CertifiedProgram) (s : State) (i : Nat)
    (hv : verifyInit p = true) (ht : StateOK p s)
    (hop : p.base.code[s.pc]? = some (.load i)) :
    ∃ v, s.slots[i]? = some v ∧ p.base.slotTypes[i]? = some (kind v) ∧
      step p.base s = .next {s with pc := s.pc + 1, stack := v :: s.stack} := by
  obtain ⟨_, v, _, _, hv, hty⟩ := executed_load_initialized p s i hv ht hop
  exact ⟨v, hv, hty, by simp [step, hop, stepOp, hv]⟩

def safeOutcome (p : CertifiedProgram) : Outcome → Prop
  | .next s => StateOK p s
  | .done v => kind v = p.base.retTy
  | .checked _ => True
  | .stuck => False

theorem step_safe_init (p : CertifiedProgram) (s : State)
    (hv : verifyInit p = true) (ht : StateOK p s) :
    safeOutcome p (step p.base s) := by
  obtain ⟨is, hi, hs, hg⟩ := ht
  obtain ⟨op, edges, post, hop, htr, ha, _, hedge⟩ := verified_init_local p s is hv hi hs
  rw [step, hop]
  change safeOutcome p (stepOp s op)
  have h := transfer_sound_init p.base s op edges is post hg htr ha
  cases e : stepOp s op with
  | next target =>
    rw [e] at h
    obtain ⟨hstack, dst, hdst, hsub⟩ := hedge _ h.1
    exact ⟨dst, hdst, hstack, slots_subset p.base dst post target.slots hsub h.2⟩
  | done v => rw [e] at h; exact h
  | checked _ => trivial
  | stuck => rw [e] at h; exact h

def safeRun (p : CertifiedProgram) : RunResult → Prop
  | .returned v => kind v = p.base.retTy
  | .checked _ => True
  | .budget s => StateOK p s
  | .stuck => False

theorem bounded_run_safe_init (p : CertifiedProgram) (fuel : Nat) (s : State)
    (hv : verifyInit p = true) (ht : StateOK p s) :
    safeRun p (run p.base fuel s) := by
  induction fuel generalizing s with
  | zero => exact ht
  | succ fuel ih =>
    have hs := step_safe_init p s hv ht
    cases e : step p.base s with
    | next t =>
      rw [e] at hs
      simp only [run, e]
      exact ih t hs
    | done v => simpa [run, e, safeRun, safeOutcome] using hs
    | checked _ => simp [run, e, safeRun]
    | stuck => rw [e] at hs; exact False.elim hs

theorem initialized_entry (p : CertifiedProgram) (slots : List Val)
    (hv : verifyInit p = true) (hg : ArgsGood p slots) :
    StateOK p ⟨0,[],slots⟩ := by
  obtain ⟨hb, _, _, he, _⟩ := by simpa [verifyInit, Bool.and_eq_true_iff] using hv
  obtain ⟨_, hs, _⟩ := by simpa [verify, Bool.and_eq_true_iff] using hb
  unfold entryInit at he
  cases e : p.initAt[0]? with
  | none => simp [e] at he
  | some is =>
    rw [e] at he
    exact ⟨is, e, hs, slots_subset p.base is (List.range p.args) slots (subset_spec he) hg⟩

theorem bounded_entry_safe_init (p : CertifiedProgram) (fuel : Nat) (slots : List Val)
    (hv : verifyInit p = true) (hg : ArgsGood p slots) :
    safeRun p (run p.base fuel ⟨0,[],slots⟩) :=
  bounded_run_safe_init p fuel _ hv (initialized_entry p slots hv hg)

-- Actual executable fixtures on imported LAB104 model. No claim that these
-- are product source-lowering executions.
def fakeEntry : CertifiedProgram := ⟨boolSlotRead, 0, [[0],[0],[0]]⟩
def noInitLoad : CertifiedProgram := ⟨boolSlotRead, 0, [[],[],[]]⟩
example : verify boolSlotRead = true := by decide
example : run boolSlotRead 3 badInitial = .stuck := by decide
example : verifyInit fakeEntry = false := by decide
example : verifyInit noInitLoad = false := by decide
example : verifyInit ⟨boolSlotRead,0,[]⟩ = false := by decide

def dominating : CertifiedProgram :=
  ⟨⟨[.pushB true,.store 0,.load 0,.ret],[[],[.bool],[],[.bool]],[.bool],.bool⟩,
   0, [[],[],[0],[0]]⟩
example : verifyInit dominating = true := by decide
example : run dominating.base 4 badInitial = .returned (.bool true) := by decide

def oneBranchStore : Program :=
  ⟨[.pushB false,.branchFalse 4,.pushB true,.store 0,.load 0,.not,.ret],
   [[],[.bool],[],[.bool],[],[.bool],[.bool]], [.bool],.bool⟩
def claimedBranch : CertifiedProgram := ⟨oneBranchStore,0,[[],[],[],[],[0],[0],[0]]⟩
def honestBranch : CertifiedProgram := ⟨oneBranchStore,0,[[],[],[],[],[],[],[]]⟩
example : verify oneBranchStore = true := by decide
example : run oneBranchStore 7 badInitial = .stuck := by decide
example : verifyInit claimedBranch = false := by decide
example : verifyInit honestBranch = false := by decide

def zeroStoreLoop : Program :=
  ⟨[.pushB false,.branchFalse 5,.pushB true,.store 0,.jump 0,.load 0,.not,.ret],
   [[],[.bool],[],[.bool],[],[],[.bool],[.bool]], [.bool],.bool⟩
def claimedLoop : CertifiedProgram := ⟨zeroStoreLoop,0,[[],[],[],[],[0],[0],[0],[0]]⟩
def honestLoop : CertifiedProgram := ⟨zeroStoreLoop,0,[[],[],[],[],[0],[],[],[]]⟩
example : verify zeroStoreLoop = true := by decide
example : run zeroStoreLoop 8 badInitial = .stuck := by decide
example : verifyInit claimedLoop = false := by decide
example : verifyInit honestLoop = false := by decide

def bothBranches (b : Bool) : CertifiedProgram :=
  ⟨⟨[.pushB b,.branchFalse 5,.pushB true,.store 0,.jump 7,.pushB false,.store 0,.load 0,.ret],
     [[],[.bool],[],[.bool],[],[],[.bool],[],[.bool]], [.bool],.bool⟩,
   0,[[],[],[],[],[0],[],[],[0],[0]]⟩
example : verifyInit (bothBranches true) = true := by decide
example : verifyInit (bothBranches false) = true := by decide
example : run (bothBranches true).base 9 badInitial = .returned (.bool true) := by decide
example : run (bothBranches false).base 9 badInitial = .returned (.bool false) := by decide

def argProgram : CertifiedProgram :=
  ⟨⟨[.load 0,.ret],[[],[.bool]],[.bool,.bool],.bool⟩, 1, [[0],[0]]⟩
example : verifyInit argProgram = true := by decide
example : ArgsGood argProgram [.bool false,.int 0] := by
  constructor
  · rfl
  · intro i hi
    have : i = 0 := by simp [argProgram] at hi; omega
    subst i
    exact ⟨.bool false, rfl, rfl⟩
example : run argProgram.base 2 ⟨0,[],[.bool false,.int 0]⟩ = .returned (.bool false) := by decide
example : verifyInit {argProgram with args := 0} = false := by decide
example : verifyInit {argProgram with args := 3} = false := by decide
example : verifyInit {argProgram with initAt := [[0],[0,9]]} = false := by decide
example : verifyInit {argProgram with base := {argProgram.base with slotTypes := [.int,.bool]}} = false := by decide

def validLoop : CertifiedProgram :=
  ⟨⟨[.pushB true,.store 0,.pushB false,.branchFalse 2,.load 0,.ret],
     [[],[.bool],[],[.bool],[],[.bool]], [.bool],.bool⟩,
   0, [[],[],[0],[0],[0],[0]]⟩
example : verifyInit validLoop = true := by decide
example : safeRun validLoop (run validLoop.base 20 badInitial) := by
  apply bounded_entry_safe_init
  · decide
  · constructor
    · rfl
    · simp [validLoop]

-- An actual theorem instance starts with an incorrect tag in an uninitialized
-- local slot, not the stronger LAB104 all-slots welltyped hypothesis.
example : ArgsGood dominating [.int 0] := by
  constructor
  · rfl
  · simp [dominating]
example : safeRun dominating (run dominating.base 4 badInitial) :=
  bounded_entry_safe_init _ _ _ (by decide) (by constructor; rfl; simp [dominating])

#print axioms join_intersection
#print axioms executed_load_value
#print axioms store_good
#print axioms transfer_sound_init
#print axioms verified_init_local
#print axioms executed_load_initialized
#print axioms step_safe_init
#print axioms bounded_run_safe_init
#print axioms initialized_entry
#print axioms bounded_entry_safe_init

end Lab109
