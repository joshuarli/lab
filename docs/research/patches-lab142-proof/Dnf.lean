import Std

namespace Lab142Proof

abbrev Clause (A : Type) := List A
abbrev DNF (A : Type) := List (Clause A)
abbrev Assignment (A : Type) := A → Bool

def TermSem (t : Clause A) (σ : Assignment A) : Prop :=
  ∀ a ∈ t, σ a = true
def Sem (f : DNF A) (σ : Assignment A) : Prop :=
  ∃ t ∈ f, TermSem t σ

def subsetB [DecidableEq A] (s t : Clause A) : Bool :=
  s.all fun a => decide (a ∈ t)

theorem subsetB_spec [DecidableEq A] (s t : Clause A) :
    subsetB s t = true ↔ s ⊆ t := by simp only [subsetB,List.all_eq_true,decide_eq_true_eq]; exact ⟨fun h _ ha => h _ ha,fun h _ ha => h ha⟩

theorem implies_term {s t : Clause A} (h : s ⊆ t) (σ : Assignment A) :
    TermSem t σ → TermSem s σ :=
  fun ht a ha => ht a (h ha)

def Le (f g : DNF A) : Prop := ∀ σ, Sem f σ → Sem g σ

theorem inclusion [DecidableEq A] (f g : DNF A) :
    Le f g ↔ ∀ t ∈ f, ∃ s ∈ g, s ⊆ t := by
  constructor
  · intro h t ht
    let σ : Assignment A := fun a => decide (a ∈ t)
    have hsat : TermSem t σ := by intro a ha; simp [σ,ha]
    obtain ⟨s,hs,hb⟩ := h σ ⟨t,ht,hsat⟩
    exact ⟨s,hs,fun a ha => of_decide_eq_true (hb a ha)⟩
  · rintro h σ ⟨t,ht,hs⟩
    obtain ⟨s,hm,he⟩ := h t ht
    exact ⟨s,hm,implies_term he σ hs⟩

theorem sem_or (f g : DNF A) (σ : Assignment A) :
    Sem (f ++ g) σ ↔ Sem f σ ∨ Sem g σ := by
  simp only [Sem,List.mem_append]
  constructor
  · rintro ⟨t,h | h,hs⟩
    · exact Or.inl ⟨t,h,hs⟩
    · exact Or.inr ⟨t,h,hs⟩
  · rintro (⟨t,h,hs⟩ | ⟨t,h,hs⟩)
    · exact ⟨t,Or.inl h,hs⟩
    · exact ⟨t,Or.inr h,hs⟩

theorem term_and (s t : Clause A) (σ : Assignment A) :
    TermSem (s ++ t) σ ↔ TermSem s σ ∧ TermSem t σ := by
  simp only [TermSem,List.mem_append]
  constructor
  · intro h
    exact ⟨fun a ha => h a (Or.inl ha),fun a ha => h a (Or.inr ha)⟩
  · rintro ⟨hs,ht⟩ a (ha | ha)
    · exact hs a ha
    · exact ht a ha

def product (f g : DNF A) : DNF A :=
  f.flatMap fun t => g.map (fun s => t ++ s)

theorem sem_and (f g : DNF A) (σ : Assignment A) :
    Sem (product f g) σ ↔ Sem f σ ∧ Sem g σ := by
  simp only [Sem,product,List.mem_flatMap,List.mem_map]
  constructor
  · rintro ⟨u,⟨t,ht,s,hs,he⟩,hu⟩
    subst u
    exact ⟨⟨t,ht,(term_and t s σ).mp hu |>.1⟩,
           ⟨s,hs,(term_and t s σ).mp hu |>.2⟩⟩
  · rintro ⟨⟨t,ht,h1⟩,⟨s,hs,h2⟩⟩
    exact ⟨t ++ s,⟨t,ht,s,hs,rfl⟩,(term_and t s σ).mpr ⟨h1,h2⟩⟩

theorem sem_true (σ : Assignment A) : Sem [[]] σ :=
  ⟨[],by simp,by simp [TermSem]⟩
theorem sem_false (σ : Assignment A) : ¬ Sem [] σ := by simp [Sem]

theorem term_dedup [DecidableEq A] (t : Clause A) (σ : Assignment A) :
    TermSem t.eraseDups σ ↔ TermSem t σ := by
  simp [TermSem,List.mem_eraseDups]

