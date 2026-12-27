import Std

namespace Lab126

inductive Bank where
  | ints | bools | aggregates
  deriving DecidableEq, Repr

def bank (k : String) : Bank :=
  if k = "Int" then .ints else if k = "Bool" then .bools else .aggregates

structure Value where
  kind : String
  integer : Int
  boolean : Bool
  data : List Int
  present : Bool
  deriving DecidableEq, Repr

def intValue (i : Int) : Value := ⟨"Int", i, false, [], false⟩
def boolValue (b : Bool) : Value := ⟨"Bool", 0, b, [], false⟩
def canonical (k : String) (v : Value) : Bool :=
  decide (v.kind = k) &&
    (if k = "Int" then decide (v = intValue v.integer)
     else if k = "Bool" then decide (v = boolValue v.boolean)
     else true)

structure Address where
  kind : String
  column : Nat
  deriving DecidableEq, Repr

def key (a : Address) : Bank × Nat := (bank a.kind, a.column)
abbrev Counts := Bank → Nat

def inc (c : Counts) (b : Bank) : Counts := fun x => if x = b then c x + 1 else c x
def countBank (ks : List String) (b : Bank) : Nat :=
  (ks.filter fun k => decide (bank k = b)).length

def addresses : List String → Counts → List Address
  | [], _ => []
  | k :: ks, c => ⟨k, c (bank k)⟩ :: addresses ks (inc c (bank k))

theorem addresses_kinds (ks : List String) (c : Counts) :
    (addresses ks c).map Address.kind = ks := by
  induction ks generalizing c with
  | nil => rfl
  | cons k ks ih => simp [addresses, ih]

theorem addresses_length (ks : List String) (c : Counts) :
    (addresses ks c).length = ks.length := by
  have h := congrArg List.length (addresses_kinds ks c)
  simpa using h

def columns (b : Bank) (xs : List Address) : List Nat :=
  (xs.filter fun a => decide (bank a.kind = b)).map Address.column

