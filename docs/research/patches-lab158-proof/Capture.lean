import Std

namespace Lab158Proof

inductive Outcome (L : Type) (P : L → Type) (V : Type) where
  | success (value : V)
  | transfer (label : L) (payload : P label)

structure Obs (L : Type) (P : L → Type) (V N : Type) where
  result : Outcome L P V
  notes : List N

variable {L : Type} {P : L → Type} {V N : Type}

abbrev ClosedRow (L : Type) := L → Bool

def Allowed (r : ClosedRow L) : Outcome L P V → Prop
  | .success _ => True
  | .transfer l _ => r l = true

instance (r : ClosedRow L) (o : Outcome L P V) : Decidable (Allowed r o) := by
  cases o <;> unfold Allowed <;> infer_instance

def rowOr (a b : ClosedRow L) : ClosedRow L :=
  fun l => a l || b l

theorem allowed_left (a b : ClosedRow L) (o : Outcome L P V)
    (h : Allowed a o) : Allowed (rowOr a b) o := by
  cases o <;> simp_all [Allowed,rowOr]

theorem allowed_right (a b : ClosedRow L) (o : Outcome L P V)
    (h : Allowed b o) : Allowed (rowOr a b) o := by
  cases o <;> simp_all [Allowed,rowOr]

/-- Value data only; latent row membership attached to exact dependent
    payload. No code, body, continuation, or trace stored. -/
structure Captured (L : Type) (P : L → Type) (V : Type) (r : ClosedRow L) where
  saved : Outcome L P V
  membership : Allowed r saved

def capture (r : ClosedRow L) (o : Obs L P V N) (h : Allowed r o.result) :
    Obs L P (Captured L P V r) N :=
  ⟨.success ⟨o.result,h⟩,o.notes⟩

def resume {r : ClosedRow L} (c : Captured L P V r) : Obs L P V N :=
  ⟨c.saved,[]⟩

theorem capture_outward_empty (r : ClosedRow L) (o : Obs L P V N) (h : Allowed r o.result) :
    Allowed (fun _ => false) (capture r o h).result := by trivial

theorem resume_bound {r : ClosedRow L} (c : Captured L P V r) :
    Allowed r (resume (N := N) c).result := c.membership

theorem capture_resume (r : ClosedRow L) (o : Obs L P V N) (h : Allowed r o.result) :
    (capture r o h).result = .success ⟨o.result,h⟩ ∧
    (capture r o h).notes = o.notes ∧
    resume ⟨o.result,h⟩ = (⟨o.result,[]⟩ : Obs L P V N) := ⟨rfl,rfl,rfl⟩

/-- Already-admitted total thunk; these proofs do not derive termination
    or actual checker safety from the latent row. -/
structure Thunk (L : Type) (P : L → Type) (V N : Type) (r : ClosedRow L) where
  run : Unit → Obs L P V N
  safe : ∀ u, Allowed r (run u).result

/-- Argument acquisition is ordinary evaluation, not interpreted as data.
    The pure thunk body only contributes its own observation after success. -/
def captureArg (r : ClosedRow L) (arg : Obs L P (Thunk L P V N r) N) :
    Obs L P (Captured L P V r) N :=
  match arg.result with
  | .transfer l p => ⟨.transfer l p,arg.notes⟩
  | .success t =>
    let body := t.run ()
    ⟨.success ⟨body.result,t.safe ()⟩,arg.notes ++ body.notes⟩

theorem captureArg_bound (r acquisition : ClosedRow L)
    (arg : Obs L P (Thunk L P V N r) N) (h : Allowed acquisition arg.result) :
    Allowed acquisition (captureArg r arg).result := by
  cases arg with
  | mk outcome notes =>
    cases outcome with
    | success t => trivial
    | transfer l p => exact h

theorem acquisition_transfer (r : ClosedRow L) (l : L) (p : P l) (notes : List N) :
    captureArg (V := V) r ⟨.transfer l p,notes⟩ = ⟨.transfer l p,notes⟩ := rfl

theorem acquisition_success (r : ClosedRow L) (t : Thunk L P V N r) (notes : List N) :
    captureArg r ⟨.success t,notes⟩ =
      ⟨.success ⟨(t.run ()).result,t.safe ()⟩,notes ++ (t.run ()).notes⟩ := rfl

/-- Resume adds only the stored latent bound; acquiring the Captured value
    may itself have transferred and is still evaluated normally. -/
def resumeArg {r : ClosedRow L} (arg : Obs L P (Captured L P V r) N) : Obs L P V N :=
  match arg.result with
  | .transfer l p => ⟨.transfer l p,arg.notes⟩
  | .success c => ⟨c.saved,arg.notes⟩