/-- The actual preparation set-normalizes and sorts, then scans shortest
    first. Atom sorting and duplicate clause removal leave semantics unchanged.
    Prepared is the verified boundary, not a JS sort correctness theorem. -/
def Prepared (raw cs : DNF A) : Prop :=
  (∀ σ, Sem raw σ ↔ Sem cs σ) ∧
  (∀ t ∈ cs, t.Nodup) ∧ cs.Pairwise (fun s t => s.length ≤ t.length)

theorem dedup_terms [DecidableEq A] (raw : DNF A) (σ : Assignment A) :
    Sem (raw.map List.eraseDups) σ ↔ Sem raw σ := by
  simp only [Sem,List.mem_map]
  constructor
  · rintro ⟨t,⟨s,hs,he⟩,ht⟩
    subst t; exact ⟨s,hs,(term_dedup s σ).mp ht⟩
  · rintro ⟨s,hs,ht⟩
    exact ⟨s.eraseDups,⟨s,hs,rfl⟩,(term_dedup s σ).mpr ht⟩

/-- Independent set constructor. Source uses ordered Set + term dedup;
    this chooses last atom occurrence instead. The extensional set and size
    are the same, and the later dominance scan treats repeated clauses
    identically. Text tie-order is deliberately not modeled. -/
def uniqueTerm [DecidableEq A] : Clause A → Clause A
  | [] => []
  | a :: t =>
    let rest := uniqueTerm t
    if a ∈ rest then rest else a :: rest

theorem uniqueTerm_mem [DecidableEq A] (t : Clause A) (a : A) :
    a ∈ uniqueTerm t ↔ a ∈ t := by
  induction t generalizing a with
  | nil => simp [uniqueTerm]
  | cons b t ih =>
    simp only [uniqueTerm]
    by_cases hb : b ∈ uniqueTerm t
    · have ht := (ih b).mp hb
      simp only [hb, ↓reduceIte]
      rw [ih a,List.mem_cons]
      exact ⟨Or.inr,fun h => h.elim (fun he => he.symm ▸ ht) id⟩
    · simp [hb,ih]

theorem uniqueTerm_nodup [DecidableEq A] (t : Clause A) : (uniqueTerm t).Nodup := by
  induction t with
  | nil => simp [uniqueTerm]
  | cons a t ih =>
    simp only [uniqueTerm]
    split
    · exact ih
    · exact List.nodup_cons.mpr ⟨by assumption,ih⟩

def prepare [DecidableEq A] (raw : DNF A) : DNF A :=
  (raw.map uniqueTerm).mergeSort (fun s t => decide (s.length ≤ t.length))

theorem prepare_sound [DecidableEq A] (raw : DNF A) : Prepared raw (prepare raw) := by
  have hp := List.mergeSort_perm (raw.map uniqueTerm) (fun s t => decide (s.length ≤ t.length))
  refine ⟨?_,?_,?_⟩
  · intro σ
    constructor
    · rintro ⟨t,ht,hv⟩
      refine ⟨uniqueTerm t,hp.mem_iff.mpr (List.mem_map.mpr ⟨t,ht,rfl⟩),?_⟩
      exact fun a ha => hv a ((uniqueTerm_mem t a).mp ha)
    · rintro ⟨t,ht,hv⟩
      obtain ⟨s,hs,he⟩ := List.mem_map.mp (hp.mem_iff.mp ht)
      subst t
      exact ⟨s,hs,fun a ha => hv a ((uniqueTerm_mem s a).mpr ha)⟩
  · intro t ht
    obtain ⟨s,_,he⟩ := List.mem_map.mp (hp.mem_iff.mp ht)
    subst t; exact uniqueTerm_nodup s
  · have h := List.pairwise_mergeSort
        (le := fun (s t : Clause A) => decide (s.length ≤ t.length))
        (fun a b c hab hbc => decide_eq_true (Nat.le_trans (of_decide_eq_true hab) (of_decide_eq_true hbc)))
        (fun a b => by simp [Nat.le_total])
        (raw.map uniqueTerm)
    simpa [prepare] using h

def dominated [DecidableEq A] (acc : DNF A) (t : Clause A) : Bool :=
  acc.any (fun s => subsetB s t)

theorem dominated_spec [DecidableEq A] (acc : DNF A) (t : Clause A) :
    dominated acc t = true ↔ ∃ s ∈ acc, s ⊆ t := by
  simp [dominated,List.any_eq_true,subsetB_spec]

