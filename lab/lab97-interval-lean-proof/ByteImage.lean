import Std

namespace Lab97

structure Patch where
  start : Nat
  data : List UInt8
  deriving DecidableEq, Repr

def Patch.stop (p : Patch) : Nat := p.start + p.data.length

def Patch.read (p : Patch) (i : Nat) : Option UInt8 :=
  if p.start ≤ i then p.data[i - p.start]? else none

def overwrite : List Patch → Nat → UInt8 → UInt8
  | [], _, v => v
  | p :: ps, i, v => overwrite ps i ((p.read i).getD v)

def emit (n : Nat) : Nat → List Patch → List UInt8
  | cursor, [] => List.replicate (n - cursor) 0
  | cursor, p :: ps =>
      List.replicate (p.start - cursor) 0 ++
        (p.data ++ emit n p.stop ps)

inductive Plan (n : Nat) : Nat → List Patch → Prop
  | nil {cursor : Nat} (fits : cursor ≤ n) : Plan n cursor []
  | cons {cursor : Nat} {p : Patch} {ps : List Patch}
      (ordered : cursor ≤ p.start) (fits : p.stop ≤ n)
      (rest : Plan n p.stop ps) : Plan n cursor (p :: ps)

def nonempty (p : Patch) : Bool := !p.data.isEmpty

def Disjoint (p q : Patch) : Prop :=
  ∀ i : Nat, p.read i = none ∨ q.read i = none

theorem read_before (p : Patch) {i : Nat} (h : i < p.start) :
    p.read i = none := by simp [Patch.read, Nat.not_le.mpr h]

theorem read_after (p : Patch) {i : Nat} (h : p.stop ≤ i) :
    p.read i = none := by
  unfold Patch.read
  have hs : p.start ≤ i := by unfold Patch.stop at h; omega
  simp only [hs, ite_true]
  apply List.getElem?_eq_none
  unfold Patch.stop at h
  omega

theorem read_empty (p : Patch) (he : p.data = []) (i : Nat) :
    p.read i = none := by
  simp [Patch.read, he]

theorem overwrite_none {ps : List Patch} {i : Nat} (v : UInt8)
    (h : ∀ p ∈ ps, p.read i = none) : overwrite ps i v = v := by
  induction ps generalizing v with
  | nil => rfl
  | cons p ps ih =>
    rw [overwrite, h p (by simp)]
    simpa using ih v (fun q hq => h q (by simp [hq]))

theorem overwrite_some {ps : List Patch} {i : Nat} (v : UInt8)
    (dp : ps.Pairwise Disjoint) {p : Patch} (hp : p ∈ ps)
    {b : UInt8} (hb : p.read i = some b) : overwrite ps i v = b := by
  induction ps generalizing v with
  | nil => simp at hp
  | cons q qs ih =>
    obtain ⟨hq, hqs⟩ := List.pairwise_cons.mp dp
    rcases List.mem_cons.mp hp with rfl | hp
    · rw [overwrite, hb]
      apply overwrite_none
      intro r hr
      rcases hq r hr i with hn | hn
      · rw [hb] at hn
        contradiction
      · exact hn
    · rw [overwrite]
      exact ih ((q.read i).getD v) hqs hp

theorem overwrite_filter (ps : List Patch) (i : Nat) (v : UInt8) :
    overwrite (ps.filter nonempty) i v = overwrite ps i v := by
  induction ps generalizing v with
  | nil => rfl
  | cons p ps ih =>
    by_cases he : p.data = []
    · simp [nonempty, he, overwrite, read_empty p he, ih]
    · have hp : nonempty p = true := by simpa [nonempty] using he
      simp [hp, overwrite, ih]

theorem separated_symm {p q : Patch} (h : Disjoint p q) :
    Disjoint q p := fun i => (h i).symm