theorem resumeArg_bound {r : ClosedRow L} (acquisition : ClosedRow L)
    (arg : Obs L P (Captured L P V r) N) (h : Allowed acquisition arg.result) :
    Allowed (rowOr acquisition r) (resumeArg arg).result := by
  cases arg with
  | mk outcome notes =>
    cases outcome with
    | success c => exact allowed_right acquisition r c.saved c.membership
    | transfer l p => exact allowed_left acquisition r (.transfer l p) h

theorem resume_after_capture (r : ClosedRow L) (o : Obs L P V N) (h : Allowed r o.result) :
    resumeArg (capture r o h) = o := by cases o; rfl

theorem no_label_in_empty {l : L} {p : P l} :
    ¬ Allowed (fun _ => false) (.transfer l p : Outcome L P V) := by simp [Allowed]

/-- Repeated resuming reads the same immutable value. Prior trace remains
    outside Captured. The caller may handle each transfer independently. -/
def observeResume {r : ClosedRow L} (c : Captured L P V r) (prior : List N) :
    Outcome L P V × List N :=
  ((resume (N := N) c).result, prior ++ (resume (N := N) c).notes)

theorem repeated_resume {r : ClosedRow L} (c : Captured L P V r) (prior : List N) :
    observeResume c (observeResume c prior).2 = (c.saved,prior) ∧
    observeResume c prior = (c.saved,prior) := by simp [observeResume,resume]