theorem skip_sound [DecidableEq A] (acc : DNF A) (t : Clause A)
    (h : dominated acc t = true) (σ : Assignment A) :
    Sem (acc ++ [t]) σ ↔ Sem acc σ := by
  rw [sem_or]
  constructor
  · rintro (ha | ⟨u,hu,hs⟩)
    · exact ha
    · have he : u = t := by simpa using hu
      subst u
      obtain ⟨s,hm,hst⟩ := (dominated_spec acc t).mp h
      exact ⟨s,hm,implies_term hst σ hs⟩
  · exact Or.inl

def incomparable (s t : Clause A) : Prop := ¬ s ⊆ t ∧ ¬ t ⊆ s

/-- Sorted, set-normalized clauses allow the actual one-sided dominance
    check: later strict supersets can be dropped, later strict subsets
    cannot occur without violating increasing distinct-atom length. -/
theorem reverse_of_subset_length [DecidableEq A] {s t : Clause A}
    (ht : t.Nodup) (hlen : s.length ≤ t.length) (h : t ⊆ s) : s ⊆ t := by
  intro a ha
  by_cases hmem : a ∈ t
  · exact hmem
  · exfalso
    have hnot := hmem
    have hn : (a :: t).Nodup := List.nodup_cons.mpr ⟨hnot,ht⟩
    have hsub : a :: t ⊆ s := by
      intro x hx
      rcases List.mem_cons.mp hx with he | hm
      · subst x; exact ha
      · exact h hm
    have hlen2 := hn.length_le_of_subset hsub
    simp at hlen2
    omega

def Shape (acc cs : DNF A) : Prop :=
  acc.Pairwise incomparable ∧
  (∀ p ∈ acc, p.Nodup) ∧ (∀ q ∈ cs, q.Nodup) ∧
  (∀ p ∈ acc, ∀ q ∈ cs, p.length ≤ q.length) ∧
  cs.Pairwise (fun p q => p.length ≤ q.length)

theorem shape_skip {acc cs : DNF A} {t : Clause A}
    (h : Shape acc (t :: cs)) : Shape acc cs := by
  rcases h with ⟨ha,hn,hcn,hl,hp⟩
  exact ⟨ha,hn,fun q hq => hcn q (List.mem_cons_of_mem _ hq),
    fun p hp q hq => hl p hp q (List.mem_cons_of_mem _ hq), (List.pairwise_cons.mp hp).2⟩

theorem shape_keep [DecidableEq A] {acc cs : DNF A} {t : Clause A}
    (h : Shape acc (t :: cs)) (hd : dominated acc t = false) :
    Shape (acc ++ [t]) cs := by
  rcases h with ⟨ha,hn,hcn,hl,hp⟩
  have htn := hcn t (List.mem_cons_self ..)
  have hi : ∀ p ∈ acc, incomparable p t := by
    intro p hm
    have hnot : ¬ p ⊆ t := by
      intro hs
      have ht := (dominated_spec acc t).mpr ⟨p,hm,hs⟩
      simp [hd] at ht
    exact ⟨hnot,fun hr => hnot (reverse_of_subset_length htn (hl p hm t (List.mem_cons_self ..)) hr)⟩
  refine ⟨?_,?_,fun q hq => hcn q (List.mem_cons_of_mem _ hq),?_,(List.pairwise_cons.mp hp).2⟩
  · rw [List.pairwise_append]
    refine ⟨ha,by simp,?_⟩
    intro p hm q hq
    have he : q = t := by simpa using hq
    subst q; exact hi p hm
  · intro p hm
    rcases List.mem_append.mp hm with hm | hm
    · exact hn p hm
    · have he : p = t := by simpa using hm
      subst p; exact htn
  · intro p hm q hq
    rcases List.mem_append.mp hm with hm | hm
    · exact hl p hm q (List.mem_cons_of_mem _ hq)
    · have he : p = t := by simpa using hm
      subst p; exact (List.pairwise_cons.mp hp).1 q hq

def limits (fs : DNF A) : Prop := fs.length ≤ 64 ∧ ∀ t ∈ fs, t.length ≤ 16

/-- Actual cap points, after set-normalized shortest-first candidates:
    ignore a dominated clause, reject if new retained clause too wide or after
    appending the retained count exceeds 64. No partial result on refusal. -/
