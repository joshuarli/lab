import Std

namespace Lab127

abbrev Labels (n : Nat) := Fin n → Bool
abbrev Assignment (n m : Nat) := Fin m → Labels n

structure Row (n m : Nat) where
  labels : Labels n
  tails : Fin m → Option (Labels n)

def noneLabels : Labels n := fun _ => false
def orLabels (a b : Labels n) : Labels n := fun l => a l || b l
def andLabels (a b : Labels n) : Labels n := fun l => a l && b l
def diffLabels (a b : Labels n) : Labels n := fun l => a l && !b l

def allowed (t : Option (Labels n)) (l : Fin n) : Bool :=
  match t with
  | none => false
  | some mask => !mask l

def normalize (r : Row n m) : Row n m :=
  ⟨r.labels, fun v => (r.tails v).map (fun mask => orLabels mask r.labels)⟩

def empty : Row n m := ⟨noneLabels, fun _ => none⟩
def literal (l : Fin n) : Row n m := ⟨fun x => decide (x = l), fun _ => none⟩
def rowVar (v : Fin m) : Row n m :=
  ⟨noneLabels, fun x => if x = v then some noneLabels else none⟩

/-- Missing tail vs empty mask are different; a repeated variable uses
    intersection of the existing masks, never their union. -/
def mergeTail (a b : Option (Labels n)) : Option (Labels n) :=
  match a,b with
  | none, y => y
  | x, none => x
  | some x, some y => some (andLabels x y)

def union (a b : Row n m) : Row n m :=
  normalize ⟨orLabels a.labels b.labels, fun v => mergeTail (a.tails v) (b.tails v)⟩

def minus (r : Row n m) (removed : Labels n) : Row n m :=
  normalize ⟨diffLabels r.labels removed,
    fun v => (r.tails v).map (fun mask => orLabels mask removed)⟩

def Sem (r : Row n m) (σ : Assignment n m) (l : Fin n) : Prop :=
  r.labels l = true ∨ ∃ v, allowed (r.tails v) l = true ∧ σ v l = true

theorem allowed_mask (a : Option (Labels n)) (mask : Labels n) (l : Fin n) :
    allowed (a.map (fun x => orLabels x mask)) l = (allowed a l && !mask l) := by
  cases a with
  | none => simp [allowed]
  | some x =>
    change (!(x l || mask l)) = (!x l && !mask l)
    cases x l <;> cases mask l <;> rfl

theorem allowed_merge (a b : Option (Labels n)) (l : Fin n) :
    allowed (mergeTail a b) l = (allowed a l || allowed b l) := by
  cases a <;> cases b <;> simp [allowed, mergeTail, andLabels]

theorem normalize_sound (r : Row n m) (σ : Assignment n m) (l : Fin n) :
    Sem (normalize r) σ l ↔ Sem r σ l := by
  unfold Sem normalize
  simp only [allowed_mask, Bool.and_eq_true]
  cases r.labels l <;> simp

theorem union_sound (a b : Row n m) (σ : Assignment n m) (l : Fin n) :
    Sem (union a b) σ l ↔ Sem a σ l ∨ Sem b σ l := by
  unfold union
  rw [normalize_sound]
  unfold Sem
  simp only [orLabels, allowed_merge, Bool.or_eq_true]
  constructor
  · intro h
    rcases h with (ha | hb) | ⟨v,ha | hb,hσ⟩
    · exact Or.inl (Or.inl ha)
    · exact Or.inr (Or.inl hb)
    · exact Or.inl (Or.inr ⟨v,ha,hσ⟩)
    · exact Or.inr (Or.inr ⟨v,hb,hσ⟩)
  · intro h
    rcases h with (ha | ⟨v,ha,hσ⟩) | (hb | ⟨v,hb,hσ⟩)
    · exact Or.inl (Or.inl ha)
    · exact Or.inr ⟨v,Or.inl ha,hσ⟩
    · exact Or.inl (Or.inr hb)
    · exact Or.inr ⟨v,Or.inr hb,hσ⟩

theorem minus_sound (r : Row n m) (removed : Labels n) (σ : Assignment n m) (l : Fin n) :
    Sem (minus r removed) σ l ↔ Sem r σ l ∧ removed l = false := by
  unfold minus
  rw [normalize_sound]
  unfold Sem
  simp only [diffLabels, allowed_mask, Bool.and_eq_true]
  cases removed l <;> simp

theorem empty_sound (σ : Assignment n m) (l : Fin n) : ¬ Sem empty σ l := by
  simp [Sem,empty,noneLabels,allowed]

theorem literal_sound (x l : Fin n) (σ : Assignment n m) :
    Sem (literal x) σ l ↔ l = x := by
  simp [Sem,literal,allowed]