abbrev CertifiedObs (L : Type) (P : L → Type) (V N : Type) (r : ClosedRow L) :=
  { o : Obs L P V N // Allowed r o.result }

def stored {r : ClosedRow L} (o : CertifiedObs L P V N r) : Captured L P V r :=
  ⟨o.val.result,o.property⟩

/-- All issued body observations are kept in traversal order, even if one
    is a transfer. Capture contributes data success rather than propagation. -/
def collect {r : ClosedRow L} (items : List (CertifiedObs L P V N r)) :
    Obs L P (List (Captured L P V r)) N :=
  ⟨.success (items.map stored),items.flatMap (fun x => x.val.notes)⟩

theorem collection_exact {r : ClosedRow L} (items : List (CertifiedObs L P V N r)) :
    (collect items).result = .success (items.map stored) ∧
    (collect items).notes = items.flatMap (fun x => x.val.notes) ∧
    (items.map stored).map Captured.saved = items.map (fun x => x.val.result) := by
  exact ⟨rfl,rfl,by simp [List.map_map,stored,Function.comp_def]⟩

theorem collection_index {r : ClosedRow L} (items : List (CertifiedObs L P V N r))
    (i : Nat) :
    ((items.map stored)[i]?).map Captured.saved = (items[i]?).map (fun x => x.val.result) := by
  simp [List.getElem?_map,Option.map_map,stored,Function.comp_def]

/-- Pure replay in order: retain first actual transfer and do not resume
    later captured values in this one sequence. No prior body notes present. -/
def firstOutcome : List (Outcome L P V) → Outcome L P (List V)
  | [] => .success []
  | .transfer l p :: _ => .transfer l p
  | .success v :: rest =>
    match firstOutcome rest with
    | .success vs => .success (v :: vs)
    | .transfer l p => .transfer l p

def replay {r : ClosedRow L} (items : List (Captured L P V r)) : Obs L P (List V) N :=
  ⟨firstOutcome (items.map Captured.saved),[]⟩

theorem replay_collection {r : ClosedRow L} (items : List (CertifiedObs L P V N r)) :
    replay (N := N) (items.map stored) =
      ⟨firstOutcome (items.map (fun x => x.val.result)),[]⟩ := by
  unfold replay
  rw [(collection_exact items).2.2]

theorem first_bound (r : ClosedRow L) (items : List (Outcome L P V))
    (h : ∀ x ∈ items, Allowed r x) : Allowed r (firstOutcome items) := by
  induction items with
  | nil => trivial
  | cons o rest ih =>
    have hs := h o (List.mem_cons_self ..)
    have ht := ih (fun x hx => h x (List.mem_cons_of_mem _ hx))
    cases o with
    | transfer l p => exact hs
    | success v =>
      simp only [firstOutcome]
      cases he : firstOutcome rest with
      | success vs => trivial
      | transfer l p => simpa [he] using ht

theorem replay_bound {r : ClosedRow L} (items : List (Captured L P V r)) :
    Allowed r (replay (N := N) items).result := by
  apply first_bound
  intro x hx
  obtain ⟨c,_,he⟩ := List.mem_map.mp hx
  subst x; exact c.membership

theorem first_transfer_prefix (before after : List (Outcome L P V)) (l : L) (p : P l)
    (h : ∀ o ∈ before, ∃ v, o = .success v) :
    firstOutcome (before ++ .transfer l p :: after) = .transfer l p := by
  induction before with
  | nil => rfl
  | cons o xs ih =>
    obtain ⟨v,hv⟩ := h o (List.mem_cons_self ..)
    subst o
    have ht := ih (fun o ho => h o (List.mem_cons_of_mem _ ho))
    simp only [List.cons_append,firstOutcome,ht]

/-- Combine capture observation with the later replay observation, not a
    second execution of the original thunk. Stored collection data is
    always success; later replay can transfer once, in stored order. -/
def collectThenReplay {r : ClosedRow L} (items : List (CertifiedObs L P V N r)) :
    Obs L P (List V) N :=
  ⟨(replay (N := N) (items.map stored)).result,(collect items).notes ++ (replay (N := N) (items.map stored)).notes⟩

theorem collect_then_replay_exact {r : ClosedRow L} (items : List (CertifiedObs L P V N r)) :
    collectThenReplay items =
      ⟨firstOutcome (items.map (fun x => x.val.result)),items.flatMap (fun x => x.val.notes)⟩ := by
  simp [collectThenReplay,replay_collection,collect]

/-- Fictional heterogeneous actual fixture shape, values not arbitrary labels. -/
inductive Label where | current | invalid
  deriving DecidableEq
structure Item where
  key : String
  current : Int
  target : Int
  deriving DecidableEq
def Payload : Label → Type
  | .current => Item
  | .invalid => List String
def full : ClosedRow Label := fun _ => true
def currentOnly : ClosedRow Label := fun l => decide (l = .current)
abbrev O := Obs Label Payload Int String
abbrev C := Captured Label Payload Int full
def item : Item := ⟨"a",3,3⟩
def successObs : O := ⟨.success 3,["visit:ok","end:ok"]⟩
def currentObs : O := ⟨.transfer .current item,["visit:a","end:a"]⟩
def invalidObs : O := ⟨.transfer .invalid ["bad","negative"],["visit:bad","end:bad"]⟩
def citem : C := ⟨currentObs.result,by decide⟩

example : resume (N := String) citem = ⟨.transfer .current item,[]⟩ := rfl
example : resumeArg (capture full successObs (by trivial)) = successObs := rfl
example : resumeArg (capture full currentObs (by decide)) = currentObs := rfl
example : resumeArg (capture full invalidObs (by decide)) = invalidObs := rfl
example : captureArg (V := Int) full (⟨.transfer .invalid ["acquisition"],["arg"]⟩ : Obs Label Payload (Thunk Label Payload Int String full) String) =
    ⟨.transfer .invalid ["acquisition"],["arg"]⟩ := rfl
example : ¬ Allowed currentOnly invalidObs.result := by decide
example : ¬ Allowed (fun _ => false) currentObs.result := by decide
example : observeResume citem (observeResume citem ["visit:a","end:a"]).2 =
    (.transfer .current item,["visit:a","end:a"]) := rfl
def cohort : List (CertifiedObs Label Payload Int String full) :=
  [⟨successObs,by trivial⟩,⟨currentObs,by decide⟩,⟨invalidObs,by decide⟩]
example : (collect cohort).notes = ["visit:ok","end:ok","visit:a","end:a","visit:bad","end:bad"] := rfl
example : ((cohort.map stored).map Captured.saved) =
    [.success 3,.transfer .current item,.transfer .invalid ["bad","negative"]] := rfl
example : collectThenReplay cohort =
    ⟨.transfer .current item,["visit:ok","end:ok","visit:a","end:a","visit:bad","end:bad"]⟩ := rfl
example : collectThenReplay ([] : List (CertifiedObs Label Payload Int String full)) =
    ⟨.success [],[]⟩ := rfl
example : (resume (N := String) citem).notes ≠ currentObs.notes := by decide
example : (resume (N := String) citem).result ≠ (.success 3 : Outcome Label Payload Int) := by
  intro h; contradiction
example : (resume (N := String) citem).result ≠
    (.transfer .current ⟨"corrupted",3,3⟩ : Outcome Label Payload Int) := by
  intro h
  have he : item = (⟨"corrupted",3,3⟩ : Item) := by injection h
  exact (show item ≠ (⟨"corrupted",3,3⟩ : Item) by decide) he

#print axioms capture_outward_empty
#print axioms resume_bound
#print axioms capture_resume
#print axioms captureArg_bound
#print axioms resumeArg_bound
#print axioms resume_after_capture
#print axioms repeated_resume
#print axioms collection_exact
#print axioms collection_index
#print axioms replay_collection
#print axioms replay_bound
#print axioms first_transfer_prefix
#print axioms collect_then_replay_exact

end Lab158Proof