def scan [DecidableEq A] (acc : DNF A) : DNF A → Option (DNF A)
  | [] => some acc
  | t :: ts =>
    if dominated acc t then scan acc ts
    else if t.length > 16 || acc.length + 1 > 64 then none
    else scan (acc ++ [t]) ts

theorem scan_sound [DecidableEq A] (acc cs out : DNF A) (h : scan acc cs = some out)
    (σ : Assignment A) : Sem out σ ↔ Sem (acc ++ cs) σ := by
  induction cs generalizing acc with
  | nil => simp [scan] at h; subst out; simp
  | cons t ts ih =>
    by_cases hd : dominated acc t = true
    · simp [scan,hd] at h
      rw [ih acc h]
      have hskip := skip_sound acc t hd σ
      rw [show acc ++ t :: ts = (acc ++ [t]) ++ ts by simp,sem_or,sem_or,hskip]
    · by_cases hc : t.length > 16 || acc.length + 1 > 64
      · simp [scan,hd,hc] at h
      · simp [scan,hd,hc] at h
        rw [ih (acc ++ [t]) h]
        simp

theorem scan_shape [DecidableEq A] (acc cs out : DNF A) (h : scan acc cs = some out)
    (hs : Shape acc cs) (hl : limits acc) :
    out.Pairwise incomparable ∧ (∀ t ∈ out, t.Nodup) ∧ limits out := by
  induction cs generalizing acc with
  | nil => simp [scan] at h; subst out; exact ⟨hs.1,hs.2.1,hl⟩
  | cons t ts ih =>
    by_cases hd : dominated acc t = true
    · simp [scan,hd] at h
      exact ih acc h (shape_skip hs) hl
    · by_cases hc : t.length > 16 || acc.length + 1 > 64
      · simp [scan,hd,hc] at h
      · simp [scan,hd,hc] at h
        have hmax : t.length ≤ 16 ∧ acc.length + 1 ≤ 64 := by
          simpa using hc
        have hlim : limits (acc ++ [t]) := by
          refine ⟨by simpa using hmax.2,?_⟩
          intro q hq
          rcases List.mem_append.mp hq with hm | hm
          · exact hl.2 q hm
          · have he : q = t := by simpa using hm
            subst q; exact hmax.1
        exact ih (acc ++ [t]) h (shape_keep hs (Bool.eq_false_iff.mpr hd)) hlim

theorem canonical_success [DecidableEq A] {raw cs out : DNF A}
    (hp : Prepared raw cs) (h : scan [] cs = some out) :
    (∀ σ, Sem out σ ↔ Sem raw σ) ∧
    out.Pairwise incomparable ∧ (∀ t ∈ out, t.Nodup) ∧ limits out := by
  have hsh : Shape [] cs := ⟨by simp,by simp,hp.2.1,by simp,hp.2.2⟩
  exact ⟨fun σ => (by simpa using scan_sound [] cs out h σ : Sem out σ ↔ Sem cs σ).trans (hp.1 σ).symm,
    scan_shape [] cs out h hsh ⟨by simp,by simp⟩⟩

def canonical [DecidableEq A] (raw : DNF A) : Option (DNF A) := scan [] (prepare raw)

theorem canonical_sem [DecidableEq A] {raw out : DNF A}
    (h : canonical raw = some out) (σ : Assignment A) :
    Sem out σ ↔ Sem raw σ := (canonical_success (prepare_sound raw) h).1 σ

theorem canonical_bound [DecidableEq A] {raw out : DNF A}
    (h : canonical raw = some out) :
    out.Pairwise incomparable ∧ (∀ t ∈ out, t.Nodup) ∧ limits out :=
  (canonical_success (prepare_sound raw) h).2

/-- This pre-product cap is defensive; in source each operand already has
    at most64 retained clauses. The returned Option contains all or nothing. -/
def boundedProduct [DecidableEq A] (f g cs : DNF A) : Option (DNF A) :=
  if f.length * g.length > 4096 then none else scan [] cs

theorem pair_cap_refuses [DecidableEq A] (f g cs : DNF A)
    (h : f.length * g.length > 4096) :
    boundedProduct f g cs = none := by simp [boundedProduct,h]

theorem bounded_product_sound [DecidableEq A] {f g cs out : DNF A}
    (hp : Prepared (product f g) cs) (h : boundedProduct f g cs = some out)
    (σ : Assignment A) : Sem out σ ↔ Sem f σ ∧ Sem g σ := by
  unfold boundedProduct at h
  split at h
  · contradiction
  · exact ((canonical_success hp h).1 σ).trans (sem_and f g σ)