theorem variable_sound (v : Fin m) (σ : Assignment n m) (l : Fin n) :
    Sem (rowVar v) σ l ↔ σ v l = true := by
  unfold Sem rowVar
  simp only [noneLabels, Bool.false_eq_true, false_or]
  constructor
  · rintro ⟨w,h,hσ⟩
    by_cases he : w = v
    · simpa [he] using hσ
    · simp [he,allowed] at h
  · intro h
    exact ⟨v, by simp [allowed,noneLabels], h⟩

/-- Distinguish the underlying mask intersection from the constructor's
    redundant explicit-label suppression. This is the actual Map update case. -/
theorem repeated_mask (a b : Row n m) (v : Fin m) (ma mb : Labels n)
    (ha : a.tails v = some ma) (hb : b.tails v = some mb) :
    (union a b).tails v = some (orLabels (andLabels ma mb) (orLabels a.labels b.labels)) := by
  simp [union, normalize, mergeTail, ha, hb]

def handle (body : Row n m) (handled : Labels n) (arms : Row n m) : Row n m :=
  union (minus body handled) arms

theorem handle_sound (body arms : Row n m) (handled : Labels n) (σ : Assignment n m)
    (l : Fin n) :
    Sem (handle body handled arms) σ l ↔
      (Sem body σ l ∧ handled l = false) ∨ Sem arms σ l := by
  simp [handle,union_sound,minus_sound]

theorem reraises_escape (body arms : Row n m) (handled : Labels n) (σ : Assignment n m)
    (l : Fin n) (h : Sem arms σ l) :
    Sem (handle body handled arms) σ l :=
  (handle_sound body arms handled σ l).mpr (Or.inr h)

def AssignmentLe (σ τ : Assignment n m) : Prop :=
  ∀ v l, σ v l = true → τ v l = true

theorem monotone (r : Row n m) (σ τ : Assignment n m) (h : AssignmentLe σ τ) (l : Fin n) :
    Sem r σ l → Sem r τ l := by
  rintro (he | ⟨v,hm,hv⟩)
  · exact Or.inl he
  · exact Or.inr ⟨v,hm,h v l hv⟩

def Le (a b : Row n m) : Prop :=
  ∀ σ l, Sem a σ l → Sem b σ l

/-- Universal semantic inclusion reduces to explicit labels and the same
    symbolic variable at that label. Other free variables cannot satisfy
    the obligation because independent assignments may set them empty. -/
theorem inclusion_characterization (a b : Row n m) :
    Le a b ↔
      (∀ l, a.labels l = true → b.labels l = true) ∧
      (∀ v l, allowed (a.tails v) l = true →
        b.labels l = true ∨ allowed (b.tails v) l = true) := by
  constructor
  · intro h
    constructor
    · intro l hl
      have hz := h (fun _ _ => false) l (Or.inl hl)
      simpa [Sem] using hz
    · intro v l hm
      let single : Assignment n m := fun w _ => decide (w = v)
      have hh := h single l (Or.inr ⟨v,hm,by simp [single]⟩)
      rcases hh with hl | ⟨w,hw,hs⟩
      · exact Or.inl hl
      · have he : w = v := of_decide_eq_true hs
        subst w
        exact Or.inr hw
  · rintro ⟨hl,ht⟩ σ l (ha | ⟨v,hm,hσ⟩)
    · exact Or.inl (hl l ha)
    · rcases ht v l hm with he | hv
      · exact Or.inl he
      · exact Or.inr ⟨v,hv,hσ⟩

theorem union_lub (a b c : Row n m) :
    Le (union a b) c ↔ Le a c ∧ Le b c := by
  constructor
  · intro h
    exact ⟨fun σ l ha => h σ l ((union_sound a b σ l).mpr (Or.inl ha)),
           fun σ l hb => h σ l ((union_sound a b σ l).mpr (Or.inr hb))⟩
  · rintro ⟨ha,hb⟩ σ l h
    rcases (union_sound a b σ l).mp h with h | h
    · exact ha σ l h
    · exact hb σ l h

theorem minus_monotone (a b : Row n m) (mask : Labels n) (h : Le a b) :
    Le (minus a mask) (minus b mask) := by
  intro σ l ha
  obtain ⟨ha,hm⟩ := (minus_sound a mask σ l).mp ha
  exact (minus_sound b mask σ l).mpr ⟨h σ l ha,hm⟩

/-- Finite list fold is semantically a union, in any enumeration order.
    The actual Map iterator visits every present tail exactly once. -/
def unions : List (Row n m) → Row n m
  | [] => empty
  | r :: rs => union r (unions rs)