theorem overwrite_perm {ps qs : List Patch} (perm : ps.Perm qs)
    (dp : qs.Pairwise Disjoint) (i : Nat) (v : UInt8) :
    overwrite ps i v = overwrite qs i v := by
  have dp' : ps.Pairwise Disjoint := dp.perm perm.symm separated_symm
  by_cases h : ∃ p ∈ ps, ∃ b, p.read i = some b
  · obtain ⟨p, hp, b, hb⟩ := h
    exact (overwrite_some v dp' hp hb).trans
      (overwrite_some v dp (perm.mem_iff.mp hp) hb).symm
  · have hn : ∀ p ∈ ps, p.read i = none := by
      intro p hp
      cases e : p.read i with
      | none => rfl
      | some b => exact False.elim (h ⟨p, hp, b, e⟩)
    rw [overwrite_none v hn,
      overwrite_none v (fun p hp => hn p (perm.mem_iff.mpr hp))]

theorem plan_lower {n cursor : Nat} {ps : List Patch} (h : Plan n cursor ps) :
    ∀ p ∈ ps, cursor ≤ p.start := by
  induction h with
  | nil _ => simp
  | @cons cursor p ps ordered fits rest ih =>
    intro q hq
    rcases List.mem_cons.mp hq with rfl | hq
    · exact ordered
    · have hl := ih q hq
      unfold Patch.stop at hl
      omega

theorem plan_pairwise {n cursor : Nat} {ps : List Patch} (h : Plan n cursor ps) :
    ps.Pairwise Disjoint := by
  induction h with
  | nil _ => exact .nil
  | @cons cursor p ps ordered fits rest ih =>
    apply List.pairwise_cons.mpr
    refine ⟨?_, ih⟩
    intro q hq i
    by_cases hi : i < p.stop
    · right
      exact read_before q (Nat.lt_of_lt_of_le hi (plan_lower rest q hq))
    · left
      exact read_after p (Nat.le_of_not_gt hi)

theorem emit_length {n cursor : Nat} {ps : List Patch} (h : Plan n cursor ps) :
    (emit n cursor ps).length = n - cursor := by
  induction h with
  | nil _ => simp [emit]
  | @cons cursor p ps ordered fits rest ih =>
    simp only [emit, List.length_append, List.length_replicate, ih]
    unfold Patch.stop at *
    omega

theorem emit_point {n cursor : Nat} {ps : List Patch} (h : Plan n cursor ps)
    {i : Nat} (lo : cursor ≤ i) (hi : i < n) :
    (emit n cursor ps)[i - cursor]? = some (overwrite ps i 0) := by
  induction h with
  | @nil cursor fits =>
    rw [emit, overwrite, List.getElem?_replicate]
    simp [show i - cursor < n - cursor by omega]
  | @cons cursor p ps ordered fits rest ih =>
    by_cases gap : i < p.start
    · have nohit : ∀ q ∈ p :: ps, q.read i = none := by
        intro q hq
        rcases List.mem_cons.mp hq with eq | hq
        · subst q
          exact read_before p gap
        · have hl := plan_lower rest q hq
          unfold Patch.stop at hl
          exact read_before q (by omega)
      rw [overwrite_none 0 nohit]
      unfold emit
      rw [List.getElem?_append_left (by simp only [List.length_replicate]; omega)]
      exact List.getElem?_replicate_of_lt (by omega)
    · have hp : p.start ≤ i := Nat.le_of_not_gt gap
      unfold emit
      rw [List.getElem?_append_right (by simp only [List.length_replicate]; omega)]
      simp only [List.length_replicate]
      have sub : i - cursor - (p.start - cursor) = i - p.start := by omega
      rw [sub]
      by_cases inside : i < p.stop
      · rw [List.getElem?_append_left (by unfold Patch.stop at inside; omega)]
        have nohit : ∀ q ∈ ps, q.read i = none := fun q hq =>
          read_before q (Nat.lt_of_lt_of_le inside (plan_lower rest q hq))
        rw [overwrite, overwrite_none _ nohit]
        simp only [Patch.read, hp, ite_true]
        have hindex : i - p.start < p.data.length := by
          unfold Patch.stop at inside
          omega
        rw [List.getElem?_eq_getElem hindex]
        rfl
      · have after : p.stop ≤ i := Nat.le_of_not_gt inside
        rw [List.getElem?_append_right (by unfold Patch.stop at after; omega)]
        have sub' : i - p.start - p.data.length = i - p.stop := by
          unfold Patch.stop
          omega
        rw [sub', overwrite, read_after p after]
        exact ih after

theorem checked_bounds_nat {n start k : Nat} :
    start + k ≤ n ↔ start ≤ n ∧ k ≤ n - start := by omega

theorem checked_bounds_no_i64_overflow {n start k : Nat}
    (cap : n ≤ 9223372036854775807) (hs : start ≤ n)
    (hk : k ≤ n - start) : start + k ≤ 9223372036854775807 := by omega

/-- Exact final byte image, not a proof of effect/ownership/interrupt legality. -/
theorem final_image {n : Nat} {source plan : List Patch}
    (_checked : ∀ p ∈ source, p.stop ≤ n)
    (perm : (source.filter nonempty).Perm plan)
    (safe : Plan n 0 plan) :
    (emit n 0 plan).length = n ∧
    ∀ i, i < n → (emit n 0 plan)[i]? = some (overwrite source i 0) := by
  constructor
  · simpa using emit_length safe
  · intro i hi
    have he := emit_point safe (Nat.zero_le i) hi
    have hw := overwrite_perm perm (plan_pairwise safe) i 0
    rw [overwrite_filter] at hw
    simpa [← hw] using he

example : emit 0 0 [] = [] := rfl
example : (emit 0 0 []).length = 0 := rfl
example : overwrite [{start := 0, data := []}] 0 0 = 0 := by decide
example : overwrite [{start := 4, data := []}] 3 0 = 0 := by decide
example : emit 5 0 [{start := 0, data := [1,2]}, {start := 2, data := [3]}, {start := 4, data := [9]}] =
    [1,2,3,0,9] := by decide
example : overwrite [{start := 4, data := [9]}, {start := 2, data := [3]}, {start := 0, data := [1,2]}, {start := 5, data := []}] 4 0 = 9 := by decide
example : overwrite [{start := 0, data := [7]}, {start := 0, data := [9]}] 0 0 ≠
    overwrite [{start := 0, data := [9]}, {start := 0, data := [7]}] 0 0 := by decide
example : ¬ ({start := 6, data := []} : Patch).stop ≤ 5 := by decide

-- Instantiate the universal theorem with actual unsorted, touching and gapped
-- intervals, including an empty terminal descriptor removed from the plan.
def sampleSource : List Patch :=
  [{start := 4, data := [9]}, {start := 2, data := [3]},
   {start := 0, data := [1,2]}, {start := 5, data := []}]
def samplePlan : List Patch :=
  [{start := 0, data := [1,2]}, {start := 2, data := [3]}, {start := 4, data := [9]}]

theorem sample_application :
    (emit 5 0 samplePlan).length = 5 ∧
    ∀ i, i < 5 → (emit 5 0 samplePlan)[i]? = some (overwrite sampleSource i 0) := by
  apply final_image
  · intro p hp
    simp [sampleSource] at hp
    rcases hp with h | h | h | h <;> subst p <;> decide
  · decide
  · unfold samplePlan
    apply Plan.cons (by decide) (by decide)
    apply Plan.cons (by decide) (by decide)
    apply Plan.cons (by decide) (by decide)
    exact Plan.nil (by decide)

example : ¬ Plan 1 0 [{start := 0, data := [7]}, {start := 0, data := [9]}] := by
  intro h
  cases h with
  | cons _ _ rest =>
    cases rest with
    | cons ordered _ _ => exact (by decide : ¬ (Patch.stop ⟨0,[7]⟩ ≤ 0)) ordered

example : (emit 0 0 []).length = 0 ∧
    ∀ i, i < 0 → (emit 0 0 [])[i]? = some (overwrite [{start := 0, data := []}] i 0) := by
  apply final_image
  · intro p hp
    simp at hp
    subst p
    decide
  · decide
  · exact Plan.nil (by decide)

#print axioms sample_application
#print axioms final_image
#print axioms checked_bounds_nat
#print axioms checked_bounds_no_i64_overflow

end Lab97