theorem antichain_comparable_eq {f : DNF A} (h : f.Pairwise incomparable)
    {u t : Clause A} (hu : u ∈ f) (ht : t ∈ f) (hs : u ⊆ t) : u = t := by
  induction f with
  | nil => simp at ht
  | cons a f ih =>
    have hp := List.pairwise_cons.mp h
    rcases List.mem_cons.mp hu with he | hu
    · subst u
      rcases List.mem_cons.mp ht with he | ht
      · exact he.symm
      · exact False.elim ((hp.1 t ht).1 hs)
    · rcases List.mem_cons.mp ht with he | ht
      · subst t
        exact False.elim ((hp.1 u hu).2 hs)
      · exact ih hp.2 hu ht

theorem antichain_unique_membership [DecidableEq A] {f g : DNF A}
    (hf : f.Pairwise incomparable)
    (hfg : Le f g) (hgf : Le g f) :
    ∀ t ∈ f, ∃ s ∈ g, t ⊆ s ∧ s ⊆ t := by
  intro t ht
  obtain ⟨s,hs,hst⟩ := (inclusion f g).mp hfg t ht
  obtain ⟨u,hu,hus⟩ := (inclusion g f).mp hgf s hs
  have hut : u ⊆ t := fun a ha => hst (hus ha)
  have he := antichain_comparable_eq hf hu ht hut
  subst u
  exact ⟨s,hs,hus,hst⟩

/-- Evaluation and simultaneous substitution.  Mathematically unbounded
    DNF expansions; the cap theorem above governs each admitted normalized
    AND/OR result.  No recursive substitution inside replacements. -/
def evalTerm (t : Clause A) (σ : Assignment A) : Bool := t.all σ
def eval (f : DNF A) (σ : Assignment A) : Bool := f.any (fun t => evalTerm t σ)
theorem eval_spec (f : DNF A) (σ : Assignment A) :
    eval f σ = true ↔ Sem f σ := by simp [eval,evalTerm,List.any_eq_true,List.all_eq_true,Sem,TermSem]

def expandTerm (mapping : A → DNF B) : Clause A → DNF B
  | [] => [[]]
  | a :: t => product (mapping a) (expandTerm mapping t)

def subst (f : DNF A) (mapping : A → DNF B) : DNF B :=
  f.flatMap (expandTerm mapping)

def composed (mapping : A → DNF B) (σ : Assignment B) : Assignment A :=
  fun a => eval (mapping a) σ

theorem expand_sound (t : Clause A) (mapping : A → DNF B) (σ : Assignment B) :
    Sem (expandTerm mapping t) σ ↔ TermSem t (composed mapping σ) := by
  induction t with
  | nil => simp [expandTerm,TermSem,sem_true]
  | cons a t ih =>
    rw [expandTerm,sem_and,ih,← eval_spec]
    simp [TermSem,composed,List.mem_cons]

theorem subst_sound (f : DNF A) (mapping : A → DNF B) (σ : Assignment B) :
    Sem (subst f mapping) σ ↔ Sem f (composed mapping σ) := by
  simp only [Sem,subst,List.mem_flatMap]
  constructor
  · rintro ⟨s,⟨t,ht,hs⟩,hv⟩
    exact ⟨t,ht,(expand_sound t mapping σ).mp ⟨s,hs,hv⟩⟩
  · rintro ⟨t,ht,hv⟩
    obtain ⟨s,hs,hvs⟩ := (expand_sound t mapping σ).mpr hv
    exact ⟨s,⟨t,ht,hs⟩,hvs⟩

/-- Checked products and OR fold the same left-to-right factors/terms as
    actual source. Preparation set membership/order varies only semantically;
    exact JavaScript cap acceptance or cost is not claimed. None propagates,
    never substitutes empty formula for failure. -/
def checkedProduct [DecidableEq A] (f g : DNF A) : Option (DNF A) :=
  if f.length * g.length > 4096 then none else canonical (product f g)

theorem checked_product_sem [DecidableEq A] {f g out : DNF A}
    (h : checkedProduct f g = some out) (σ : Assignment A) :
    Sem out σ ↔ Sem f σ ∧ Sem g σ := by
  unfold checkedProduct at h
  split at h
  · contradiction
  · exact (canonical_sem h σ).trans (sem_and f g σ)