theorem unions_sound (rs : List (Row n m)) (σ : Assignment n m) (l : Fin n) :
    Sem (unions rs) σ l ↔ ∃ r ∈ rs, Sem r σ l := by
  induction rs with
  | nil => simp [unions,empty_sound]
  | cons r rs ih =>
    rw [unions,union_sound,ih]
    constructor
    · rintro (h | ⟨a,hm,hs⟩)
      · exact ⟨r,List.mem_cons_self, h⟩
      · exact ⟨a,List.mem_cons_of_mem r hm,hs⟩
    · rintro ⟨a,hm,hs⟩
      rcases List.mem_cons.mp hm with he | hm
      · subst a; exact Or.inl hs
      · exact Or.inr ⟨a,hm,hs⟩

abbrev Substitution n m := Fin m → Option (Row n m)
def replacement (mapping : Substitution n m) (v : Fin m) : Row n m :=
  (mapping v).getD (rowVar v)
def expanded (r : Row n m) (mapping : Substitution n m) (v : Fin m) : Row n m :=
  match r.tails v with
  | none => empty
  | some mask => minus (replacement mapping v) mask

def substitute (r : Row n m) (mapping : Substitution n m) : Row n m :=
  union ⟨r.labels,fun _ => none⟩
    (unions ((List.finRange m).map (expanded r mapping)))

/-- Decidable pointwise interpretation: finite enumeration realizes Sem. -/
def eval (r : Row n m) (σ : Assignment n m) (l : Fin n) : Bool :=
  r.labels l || (List.finRange m).any (fun v => allowed (r.tails v) l && σ v l)

theorem eval_spec (r : Row n m) (σ : Assignment n m) (l : Fin n) :
    eval r σ l = true ↔ Sem r σ l := by
  simp [eval,Sem,List.any_eq_true]

def composed (mapping : Substitution n m) (σ : Assignment n m) : Assignment n m :=
  fun v l => eval (replacement mapping v) σ l

theorem expanded_sound (r : Row n m) (mapping : Substitution n m)
    (σ : Assignment n m) (v : Fin m) (l : Fin n) :
    Sem (expanded r mapping v) σ l ↔
      allowed (r.tails v) l = true ∧ composed mapping σ v l = true := by
  unfold expanded composed
  cases h : r.tails v with
  | none => simp [allowed,empty_sound]
  | some mask =>
    simp [allowed,minus_sound,eval_spec,And.comm]

/-- Simultaneous partial substitution composes arbitrary assignments.
    No recursive re-substitution inside a mapped Row. Variables shared in
    multiple replacement Rows are interpreted under the same σ. -/
theorem substitute_sound (r : Row n m) (mapping : Substitution n m)
    (σ : Assignment n m) (l : Fin n) :
    Sem (substitute r mapping) σ l ↔ Sem r (composed mapping σ) l := by
  rw [substitute,union_sound,unions_sound]
  simp only [Sem,allowed,Bool.false_eq_true,false_and,exists_false,or_false] at *
  -- Reanimate only the nested expanded-row membership from its source definition.
  change (r.labels l = true ∨ ∃ x ∈ (List.finRange m).map (expanded r mapping),
      Sem x σ l) ↔ (r.labels l = true ∨ ∃ v, allowed (r.tails v) l = true ∧ composed mapping σ v l = true)
  simp only [List.mem_map]
  constructor
  · rintro (h | ⟨x,⟨v,_,he⟩,hx⟩)
    · exact Or.inl h
    · subst x; exact Or.inr ⟨v,(expanded_sound r mapping σ v l).mp hx⟩
  · rintro (h | ⟨v,hv⟩)
    · exact Or.inl h
    · exact Or.inr ⟨expanded r mapping v,⟨v,by simp,rfl⟩,(expanded_sound r mapping σ v l).mpr hv⟩

theorem composed_identity (σ : Assignment n m) (v : Fin m) (l : Fin n) :
    composed (fun _ => none) σ v l = σ v l := by
  have h : composed (fun _ => none) σ v l = true ↔ σ v l = true := by
    simp [composed,replacement,eval_spec,variable_sound]
  cases h1 : composed (fun _ => none) σ v l <;> cases h2 : σ v l <;> simp_all

theorem substitution_identity (r : Row n m) (σ : Assignment n m) (l : Fin n) :
    Sem (substitute r (fun _ => none)) σ l ↔ Sem r σ l := by
  rw [substitute_sound]
  simp [Sem,composed_identity]

theorem substitution_monotone (a b : Row n m) (mapping : Substitution n m) (h : Le a b) :
    Le (substitute a mapping) (substitute b mapping) := by
  intro σ l hs
  exact (substitute_sound b mapping σ l).mpr
    (h (composed mapping σ) l ((substitute_sound a mapping σ l).mp hs))