/-- Range starts at the exact preceding bank count.  No holes or padding. -/
theorem addresses_columns (ks : List String) (c : Counts) (b : Bank) :
    columns b (addresses ks c) = List.range' (c b) (countBank ks b) := by
  induction ks generalizing c with
  | nil => rfl
  | cons k ks ih =>
    by_cases h : bank k = b
    · have hr := ih (inc c (bank k))
      simp [columns, countBank, inc, h] at hr
      simp [columns, addresses, countBank, h, List.range'_succ, hr]
    · have hr := ih (inc c (bank k))
      simp [columns, countBank, inc, Ne.symm h] at hr
      simp [columns, addresses, countBank, h, hr]

/-- The emitted column is exactly the number of preceding slots belonging
    to the same bank, plus the initial counter (zero at the real entry). -/
theorem address_rank (ks : List String) (c : Counts) (i : Nat) (a : Address)
    (h : (addresses ks c)[i]? = some a) :
    a.column = c (bank a.kind) + countBank (ks.take i) (bank a.kind) := by
  induction ks generalizing c i with
  | nil => simp [addresses] at h
  | cons k ks ih =>
    cases i with
    | zero =>
      simp [addresses] at h
      subst a
      simp [countBank]
    | succ i =>
      have ht : (addresses ks (inc c (bank k)))[i]? = some a := by
        simpa [addresses] using h
      have hr := ih (inc c (bank k)) i ht
      by_cases he : bank k = bank a.kind
      · simp [countBank, inc, he] at hr ⊢
        omega
      · simpa [countBank, inc, he, Ne.symm he] using hr

theorem member_lower (ks : List String) (c : Counts) (a : Address)
    (h : a ∈ addresses ks c) : c (bank a.kind) ≤ a.column := by
  induction ks generalizing c with
  | nil => simp [addresses] at h
  | cons k ks ih =>
    simp only [addresses, List.mem_cons] at h
    rcases h with h | h
    · subst a; exact Nat.le_refl _
    · have hh := ih (inc c (bank k)) h
      unfold inc at hh
      split at hh <;> omega

theorem unique_keys (ks : List String) (c : Counts) :
    ((addresses ks c).map key).Nodup := by
  induction ks generalizing c with
  | nil => simp [addresses]
  | cons k ks ih =>
    simp only [addresses, List.map_cons, List.nodup_cons]
    refine ⟨?_, ih _⟩
    intro h
    obtain ⟨a, hm, he⟩ := List.mem_map.mp h
    have hb : bank a.kind = bank k := congrArg Prod.fst he
    have hc : a.column = c (bank k) := congrArg Prod.snd he
    have hl := member_lower ks (inc c (bank k)) a hm
    simp [inc, hb, hc] at hl
    omega

structure Layout where
  address : List Address
  ints : Nat
  bools : Nat
  aggregates : Nat
  deriving DecidableEq, Repr

def layout (ks : List String) : Layout :=
  ⟨addresses ks (fun _ => 0), countBank ks .ints, countBank ks .bools, countBank ks .aggregates⟩
def capacity (l : Layout) : Bank → Nat
  | .ints => l.ints
  | .bools => l.bools
  | .aggregates => l.aggregates

def validLayout (ks : List String) (l : Layout) : Bool := decide (l = layout ks)

theorem generated_bijection (ks : List String) (b : Bank) :
    columns b (layout ks).address = List.range (capacity (layout ks) b) ∧
    ((layout ks).address.map key).Nodup := by
  constructor
  · cases b <;> simpa [layout, capacity, List.range_eq_range'] using addresses_columns ks (fun _ => 0) _
  · exact unique_keys ks _

theorem layout_kind_at {ks : List String} {i : Nat} {a : Address}
    (h : (layout ks).address[i]? = some a) :
    ks[i]? = some a.kind := by
  have hh := addresses_kinds ks (fun _ => 0)
  rw [← hh, List.getElem?_map]
  simp [layout] at h
  simp [h]

theorem layout_at {ks : List String} {i : Nat} (hi : i < ks.length) :
    ∃ a, (layout ks).address[i]? = some a := by
  have h : i < (layout ks).address.length := by simpa [layout, addresses_length] using hi
  exact ⟨(layout ks).address[i], List.getElem?_eq_getElem h⟩

theorem distinct_key {ks : List String} {i j : Nat} {a b : Address}
    (ha : (layout ks).address[i]? = some a)
    (hb : (layout ks).address[j]? = some b) (hne : i ≠ j) :
    key a ≠ key b := by
  have hn := unique_keys ks (fun _ => 0)
  change ((layout ks).address.map key).Nodup at hn
  have h1 : ((layout ks).address.map key)[i]? = some (key a) := by simp [List.getElem?_map, ha]
  have h2 : ((layout ks).address.map key)[j]? = some (key b) := by simp [List.getElem?_map, hb]
  intro h
  rw [← h] at h2
  have hi := (List.getElem?_eq_some_iff.mp h1).1
  exact hne ((hn.getElem?_inj hi).mp (h1.trans h2.symm))

structure Slots where
  ints : List Int
  bools : List Bool
  aggregates : List Value
  deriving DecidableEq, Repr

def fresh (l : Layout) : Slots :=
  ⟨List.replicate l.ints 0, List.replicate l.bools false,
   List.replicate l.aggregates (intValue 0)⟩

def sizes (l : Layout) (s : Slots) : Prop :=
  s.ints.length = l.ints ∧ s.bools.length = l.bools ∧ s.aggregates.length = l.aggregates

def read (s : Slots) (a : Address) : Option Value :=
  match bank a.kind with
  | .ints => s.ints[a.column]?.map intValue
  | .bools => s.bools[a.column]?.map boolValue
  | .aggregates => s.aggregates[a.column]?

def write (s : Slots) (a : Address) (v : Value) : Slots :=
  match bank a.kind with
  | .ints => {s with ints := s.ints.set a.column v.integer}
  | .bools => {s with bools := s.bools.set a.column v.boolean}
  | .aggregates => {s with aggregates := s.aggregates.set a.column v}

theorem sizes_write {l : Layout} {s : Slots} (a : Address) (v : Value)
    (h : sizes l s) : sizes l (write s a v) := by
  unfold write
  split <;> simpa [sizes] using h

theorem sizes_fresh (l : Layout) : sizes l (fresh l) := by simp [sizes, fresh]

def inRange (s : Slots) (a : Address) : Prop :=
  a.column < (match bank a.kind with
    | .ints => s.ints.length
    | .bools => s.bools.length
    | .aggregates => s.aggregates.length)

instance (s : Slots) (a : Address) : Decidable (inRange s a) := by
  unfold inRange
  split <;> infer_instance

theorem address_inRange {ks : List String} {s : Slots} {i : Nat} {a : Address}
    (hs : sizes (layout ks) s) (ha : (layout ks).address[i]? = some a) :
    inRange s a := by
  have hm : a ∈ (layout ks).address := List.mem_of_getElem? ha
  have hc : a.column ∈ columns (bank a.kind) (layout ks).address := by
    apply List.mem_map.mpr
    exact ⟨a, List.mem_filter.mpr ⟨hm, by simp⟩, rfl⟩
  rw [(generated_bijection ks (bank a.kind)).1] at hc
  have hb := List.mem_range.mp hc
  rcases hs with ⟨hi,hb',ha'⟩
  unfold inRange
  split <;> simp_all [capacity]

theorem read_write_self {s : Slots} {a : Address} {v : Value}
    (hi : inRange s a) (hv : canonical a.kind v = true) :
    read (write s a v) a = some v := by
  unfold canonical at hv
  have hh := (Bool.and_eq_true_iff.mp hv).2
  by_cases he : a.kind = "Int"
  · have bk : bank a.kind = .ints := by simp [bank, he]
    have hv' : v = intValue v.integer := by simpa [he] using hh
    have hi' : a.column < s.ints.length := by simpa [inRange,bk] using hi
    unfold read write
    rw [bk]
    change (s.ints.set a.column v.integer)[a.column]?.map intValue = some v
    rw [List.getElem?_set_self hi']
    exact congrArg some hv'.symm
  · by_cases he' : a.kind = "Bool"
    · have bk : bank a.kind = .bools := by simp [bank, he']
      have hv' : v = boolValue v.boolean := by simpa [he'] using hh
      have hi' : a.column < s.bools.length := by simpa [inRange,bk] using hi
      unfold read write
      rw [bk]
      change (s.bools.set a.column v.boolean)[a.column]?.map boolValue = some v
      rw [List.getElem?_set_self hi']
      exact congrArg some hv'.symm
    · have bk : bank a.kind = .aggregates := by simp [bank, he, he']
      have hi' : a.column < s.aggregates.length := by simpa [inRange,bk] using hi
      unfold read write
      rw [bk]
      exact List.getElem?_set_self hi'

theorem read_write_other {s : Slots} {a b : Address} (v : Value)
    (h : key a ≠ key b) : read (write s a v) b = read s b := by
  unfold key at h
  unfold read write
  cases h1 : bank a.kind <;> cases h2 : bank b.kind <;> simp [h1,h2] at h ⊢
  all_goals first | rfl | rw [List.getElem?_set_ne h]

/-- No observed equality for uninitialized cells: legacy defaults may have a
    different tag from their bank's typed zero. -/
def Rel (ks : List String) (is : List Nat) (boxed : List Value) (s : Slots) : Prop :=
  boxed.length = ks.length ∧ sizes (layout ks) s ∧
  ∀ i ∈ is, ∃ a v, (layout ks).address[i]? = some a ∧ boxed[i]? = some v ∧
    canonical a.kind v = true ∧ read s a = some v

theorem fresh_empty_rel (ks : List String) :
    Rel ks [] (List.replicate ks.length (intValue 0)) (fresh (layout ks)) := by
  exact ⟨by simp, sizes_fresh _, by simp⟩

theorem initialized_read {ks : List String} {is : List Nat} {boxed : List Value} {s : Slots}
    (h : Rel ks is boxed s) {i : Nat} (hi : i ∈ is) :
    ∃ a v, (layout ks).address[i]? = some a ∧ read s a = boxed[i]? ∧
      boxed[i]? = some v ∧ ks[i]? = some v.kind := by
  obtain ⟨a,v,ha,hv,hc,hr⟩ := h.2.2 i hi
  have ht : v.kind = a.kind := of_decide_eq_true (Bool.and_eq_true_iff.mp hc).1
  exact ⟨a,v,ha, hr.trans hv.symm,hv,by rw [ht]; exact layout_kind_at ha⟩

theorem store_rel {ks : List String} {is : List Nat} {boxed : List Value} {s : Slots}
    (h : Rel ks is boxed s) {i : Nat} {a : Address} {v : Value}
    (ha : (layout ks).address[i]? = some a) (hv : canonical a.kind v = true) :
    Rel ks (i :: is) (boxed.set i v) (write s a v) := by
  have hib := (List.getElem?_eq_some_iff.mp ha).1
  have hi : i < boxed.length := by simpa [h.1, layout, addresses_length] using hib
  refine ⟨by simp [h.1], sizes_write a v h.2.1, ?_⟩
  intro j hj
  by_cases he : j = i
  · subst j
    exact ⟨a,v,ha,List.getElem?_set_self hi,hv,read_write_self (address_inRange h.2.1 ha) hv⟩
  · obtain ⟨b,w,hb,hw,hc,hr⟩ := h.2.2 j ((List.mem_cons.mp hj).resolve_left he)
    refine ⟨b,w,hb,?_,hc,?_⟩
    · rw [List.getElem?_set_ne (Ne.symm he)]; exact hw
    · rw [read_write_other v (distinct_key ha hb (Ne.symm he))]; exact hr

/-- Forgetting initialized facts at a certified control-flow join cannot
    invalidate the retained facts.  Unclaimed boxed defaults remain arbitrary. -/
theorem forget_init {ks : List String} {is js : List Nat}
    {boxed : List Value} {s : Slots} (h : Rel ks is boxed s)
    (hsub : ∀ i ∈ js, i ∈ is) : Rel ks js boxed s :=
  ⟨h.1, h.2.1, fun i hi => h.2.2 i (hsub i hi)⟩

/-- The updated logical file and three-bank file are fresh pure values.
    All certified observations other than the written logical position agree. -/
theorem store_other_initialized {ks : List String} {is : List Nat}
    {boxed : List Value} {s : Slots} (h : Rel ks is boxed s)
    {i j : Nat} {a b : Address} (v : Value)
    (ha : (layout ks).address[i]? = some a)
    (hb : (layout ks).address[j]? = some b) (hne : i ≠ j)
    (hj : j ∈ is) : read (write s a v) b = boxed[j]? := by
  obtain ⟨b',w,hb',hw,_,hr⟩ := h.2.2 j hj
  have he : b' = b := Option.some.inj (hb'.symm.trans hb)
  subst b'
  rw [read_write_other v (distinct_key ha hb hne), hr, hw]

def checkedRead (ks : List String) (l : Layout) (is : List Nat) (s : Slots) (i : Nat) : Option Value :=
  if validLayout ks l && decide (i ∈ is) then l.address[i]?.bind (read s) else none

def checkedWrite (ks : List String) (l : Layout) (s : Slots) (i : Nat) (v : Value) : Option Slots :=
  if validLayout ks l then l.address[i]?.bind fun a =>
    if canonical a.kind v && decide (inRange s a) then some (write s a v) else none
  else none

theorem checked_read_correct {ks : List String} {is : List Nat} {boxed : List Value} {s : Slots}
    (h : Rel ks is boxed s) (i : Nat) :
    checkedRead ks (layout ks) is s i = if i ∈ is then boxed[i]? else none := by
  by_cases hi : i ∈ is
  · obtain ⟨a,v,ha,hr,hv,_⟩ := initialized_read h hi
    simp [checkedRead, validLayout, hi, ha, hr]
  · simp [checkedRead, validLayout, hi]

def reconstruction (ks : List String) (l : Layout) (is : List Nat) (s : Slots) : List (Option Value) :=
  (List.range ks.length).map (checkedRead ks l is s)

theorem ordered_reconstruction {ks : List String} {is : List Nat} {boxed : List Value} {s : Slots}
    (h : Rel ks is boxed s) :
    reconstruction ks (layout ks) is s =
      (List.range ks.length).map (fun i => if i ∈ is then boxed[i]? else none) := by
  unfold reconstruction
  apply List.map_congr_left
  intro i _
  exact checked_read_correct h i

theorem arbitrary_order_reads {ks : List String} {is : List Nat} {boxed : List Value} {s : Slots}
    (h : Rel ks is boxed s) (demands : List Nat) :
    demands.map (checkedRead ks (layout ks) is s) =
      demands.map (fun i => if i ∈ is then boxed[i]? else none) := by
  apply List.map_congr_left
  intro i _
  exact checked_read_correct h i

theorem checked_write_correct {ks : List String} {is : List Nat} {boxed : List Value} {s : Slots}
    (h : Rel ks is boxed s) {i : Nat} {a : Address} {v : Value}
    (ha : (layout ks).address[i]? = some a) (hv : canonical a.kind v = true) :
    checkedWrite ks (layout ks) s i v = some (write s a v) ∧
      Rel ks (i :: is) (boxed.set i v) (write s a v) := by
  constructor
  · simp [checkedWrite, validLayout, ha, hv, address_inRange h.2.1 ha]
  · exact store_rel h ha hv

/-- Validate actual argument/stores sequence, never reinterpret an uninitialized
    default as an argument. The invariant holds for arbitrary ordered writes,
    including duplicates and non-prefix initialized sets. -/
def stepPair (ks : List String) (st : List Nat × List Value × Slots)
    (p : Nat × Value) : Option (List Nat × List Value × Slots) :=
  (checkedWrite ks (layout ks) st.2.2 p.1 p.2).map fun next =>
    (p.1 :: st.1, st.2.1.set p.1 p.2, next)

def replay (ks : List String) (st : List Nat × List Value × Slots) :
    List (Nat × Value) → Option (List Nat × List Value × Slots)
  | [] => some st
  | p :: ps => (stepPair ks st p).bind fun next => replay ks next ps

theorem replay_preserves {ks : List String} {st out : List Nat × List Value × Slots}
    (h : Rel ks st.1 st.2.1 st.2.2) (writes : List (Nat × Value))
    (hr : replay ks st writes = some out) : Rel ks out.1 out.2.1 out.2.2 := by
  induction writes generalizing st with
  | nil =>
    simp [replay] at hr
    subst out
    exact h
  | cons p ps ih =>
    simp only [replay, stepPair, checkedWrite, validLayout, decide_true, ↓reduceIte] at hr
    cases he : (layout ks).address[p.1]? with
    | none => simp [he] at hr
    | some a =>
      simp only [he, Option.bind_some] at hr
      by_cases hcan : canonical a.kind p.2 = true
      · have hi := address_inRange h.2.1 he
        simp [hcan, hi] at hr
        exact ih (store_rel h he hcan) hr
      · simp [hcan] at hr

theorem replay_fresh {ks : List String} {out : List Nat × List Value × Slots}
    (writes : List (Nat × Value))
    (hr : replay ks ([], List.replicate ks.length (intValue 0), fresh (layout ks)) writes = some out) :
    Rel ks out.1 out.2.1 out.2.2 :=
  replay_preserves (fresh_empty_rel ks) writes hr

def sampleKinds : List String := ["Bool","Bytes","Int","WideSum","Int","OptionalInt","Bool"]
def sampleLayout := layout sampleKinds
def sampleFresh := fresh sampleLayout
def sampleBytes : Value := ⟨"Bytes",0,false,[255,0],false⟩
def noncanonical : Value := ⟨"Int",5,true,[1],true⟩

example : sampleLayout.address =
    [⟨"Bool",0⟩,⟨"Bytes",0⟩,⟨"Int",0⟩,⟨"WideSum",1⟩,⟨"Int",1⟩,
     ⟨"OptionalInt",2⟩,⟨"Bool",1⟩] := by decide
example : checkedRead sampleKinds sampleLayout [] sampleFresh 0 = none := by decide
example : read sampleFresh ⟨"Bool",0⟩ = some (boolValue false) := by decide
example : boolValue false ≠ intValue 0 := by decide
example : checkedWrite sampleKinds sampleLayout sampleFresh 0 (intValue 5) = none := by decide
example : checkedWrite sampleKinds sampleLayout sampleFresh 2 noncanonical = none := by decide
example : checkedWrite sampleKinds sampleLayout sampleFresh 1 ⟨"WideSum",0,false,[],false⟩ = none := by decide
example : checkedWrite sampleKinds sampleLayout sampleFresh 999 (intValue 0) = none := by decide
example : checkedRead sampleKinds sampleLayout [999] sampleFresh 999 = none := by decide
example : validLayout sampleKinds {sampleLayout with ints := 999} = false := by decide
example : validLayout sampleKinds {sampleLayout with address := sampleLayout.address.set 4 ⟨"Int",0⟩} = false := by decide
example : validLayout sampleKinds {sampleLayout with address := sampleLayout.address.set 0 ⟨"Int",0⟩} = false := by decide
example : validLayout sampleKinds {sampleLayout with address := sampleLayout.address.set 0 ⟨"Bool",99⟩} = false := by decide
example : (checkedWrite sampleKinds sampleLayout sampleFresh 0 (boolValue true)).map
    (fun s => checkedRead sampleKinds sampleLayout [0] s 0) = some (some (boolValue true)) := by decide
example : (checkedWrite sampleKinds sampleLayout sampleFresh 1 sampleBytes).map
    (fun s => checkedRead sampleKinds sampleLayout [1] s 1) = some (some sampleBytes) := by decide
example : (checkedWrite sampleKinds sampleLayout sampleFresh 4 (intValue (-9223372036854775808))).map
    (fun s => read s ⟨"Int",0⟩) = some (some (intValue 0)) := by decide
example : read (write sampleFresh ⟨"Int",0⟩ noncanonical) ⟨"Int",0⟩ ≠ some noncanonical := by decide

def mixedKinds : List String := ["Bool","Int","List[Int]","Bool","Bool","List[Int]","List[Int]","Int"]
example : ((layout mixedKinds).address.map Address.column) = [0,0,0,1,2,1,2,1] := by decide
example : (replay sampleKinds ([], List.replicate sampleKinds.length (intValue 0), sampleFresh)
    [(0,boolValue true),(1,sampleBytes),(4,intValue 9),(0,boolValue false)]).map
      (fun st => reconstruction sampleKinds sampleLayout st.1 st.2.2) =
       some [some (boolValue false),some sampleBytes,none,none,some (intValue 9),none,none] := by decide
example : replay sampleKinds ([], List.replicate sampleKinds.length (intValue 0), sampleFresh)
    [(0,boolValue true),(1,boolValue false)] = none := by decide

#print axioms address_rank
#print axioms forget_init
#print axioms store_other_initialized
#print axioms replay_fresh
#print axioms addresses_columns
#print axioms generated_bijection
#print axioms distinct_key
#print axioms read_write_other
#print axioms store_rel
#print axioms checked_write_correct
#print axioms ordered_reconstruction
#print axioms arbitrary_order_reads

end Lab126