def checkedExpandAcc [DecidableEq B] (mapping : A → DNF B) (acc : DNF B) :
    Clause A → Option (DNF B)
  | [] => some acc
  | a :: t => (checkedProduct acc (mapping a)).bind fun next => checkedExpandAcc mapping next t

theorem checked_expand_acc_sem [DecidableEq B] (mapping : A → DNF B)
    (acc out : DNF B) (t : Clause A) (h : checkedExpandAcc mapping acc t = some out)
    (σ : Assignment B) :
    Sem out σ ↔ Sem acc σ ∧ TermSem t (composed mapping σ) := by
  induction t generalizing acc with
  | nil => simp [checkedExpandAcc] at h; subst out; simp [TermSem]
  | cons a t ih =>
    cases hc : checkedProduct acc (mapping a) with
    | none => simp [checkedExpandAcc,hc] at h
    | some next =>
      simp [checkedExpandAcc,hc] at h
      rw [ih next h,checked_product_sem hc,← eval_spec (mapping a) σ]
      simp [TermSem,composed,List.mem_cons,and_assoc]

def checkedSubstAcc [DecidableEq B] (mapping : A → DNF B) (acc : DNF B) :
    DNF A → Option (DNF B)
  | [] => some acc
  | t :: ts => (checkedExpandAcc mapping [[]] t).bind fun expanded =>
    (canonical (acc ++ expanded)).bind fun next => checkedSubstAcc mapping next ts

theorem checked_subst_acc_sem [DecidableEq B] (mapping : A → DNF B)
    (acc out : DNF B) (f : DNF A) (h : checkedSubstAcc mapping acc f = some out)
    (σ : Assignment B) :
    Sem out σ ↔ Sem acc σ ∨ Sem f (composed mapping σ) := by
  induction f generalizing acc with
  | nil => simp [checkedSubstAcc] at h; subst out; simp [sem_false]
  | cons t ts ih =>
    cases he : checkedExpandAcc mapping [[]] t with
    | none => simp [checkedSubstAcc,he] at h
    | some expanded =>
      cases hc : canonical (acc ++ expanded) with
      | none => simp [checkedSubstAcc,he,hc] at h
      | some next =>
        simp [checkedSubstAcc,he,hc] at h
        rw [ih next h,canonical_sem hc,sem_or,checked_expand_acc_sem mapping [[]] expanded t he]
        simp only [sem_true,true_and]
        constructor
        · rintro ((ha | ht) | ⟨u,hu,hv⟩)
          · exact Or.inl ha
          · exact Or.inr ⟨t,List.mem_cons_self ..,ht⟩
          · exact Or.inr ⟨u,List.mem_cons_of_mem _ hu,hv⟩
        · rintro (ha | ⟨u,hu,hv⟩)
          · exact Or.inl (Or.inl ha)
          · rcases List.mem_cons.mp hu with eq | hm
            · subst u; exact Or.inl (Or.inr hv)
            · exact Or.inr ⟨u,hm,hv⟩

theorem checked_subst_sem [DecidableEq B] (mapping : A → DNF B) (f : DNF A) (out : DNF B)
    (h : checkedSubstAcc mapping [] f = some out) (σ : Assignment B) :
    Sem out σ ↔ Sem f (composed mapping σ) := by
  simpa [sem_false] using checked_subst_acc_sem mapping [] out f h σ

theorem monotone (f : DNF A) (σ τ : Assignment A)
    (h : ∀ a, σ a = true → τ a = true) :
    Sem f σ → Sem f τ := by
  rintro ⟨t,ht,hs⟩
  exact ⟨t,ht,fun a ha => h a (hs a ha)⟩

abbrev Atom (l v : Nat) := Fin v × Fin l
abbrev Row (l v : Nat) := Fin l → DNF (Atom l v)
def replaceAtom (mapping : Fin v → Option (Row l v)) (a : Atom l v) : DNF (Atom l v) :=
  match mapping a.1 with
  | none => [[a]]
  | some r => r a.2
def substRow (r : Row l v) (mapping : Fin v → Option (Row l v)) : Row l v :=
  fun k => subst (r k) (replaceAtom mapping)

theorem exact_input_substitution (r : Row l v) (mapping : Fin v → Option (Row l v))
    (σ : Assignment (Atom l v)) (k : Fin l) :
    Sem (substRow r mapping k) σ ↔
      Sem (r k) (fun a => eval (replaceAtom mapping a) σ) :=
  subst_sound (r k) (replaceAtom mapping) σ