/-- Independent fixed, already-typed syntactic obligation tree.
    It deliberately does not model type variables, inference constraints,
    evaluation order, dynamic reachability, payloads or cleanup. -/
inductive Expr (n m : Nat) where
  | atom (r : Row n m)
  | join (left right : Expr n m)
  | handled (body : Expr n m) (mask : Labels n) (arms : Expr n m)
  | inst (body : Expr n m) (mapping : Substitution n m)

def infer : Expr n m → Row n m
  | .atom r => normalize r
  | .join a b => union (infer a) (infer b)
  | .handled a mask b => handle (infer a) mask (infer b)
  | .inst e s => substitute (infer e) s

def Required : Expr n m → Assignment n m → Fin n → Prop
  | .atom r, σ, l => Sem r σ l
  | .join a b, σ, l => Required a σ l ∨ Required b σ l
  | .handled body mask arms, σ, l =>
      (Required body σ l ∧ mask l = false) ∨ Required arms σ l
  | .inst e s, σ, l => Required e (composed s σ) l

theorem infer_exact (e : Expr n m) (σ : Assignment n m) (l : Fin n) :
    Sem (infer e) σ l ↔ Required e σ l := by
  induction e generalizing σ with
  | atom r => exact normalize_sound r σ l
  | join a b ha hb => simp [infer,Required,union_sound,ha,hb]
  | handled a mask b ha hb => simp [infer,Required,handle_sound,ha,hb]
  | inst a mapping ha => simp [infer,Required,substitute_sound,ha]

def Sound (e : Expr n m) (r : Row n m) : Prop :=
  ∀ σ l, Required e σ l → Sem r σ l

/-- Least upper bound under universal semantic inclusion, in the fixed admitted
    fragment whose atom and substitution constraints were already established. -/
theorem principal_least (e : Expr n m) :
    Sound e (infer e) ∧ ∀ r, Sound e r → Le (infer e) r :=
  ⟨fun σ l h => (infer_exact e σ l).mpr h,
   fun _r h σ l hs => h σ l ((infer_exact e σ l).mp hs)⟩

def a : Fin 3 := 0
def b : Fin 3 := 1
def c : Fin 3 := 2
def x : Fin 2 := 0
def y : Fin 2 := 1
def one (l : Fin 3) : Labels 3 := fun k => decide (k = l)
def two : Labels 3 := orLabels (one a) (one b)
def σ : Assignment 3 2 := fun v => if v = x then two else one c

def vx : Row 3 2 := rowVar x
def vy : Row 3 2 := rowVar y
def xa : Row 3 2 := minus vx (one a)
def xb : Row 3 2 := minus vx (one b)
def wrongUnionMask : Row 3 2 := minus vx (orLabels (one a) (one b))

example : eval (union xa xb) σ a = true := by decide
example : eval (union xa xb) σ b = true := by decide
example : eval wrongUnionMask σ a = false := by decide
example : eval wrongUnionMask σ b = false := by decide
example : eval xa σ b = true := by decide
example : eval (empty : Row 3 2) σ b = false := by decide
example : eval (handle vx (one a) (literal a)) σ a = true := by decide
example : eval (minus (union vx (literal a)) (one a)) σ a = false := by decide
example : eval (normalize (union (literal a) vx)) σ a = true := by decide
example : eval (minus (union vx vy) (one a)) σ c = true := by decide
example : eval (substitute xa (fun _ => none)) σ b = true := by decide
example : eval (substitute (union vx vy) (fun _ => some xa)) σ b = true := by decide
example : eval (substitute (union vx vy) (fun _ => some xa)) σ a = false := by decide
example : eval (substitute (union xa vy) (fun v => if v = x then some vy else some vx)) σ c = true := by decide
example : eval (substitute (union xa vy) (fun v => if v = x then some vy else some vx)) σ a = true := by decide
example : eval (substitute xa (fun _ => some (literal a))) σ a = false := by decide
example : eval (empty : Row 3 0) (fun v => Fin.elim0 v) a = false := by decide
example : ∀ l : Fin 0, ¬ Sem (empty : Row 0 0) (fun v => Fin.elim0 v) l := by
  intro l; exact Fin.elim0 l

#print axioms normalize_sound
#print axioms union_sound
#print axioms minus_sound
#print axioms repeated_mask
#print axioms handle_sound
#print axioms reraises_escape
#print axioms monotone
#print axioms inclusion_characterization
#print axioms union_lub
#print axioms minus_monotone
#print axioms substitute_sound
#print axioms substitution_identity
#print axioms substitution_monotone
#print axioms infer_exact
#print axioms principal_least

end Lab127