def rowMinus (r : Row l v) (remove : Fin l → Bool) : Row l v :=
  fun k => if remove k then [] else r k
def guard (body arm : Row l v) (handled : Fin l) : Row l v :=
  fun out => product (body handled) (arm out)
def oneHandler (body arm : Row l v) (handled : Fin l) : Row l v :=
  fun out => rowMinus body (fun k => decide (k = handled)) out ++ guard body arm handled out

theorem guard_sound (body arm : Row l v) (handled out : Fin l)
    (σ : Assignment (Atom l v)) :
    Sem (guard body arm handled out) σ ↔ Sem (body handled) σ ∧ Sem (arm out) σ :=
  sem_and _ _ σ

theorem handler_sound (body arm : Row l v) (handled out : Fin l)
    (σ : Assignment (Atom l v)) :
    Sem (oneHandler body arm handled out) σ ↔
      (out ≠ handled ∧ Sem (body out) σ) ∨ (Sem (body handled) σ ∧ Sem (arm out) σ) := by
  unfold oneHandler
  rw [sem_or,guard_sound]
  by_cases he : out = handled
  · simp [rowMinus,he,sem_false]
  · simp [rowMinus,he]

def reraiser (handled : Fin l) : Row l v :=
  fun out => if out = handled then [[]] else []

theorem reraising_recovers (body : Row l v) (handled out : Fin l)
    (σ : Assignment (Atom l v)) :
    Sem (oneHandler body (reraiser handled) handled out) σ ↔ Sem (body out) σ := by
  rw [handler_sound]
  by_cases he : out = handled
  · subst out; simp [reraiser,sem_true]
  · simp [reraiser,he,sem_false]

/-- Concrete finite controls, no actual source execution. -/
def cs65 : DNF Nat := (List.range 65).map (fun a => [a])
def wide17 : DNF Nat := [List.range 17]
set_option maxRecDepth 4096 in
set_option maxHeartbeats 1000000 in
example : scan [] cs65 = none := by decide
example : scan [] wide17 = none := by decide
example : boundedProduct cs65 cs65 ([] : DNF Nat) = none := by decide
example : scan [] ([[0],[0,1],[0,2]] : DNF Nat) = some [[0]] := by decide
example : scan [] ([[],[1],[2]] : DNF Nat) = some [[]] := by decide
example : scan [] ([[0],[0]] : DNF Nat) = some [[0]] := by decide

def v0 : Fin 2 := 0
def v1 : Fin 2 := 1
def labA : Fin 3 := 0
def labB : Fin 3 := 1
def labC : Fin 3 := 2
def rv0 : Row 3 2 := fun k => [[(v0,k)]]
def rv1 : Row 3 2 := fun k => [[(v1,k)]]
def cArm : Row 3 2 := reraiser labC
def σA : Assignment (Atom 3 2) := fun a => decide (a = (v0,labA))
def σB : Assignment (Atom 3 2) := fun a => decide (a = (v0,labB))
def σAB : Assignment (Atom 3 2) := fun a => decide (a = (v0,labA) ∨ a = (v1,labB))
example : eval (oneHandler rv0 cArm labA labC) σA = true := by decide
example : eval (oneHandler rv0 cArm labA labC) σB = false := by decide
example : eval (guard rv0 rv1 labA labB) σAB = true := by decide
example : eval (guard rv0 rv1 labA labB) σA = false := by decide
example : eval (guard rv0 rv0 labA labB) σAB = false := by decide
example : eval (substRow (guard rv0 cArm labA) (fun v => if v = v0 then some rv1 else none) labC)
    (fun a => decide (a = (v1,labA))) = true := by decide
example : eval (substRow (guard rv0 cArm labA) (fun v => if v = v0 then some rv1 else none) labC)
    (fun a => decide (a = (v1,labC))) = false := by decide

#print axioms inclusion
#print axioms sem_and
#print axioms term_dedup
#print axioms scan_sound
#print axioms canonical_success
#print axioms prepare_sound
#print axioms canonical_sem
#print axioms pair_cap_refuses
#print axioms bounded_product_sound
#print axioms antichain_unique_membership
#print axioms subst_sound
#print axioms checked_product_sem
#print axioms checked_subst_sem
#print axioms monotone
#print axioms exact_input_substitution
#print axioms handler_sound
#print axioms reraising_recovers

end Lab142Proof
