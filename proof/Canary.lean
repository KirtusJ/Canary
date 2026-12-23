/- Why Canary's rules hold. Lean 4, nothing else needed: `lean Canary.lean`.

   Part 1 is about sums, facts and reasons, as in src/sum.rs and `holds` in src/check.rs.
   Part 2 is a small processor with registers of 64 bits, and the checker for it: the same steps as in src/check.rs, for fewer
   instructions. The theorem `safe` says: whatever is accepted never touches memory it was not given, never leaves its code, and
   never writes what it may only read, whatever stands in memory, whatever the arguments are, and *whatever the helper says*.
   Part 3 is about the end, part 4 about single rules of the real checker that the small one does not have.

   This is a proof about the rules, not about the Rust program: that both are the same is seen by reading and by tests. -/
namespace Canary

/-! ## 1. Sums, facts and reasons -/

/-- What the names stand for. -/
abbrev Val := Nat → Int
/-- Names times numbers. -/
abbrev Terms := List (Nat × Int)
structure Sum where
  c : Int
  t : Terms
deriving Repr, DecidableEq

def ev (v : Val) : Terms → Int
  | [] => 0
  | (x, k) :: r => k * v x + ev v r
def Sum.at (s : Sum) (v : Val) : Int := s.c + ev v s.t
/-- A name a number of times more. What becomes zero goes. -/
def ins (x : Nat) (k : Int) : Terms → Terms
  | [] => if k = 0 then [] else [(x, k)]
  | (y, l) :: r => if y = x then (if k + l = 0 then r else (y, k + l) :: r) else (y, l) :: ins x k r
def addAll (t : Terms) (k : Int) : Terms → Terms
  | [] => t
  | (x, l) :: r => addAll (ins x (k * l) t) k r
/-- a + k·b -/
def Sum.plus (a b : Sum) (k : Int) : Sum := ⟨a.c + k * b.c, addAll a.t k b.t⟩
def num (c : Int) : Sum := ⟨c, []⟩
def name (x : Nat) : Sum := ⟨0, [(x, 1)]⟩
def Sum.shift (a : Sum) (c : Int) : Sum := ⟨a.c + c, a.t⟩

theorem ev_ins (v x k t) : ev v (ins x k t) = k * v x + ev v t := by
  induction t with
  | nil => simp only [ins]; split <;> simp_all [ev]
  | cons p r ih =>
    obtain ⟨y, l⟩ := p
    simp only [ins]
    split
    · rename_i h; subst h; split
      · rename_i h; simp only [ev]; have : (k + l) * v y = 0 := by rw [h]; simp
        rw [Int.add_mul] at this; omega
      · simp only [ev, Int.add_mul]; omega
    · simp only [ev, ih]; omega
theorem ev_addAll (v k t s) : ev v (addAll t k s) = ev v t + k * ev v s := by
  induction s generalizing t with
  | nil => simp [addAll, ev]
  | cons p r ih => obtain ⟨x, l⟩ := p; simp only [addAll, ih, ev_ins, ev, Int.mul_add, Int.mul_assoc]; omega
@[simp] theorem at_plus (a b k v) : (Sum.plus a b k).at v = a.at v + k * b.at v := by
  simp only [Sum.at, Sum.plus, ev_addAll, Int.mul_add]; omega
@[simp] theorem at_num (c v) : (num c).at v = c := by simp [num, Sum.at, ev]
@[simp] theorem at_name (x v) : (name x).at v = v x := by simp [name, Sum.at, ev]
@[simp] theorem at_shift (a c v) : (Sum.shift a c).at v = a.at v + c := by simp only [Sum.at, Sum.shift]; omega

/-- `times` times the goal is at least these facts, each taken so often, and a rest above -`times`. -/
structure Reason where
  times : Int
  facts : List (Nat × Int)
def rest (fs : List Sum) : List (Nat × Int) → Sum → Option Sum
  | [], s => some s
  | (i, k) :: r, s => if k < 0 then none else match fs[i]? with
    | none => none
    | some f => rest fs r (s.plus f (-k))
/-- The only place where anything is ever shown. -/
def holds (fs : List Sum) (goal : Sum) (r : Reason) : Bool :=
  decide (1 ≤ r.times) && match rest fs r.facts ((num 0).plus goal r.times) with
    | some s => s.t.isEmpty && decide (-r.times < s.c)
    | none => false

def All (v : Val) (fs : List Sum) : Prop := ∀ f ∈ fs, 0 ≤ f.at v
theorem rest_le {v fs} (h : All v fs) : ∀ {l s q}, rest fs l s = some q → q.at v ≤ s.at v := by
  intro l; induction l with
  | nil => intro s q e; simp only [rest, Option.some.injEq] at e; subst e; exact Int.le_refl _
  | cons p r ih =>
    obtain ⟨i, k⟩ := p; intro s q e
    simp only [rest] at e; split at e
    · cases e
    · split at e
      · cases e
      · rename_i hk _ f hf
        have a := ih e
        have b := Int.mul_nonneg (Int.not_lt.1 hk) (h f (List.mem_of_getElem? hf))
        rw [at_plus, Int.neg_mul] at a; omega
theorem holds_sound {v fs goal r} (e : holds fs goal r = true) (h : All v fs) : 0 ≤ goal.at v := by
  simp only [holds, Bool.and_eq_true, decide_eq_true_eq] at e
  obtain ⟨hm, e⟩ := e
  split at e
  · rename_i s hs
    simp only [Bool.and_eq_true, decide_eq_true_eq, List.isEmpty_iff] at e
    have a := rest_le h hs
    rw [at_plus, at_num] at a
    have b : s.at v = s.c := by simp [Sum.at, e.1, ev]
    apply Int.not_lt.1; intro n
    have c : r.times * goal.at v ≤ r.times * (-1) := Int.mul_le_mul_of_nonneg_left (by omega) (by omega)
    omega
  · cases e
/-- Whole numbers: g·x + c is not negative exactly if x + ⌊c/g⌋ is not. -/
theorem tight (g x c : Int) (hg : 0 < g) : 0 ≤ g * x + c ↔ 0 ≤ x + c / g := by
  have a := Int.emod_nonneg c (Int.ne_of_gt hg)
  have b := Int.emod_lt_of_pos c hg
  have d := Int.emod_add_mul_ediv c g
  constructor
  · intro h; apply Int.not_lt.1; intro n
    have : g * (x + c / g) ≤ g * (-1) := Int.mul_le_mul_of_nonneg_left (by omega) (by omega)
    rw [Int.mul_add] at this; omega
  · intro h; have := Int.mul_nonneg (Int.le_of_lt hg) h; rw [Int.mul_add] at this; omega

/-- Conclusions on the way, each with its reason, then the goal. -/
structure Proof where
  first : List (Sum × Reason)
  last : Reason
def Sum.below (n : Nat) (s : Sum) : Bool := s.t.all fun p => decide (p.1 < n)
def follows (n : Nat) (goal : Sum) (last : Reason) : List (Sum × Reason) → List Sum → Bool
  | [], fs => holds fs goal last
  | (f, r) :: l, fs => f.below n && holds fs f r && follows n goal last l (fs ++ [f])
theorem all_append {v fs f} (h : All v fs) (hf : 0 ≤ f.at v) : All v (fs ++ [f]) := by
  intro g hg; rcases List.mem_append.1 hg with x | x
  · exact h g x
  · rw [List.mem_singleton.1 x]; exact hf
theorem follows_sound {v n goal last} : ∀ {l fs}, follows n goal last l fs = true → All v fs → 0 ≤ goal.at v := by
  intro l; induction l with
  | nil => intro fs e h; exact holds_sound e h
  | cons p r ih => obtain ⟨f, q⟩ := p; intro fs e h
                   simp only [follows, Bool.and_eq_true] at e
                   exact ih e.2 (all_append h (holds_sound e.1.2 h))

/-! ## 2. A small processor and its checker -/

def W : Int := 2 ^ 64
/-- Two registers times numbers and a number. -/
structure Lin where
  c : Int
  a : Nat
  k : Int
  b : Nat
  l : Int
inductive Cond | eq | ne | below | aboveEq | above | belowEq
/-- One instruction each. `w`: how many bits. -/
inductive Op
  | set (r : Nat) (e : Lin) (w : Nat)
  | any (r : Nat) (most : Int)
  | shift (r : Nat) (e : Lin) (w k : Nat)
  | low (r : Nat) (e : Lin) (k : Nat)
  | load (r : Nat) (e : Lin) (size : Nat)
  | store (e : Lin) (size : Nat)
  | flags (x y : Lin) (w : Nat)
  | jump (c : Cond) (to : Nat)
  | go (to : Nat)
  | ret

/-- Memory that was given: where, how many bytes, and whether it may be written. -/
structure Region where
  base : Int
  bytes : Int
  write : Bool
/-- What stands in memory does not matter for safety, so a load gives any number of its size. -/
structure State where
  pc : Nat
  regs : Nat → Int
  flags : Option (Int × Int)
def Lin.val (e : Lin) (g : Nat → Int) : Int := e.c + e.k * g e.a + e.l * g e.b
def Cond.holds : Cond → Int → Int → Prop
  | .eq, x, y => x = y | .ne, x, y => x ≠ y | .below, x, y => x < y | .aboveEq, x, y => y ≤ x | .above, x, y => y < x | .belowEq, x, y => x ≤ y
def Cond.not : Cond → Cond
  | .eq => .ne | .ne => .eq | .below => .aboveEq | .aboveEq => .below | .above => .belowEq | .belowEq => .above
def upd (g : Nat → Int) (r : Nat) (x : Int) : Nat → Int := fun q => if q = r then x else g q

inductive Step (code : List Op) : State → State → Prop
  | set {pc g f r e w} : code[pc]? = some (.set r e w) → Step code ⟨pc, g, f⟩ ⟨pc + 1, upd g r (e.val g % 2 ^ w), f⟩
  | any {pc g f r most x} : code[pc]? = some (.any r most) → 0 ≤ x → x ≤ most → Step code ⟨pc, g, f⟩ ⟨pc + 1, upd g r x, f⟩
  | shift {pc g f r e w k} : code[pc]? = some (.shift r e w k) → Step code ⟨pc, g, f⟩ ⟨pc + 1, upd g r (e.val g % 2 ^ w / 2 ^ k), f⟩
  | low {pc g f r e k} : code[pc]? = some (.low r e k) → Step code ⟨pc, g, f⟩ ⟨pc + 1, upd g r (e.val g % 2 ^ k), f⟩
  | load {pc g f r e size x} : code[pc]? = some (.load r e size) → 0 ≤ x → x < 2 ^ (8 * size) → Step code ⟨pc, g, f⟩ ⟨pc + 1, upd g r x, f⟩
  | store {pc g f e size} : code[pc]? = some (.store e size) → Step code ⟨pc, g, f⟩ ⟨pc + 1, g, f⟩
  | flags {pc g f x y w} : code[pc]? = some (.flags x y w) → Step code ⟨pc, g, f⟩ ⟨pc + 1, g, some (x.val g % 2 ^ w, y.val g % 2 ^ w)⟩
  | goes {pc g x y c to} : code[pc]? = some (.jump c to) → c.holds x y → Step code ⟨pc, g, some (x, y)⟩ ⟨to, g, some (x, y)⟩
  | stays {pc g x y c to} : code[pc]? = some (.jump c to) → ¬ c.holds x y → Step code ⟨pc, g, some (x, y)⟩ ⟨pc + 1, g, some (x, y)⟩
  /- Flags nobody set hold anything. -/
  | either {pc g c to x y} : code[pc]? = some (.jump c to) → Step code ⟨pc, g, none⟩ ⟨pc, g, some (x, y)⟩
  | go {pc g f to} : code[pc]? = some (.go to) → Step code ⟨pc, g, f⟩ ⟨to, g, f⟩
/-- The bytes lie in one piece of memory that was given. -/
def Inside (mem : List Region) (a : Int) (size : Nat) (write : Bool) : Prop :=
  ∃ r ∈ mem, (write = true → r.write = true) ∧ r.base ≤ a ∧ a + size ≤ r.base + r.bytes
/-- What must never happen: the end of the code without a return, or memory that is not the function's. -/
def Bad (code : List Op) (mem : List Region) (s : State) : Prop :=
  match code[s.pc]? with
  | none => True
  | some (.load _ e size) => ¬ Inside mem (e.val s.regs % W) size false
  | some (.store e size) => ¬ Inside mem (e.val s.regs % W) size true
  | some _ => False
inductive Reach (code : List Op) (from_ : State) : State → Prop
  | start : Reach code from_ from_
  | step {s t} : Reach code from_ s → Step code s t → Reach code from_ t

/-- What the checker knows at a place. -/
structure Known where
  regs : Nat → Option Sum
  facts : List Sum
  names : Nat
  flags : Option (Sum × Sum)
structure Landing where
  place : Nat
  names : Nat
  regs : List (Nat × Sum)
  facts : List Sum
/-- The memory as the contract says it: base and length as sums of names. -/
structure Part where
  base : Sum
  bytes : Sum
  write : Bool
/-- The helper: any functions at all. -/
structure Helper where
  reason : Known → Sum → Option Proof
  wrap : Known → Sum → Nat → Option Sum
  memory : Known → Sum → Nat → Bool → Option (Nat × Sum)
  arrive : Known → Nat → Option (List Sum)

variable (h : Helper)
def shows (s : Known) (goal : Sum) : Bool := match h.reason s goal with
  | none => false
  | some p => follows s.names goal p.last p.first s.facts
def fresh (s : Known) (most : Int) : Known × Sum :=
  ({ s with names := s.names + 1, facts := s.facts ++ [name s.names, (num most).plus (name s.names) (-1)] }, name s.names)
def put (s : Known) (r : Nat) (x : Sum) : Known := { s with regs := fun q => if q = r then some x else s.regs q }
/-- A register nobody knows anything about gets a name. -/
def read (s : Known) (r : Nat) : Known × Sum := match s.regs r with
  | some x => (s, x)
  | none => let f := fresh s (W - 1); (put f.1 r f.2, f.2)
def lin (s : Known) (e : Lin) : Known × Sum :=
  let a := read s e.a
  let b := read a.1 e.b
  (b.1, ((num e.c).plus a.2 e.k).plus b.2 e.l)
/-- The number that the lowest w bits are, if the helper knows how often 2^w has to be taken away, or else a new name. -/
def exact (s : Known) (x : Sum) (w : Nat) : Known × Sum := match h.wrap s x w with
  | some t =>
    let y := x.plus t (-(2 ^ w))
    if t.below s.names && shows h s y && shows h s ((num (2 ^ w - 1)).plus y (-1)) then (s, y) else fresh s (2 ^ w - 1)
  | none => fresh s (2 ^ w - 1)
def reaches (parts : List Part) (s : Known) (a : Sum) (size : Nat) (write : Bool) : Bool := match h.memory s a size write with
  | none => false
  | some (k, t) => match parts[k]? with
    | none => false
    | some p =>
      let offset := (a.plus p.base (-1)).plus t (-W)
      (!write || p.write) && t.below s.names && shows h s offset && shows h s ((p.bytes.plus offset (-1)).shift (-size))
def learn (s : Known) (c : Cond) : List Sum := match s.flags with
  | none => []
  | some (x, y) =>
    let d := y.plus x (-1)
    match c with
    | .eq => [d, x.plus y (-1)]
    | .ne => if shows h s d then [d.shift (-1)] else if shows h s (x.plus y (-1)) then [(x.plus y (-1)).shift (-1)] else []
    | .below => [d.shift (-1)]
    | .belowEq => [d]
    | .above => [(x.plus y (-1)).shift (-1)]
    | .aboveEq => [x.plus y (-1)]
/-- The names of a landing are replaced by what they are where one comes from. -/
def subst (f : Nat → Sum) : Terms → Sum
  | [] => num 0
  | (x, k) :: r => (subst f r).plus (f x) k
def Sum.seen (s : Sum) (f : Nat → Sum) : Sum := (subst f s.t).shift s.c
def seenAs (shared : Nat) (l : List Sum) (n : Nat) : Sum := if n < shared then name n else l.getD (n - shared) (num 0)
variable (parts : List Part) (shared : Nat) (start : List Sum) (lands : List Landing)
def arrives (s : Known) (to : Nat) : Bool := match lands.find? (fun l => l.place == to), h.arrive s to with
  | some l, some names =>
    names.length == l.names && names.all (·.below s.names) &&
    (l.regs.all fun p => match s.regs p.1 with | some x => let d := x.plus (p.2.seen (seenAs shared names)) (-1); decide (d = num 0) || shows h s d && shows h s ((num 0).plus d (-1)) | none => false) &&
    l.facts.all fun f => shows h s (f.seen (seenAs shared names))
  | _, _ => false
def landed (l : Landing) : Known :=
  ⟨fun r => (l.regs.find? fun p => p.1 == r).map (·.2), start ++ l.facts, shared + l.names, none⟩
/-- One instruction. `none`: refused. `some none`: the way ends here. -/
def one (s : Known) : Op → Option (Option Known)
  | .set r e w => if w ≤ 64 then let x := lin s e; let y := exact h x.1 x.2 w; some (some (put y.1 r y.2)) else none
  | .any r most => if most < W then let x := fresh s most; some (some (put x.1 r x.2)) else none
  | .shift r e w k => if w ≤ 64 then
      let x := lin s e; let y := exact h x.1 x.2 w
      -- y = 2^k · q + rest
      let q := fresh y.1 (2 ^ w - 1)
      let d := y.2.plus q.2 (-(2 ^ k))
      some (some (put { q.1 with facts := q.1.facts ++ [d, (num (2 ^ k - 1)).plus d (-1)] } r q.2)) else none
  | .low r e k => if k ≤ 64 then let x := lin s e; let y := exact h x.1 x.2 k; some (some (put y.1 r y.2)) else none
  | .load r e size => if size ≤ 8 then
      let x := lin s e
      if reaches h parts x.1 x.2 size false then let y := fresh x.1 (2 ^ (8 * size) - 1); some (some (put y.1 r y.2)) else none else none
  | .store e size => let x := lin s e; if reaches h parts x.1 x.2 size true then some (some x.1) else none
  | .flags x y w => if w ≤ 64 then
      let a := lin s x; let a' := exact h a.1 a.2 w
      let b := lin a'.1 y; let b' := exact h b.1 b.2 w
      some (some { b'.1 with flags := some (a'.2, b'.2) }) else none
  | .jump c to => if arrives h shared lands { s with facts := s.facts ++ learn h s c } to
      then some (some { s with facts := s.facts ++ learn h s c.not }) else none
  | .go to => if arrives h shared lands s to then some none else none
  | .ret => some none
/-- From here on, instruction by instruction, until the way ends or comes to a landing. -/
def way (code : List Op) : Nat → Known → Nat → Bool
  | 0, _, _ => false
  | n + 1, s, pc => match code[pc]? with
    | none => false
    | some op => match one h parts shared lands s op with
      | none => false
      | some none => true
      | some (some t) => if lands.any (·.place == pc + 1) then arrives h shared lands t (pc + 1) else way code n t (pc + 1)
/-- The whole check: the way from the start, and the way from every landing. -/
def accept (code : List Op) (regs : List (Nat × Sum)) : Bool :=
  way h parts shared lands code code.length (landed shared start ⟨0, 0, regs, []⟩) 0 &&
  (lands.all fun l => way h parts shared lands code code.length (landed shared start l) l.place) &&
  start.all (·.below shared) && regs.all (·.2.below shared) && parts.all (fun p => p.base.below shared && p.bytes.below shared) &&
  lands.all fun l => l.regs.all (·.2.below (shared + l.names)) && l.facts.all (·.below (shared + l.names))

/-! ### Why it is safe -/

def Cong (a b : Int) : Prop := ∃ t, a = b + W * t
theorem Cong.of_eq {a b} (e : a = b) : Cong a b := ⟨0, by simp [e]⟩
theorem Cong.lin {a a' b b' c k l} : Cong a a' → Cong b b' → Cong (c + k * a + l * b) (c + k * a' + l * b') := by
  rintro ⟨t, rfl⟩ ⟨u, rfl⟩
  refine ⟨k * t + l * u, ?_⟩
  simp only [Int.mul_add, Int.mul_left_comm k W, Int.mul_left_comm l W]; omega
theorem pow_pos (w : Nat) : (0 : Int) < 2 ^ w := Int.pow_pos (by decide)
theorem W_split {w : Nat} (hw : w ≤ 64) : W = 2 ^ w * 2 ^ (64 - w) := by
  rw [← Int.pow_add]; have : w + (64 - w) = 64 := by omega
  rw [this]; rfl
theorem pow_le_W {w : Nat} (hw : w ≤ 64) : (2 : Int) ^ w ≤ W := by
  rw [W_split hw]
  have a := pow_pos w; have b := pow_pos (64 - w)
  have : (2 : Int) ^ w * 1 ≤ 2 ^ w * 2 ^ (64 - w) := Int.mul_le_mul_of_nonneg_left (by omega) (by omega)
  omega
theorem mod_unique {m a b t : Int} (e : a = b + m * t) (h0 : 0 ≤ b) (h1 : b < m) : a % m = b := by
  rw [e, Int.add_mul_emod_self_left]; exact Int.emod_eq_of_lt h0 h1
theorem Cong.mod {a b w} (hw : w ≤ 64) : Cong a b → ∃ t, b = a + 2 ^ w * t := by
  rintro ⟨t, rfl⟩; refine ⟨-(2 ^ (64 - w) * t), ?_⟩
  rw [W_split hw, Int.mul_neg, Int.mul_assoc]; omega

def Agree (n : Nat) (v u : Val) : Prop := ∀ x, x < n → u x = v x
theorem Agree.refl (n v) : Agree n v v := fun _ _ => rfl
theorem Agree.trans {n m v u w} (a : Agree n v u) (b : Agree m u w) (h : n ≤ m) : Agree n v w :=
  fun x hx => (b x (Nat.lt_of_lt_of_le hx h)).trans (a x hx)

theorem below_iff {n s} : Sum.below n s = true ↔ ∀ p ∈ s.t, p.1 < n := by simp [Sum.below]
theorem ev_agree {n v u} (a : Agree n v u) : ∀ {t : Terms}, (∀ p ∈ t, p.1 < n) → ev u t = ev v t := by
  intro t; induction t with
  | nil => intro _; rfl
  | cons p r ih => intro h; simp only [ev]; rw [a p.1 (h p (by simp)), ih fun q hq => h q (by simp [hq])]
theorem at_agree {n v u s} (a : Agree n v u) (b : Sum.below n s = true) : s.at u = s.at v := by
  simp only [Sum.at]; rw [ev_agree a (below_iff.1 b)]
theorem mem_ins {x k t} : ∀ {p}, p ∈ ins x k t → p.1 = x ∨ ∃ q ∈ t, q.1 = p.1 := by
  induction t with
  | nil => intro p h; simp only [ins] at h; split at h <;> simp_all
  | cons q r ih =>
    intro p h; obtain ⟨y, l⟩ := q; simp only [ins] at h
    split at h
    · split at h
      · exact .inr ⟨p, by simp [h], rfl⟩
      · rcases List.mem_cons.1 h with e | e
        · subst e; exact .inr ⟨(y, l), by simp, rfl⟩
        · exact .inr ⟨p, by simp [e], rfl⟩
    · rcases List.mem_cons.1 h with e | e
      · subst e; exact .inr ⟨(y, l), by simp, rfl⟩
      · rcases ih e with e | ⟨q, hq, e⟩
        · exact .inl e
        · exact .inr ⟨q, by simp [hq], e⟩
theorem mem_addAll {k s} : ∀ {t p}, p ∈ addAll t k s → (∃ q ∈ t, q.1 = p.1) ∨ ∃ q ∈ s, q.1 = p.1 := by
  induction s with
  | nil => intro t p h; exact .inl ⟨p, h, rfl⟩
  | cons a r ih =>
    intro t p h; obtain ⟨x, l⟩ := a; simp only [addAll] at h
    rcases ih h with ⟨q, hq, e⟩ | ⟨q, hq, e⟩
    · rcases mem_ins hq with f | ⟨q', hq', f⟩
      · exact .inr ⟨(x, l), by simp, by simpa [f] using e⟩
      · exact .inl ⟨q', hq', f.trans e⟩
    · exact .inr ⟨q, by simp [hq], e⟩
theorem below_plus {n a b k} (ha : Sum.below n a = true) (hb : Sum.below n b = true) : (a.plus b k).below n = true := by
  rw [below_iff] at *; intro p hp
  rcases mem_addAll hp with ⟨q, hq, e⟩ | ⟨q, hq, e⟩
  · rw [← e]; exact ha q hq
  · rw [← e]; exact hb q hq
theorem below_num (n c) : (num c).below n = true := by simp [num, Sum.below]
theorem below_name {n x} (h : x < n) : (name x).below n = true := by simp [name, Sum.below, h]
theorem below_shift {n a c} (h : Sum.below n a = true) : (a.shift c).below n = true := h
theorem below_mono {n m s} (h : Sum.below n s = true) (l : n ≤ m) : Sum.below m s = true := by
  rw [below_iff] at *; exact fun p hp => Nat.lt_of_lt_of_le (h p hp) l

/-- What the checker knows is true, for these values of the names. -/
structure Rep (v : Val) (s : Known) (g : Nat → Int) (f : Option (Int × Int)) : Prop where
  facts : All v s.facts
  regs : ∀ r x, s.regs r = some x → Cong (x.at v) (g r)
  flags : ∀ x y, s.flags = some (x, y) → f = some (x.at v, y.at v)
  factsB : ∀ x ∈ s.facts, x.below s.names = true
  regsB : ∀ r x, s.regs r = some x → x.below s.names = true
  flagsB : ∀ x y, s.flags = some (x, y) → x.below s.names = true ∧ y.below s.names = true
def Words (g : Nat → Int) : Prop := ∀ r, 0 ≤ g r ∧ g r < W

theorem Rep.more {v s g f x} (R : Rep v s g f) (h : 0 ≤ x.at v) (b : x.below s.names = true) :
    Rep v { s with facts := s.facts ++ [x] } g f :=
  ⟨all_append R.facts h, R.regs, R.flags, by
    intro y hy; rcases List.mem_append.1 hy with e | e
    · exact R.factsB y e
    · rw [List.mem_singleton.1 e]; exact b, R.regsB, R.flagsB⟩
theorem fresh_ok {v s g f most x} (R : Rep v s g f) (h0 : 0 ≤ x) (h1 : x ≤ most) :
    ∃ u, Agree s.names v u ∧ Rep u (fresh s most).1 g f ∧ (fresh s most).2.at u = x ∧ (fresh s most).2.below (fresh s most).1.names = true ∧ (fresh s most).1.names = s.names + 1 := by
  let u : Val := fun y => if y = s.names then x else v y
  have a : Agree s.names v u := fun y hy => by simp [u, Nat.ne_of_lt hy]
  have e : u s.names = x := by simp [u]
  have le : s.names ≤ s.names + 1 := Nat.le_succ _
  have bn : (name s.names).below (s.names + 1) = true := below_name (Nat.lt_succ_self _)
  refine ⟨u, a, ⟨?_, ?_, ?_, ?_, ?_, ?_⟩, by simp [fresh, e], bn, rfl⟩
  · intro y hy; simp only [fresh, List.mem_append, List.mem_cons, List.not_mem_nil, or_false] at hy
    rcases hy with hy | rfl | rfl
    · rw [at_agree a (R.factsB y hy)]; exact R.facts y hy
    · rw [at_name, e]; exact h0
    · rw [at_plus, at_num, at_name, e]; omega
  · intro r y hy; rw [at_agree a (R.regsB r y hy)]; exact R.regs r y hy
  · intro y z hy; have b := R.flagsB y z hy; rw [at_agree a b.1, at_agree a b.2]; exact R.flags y z hy
  · intro y hy; simp only [fresh, List.mem_append, List.mem_cons, List.not_mem_nil, or_false] at hy
    rcases hy with hy | rfl | rfl
    · exact below_mono (R.factsB y hy) le
    · exact bn
    · exact below_plus (below_num _ _) bn
  · intro r y hy; exact below_mono (R.regsB r y hy) le
  · intro y z hy; have b := R.flagsB y z hy; exact ⟨below_mono b.1 le, below_mono b.2 le⟩
theorem put_ok {v s g f r x z} (R : Rep v s g f) (h : Cong (x.at v) z) (b : x.below s.names = true) :
    Rep v (put s r x) (upd g r z) f := by
  refine ⟨R.facts, ?_, R.flags, R.factsB, ?_, R.flagsB⟩
  · intro q y hy; simp only [put] at hy; simp only [upd]; split at hy
    · rename_i e; simp only [Option.some.injEq] at hy; subst hy; simp [e, h]
    · rename_i e; simp only [e, if_false]; exact R.regs q y hy
  · intro q y hy; simp only [put] at hy; split at hy
    · simp only [Option.some.injEq] at hy; subst hy; exact b
    · exact R.regsB q y hy
theorem upd_self (g : Nat → Int) (r : Nat) : upd g r (g r) = g := by funext q; simp only [upd]; split <;> simp_all
theorem read_ok {v s g f} (r : Nat) (R : Rep v s g f) (G : Words g) :
    ∃ u, Agree s.names v u ∧ Rep u (read s r).1 g f ∧ Cong ((read s r).2.at u) (g r) ∧ (read s r).2.below (read s r).1.names = true ∧ s.names ≤ (read s r).1.names := by
  simp only [read]; split
  · rename_i x hx; exact ⟨v, Agree.refl _ _, R, R.regs r x hx, R.regsB r x hx, Nat.le_refl _⟩
  · obtain ⟨u, a, R', e, b, n⟩ := fresh_ok (most := W - 1) R (G r).1 (by have := (G r).2; omega)
    refine ⟨u, a, ?_, .of_eq e, b, by simp only [put]; omega⟩
    have := put_ok (r := r) R' (Cong.of_eq e) b; rwa [upd_self] at this
theorem lin_ok {v s g f} (e : Lin) (R : Rep v s g f) (G : Words g) :
    ∃ u, Agree s.names v u ∧ Rep u (lin s e).1 g f ∧ Cong ((lin s e).2.at u) (e.val g) ∧ (lin s e).2.below (lin s e).1.names = true ∧ s.names ≤ (lin s e).1.names := by
  obtain ⟨u, a, R, c, b, n⟩ := read_ok e.a R G
  obtain ⟨w, a', R', c', b', n'⟩ := read_ok e.b R G
  refine ⟨w, a.trans a' n, R', ?_, below_plus (below_plus (below_num _ _) (below_mono b n')) b', Nat.le_trans n n'⟩
  simp only [lin, at_plus, at_num, Lin.val]; rw [at_agree a' b]; exact Cong.lin c c'
theorem shows_ok {h v s g f goal} (R : Rep v s g f) (e : shows h s goal = true) : 0 ≤ goal.at v := by
  simp only [shows] at e; split at e
  · cases e
  · exact follows_sound e R.facts
theorem exact_ok {h v s g f x z w} (hw : w ≤ 64) (R : Rep v s g f) (c : Cong (x.at v) z) (b : x.below s.names = true) :
    ∃ u, Agree s.names v u ∧ Rep u (exact h s x w).1 g f ∧ (exact h s x w).2.at u = z % 2 ^ w ∧ (exact h s x w).2.below (exact h s x w).1.names = true ∧ s.names ≤ (exact h s x w).1.names := by
  have new : ∃ u, Agree s.names v u ∧ Rep u (fresh s (2 ^ w - 1)).1 g f ∧ (fresh s (2 ^ w - 1)).2.at u = z % 2 ^ w ∧ (fresh s (2 ^ w - 1)).2.below (fresh s (2 ^ w - 1)).1.names = true ∧ s.names ≤ (fresh s (2 ^ w - 1)).1.names := by
    have p := pow_pos w
    obtain ⟨u, a, R', e, b, n⟩ := fresh_ok (most := 2 ^ w - 1) R (Int.emod_nonneg z (Int.ne_of_gt p)) (by have := Int.emod_lt_of_pos z p; omega)
    exact ⟨u, a, R', e, b, by omega⟩
  simp only [exact]; split
  · rename_i t _; split
    · rename_i k; simp only [Bool.and_eq_true] at k
      have lo := shows_ok R k.1.2; have hi := shows_ok R k.2
      refine ⟨v, Agree.refl _ _, R, ?_, below_plus b k.1.1, Nat.le_refl _⟩
      obtain ⟨q, hq⟩ := c.mod hw
      rw [at_plus, at_num] at hi; rw [at_plus] at lo hi ⊢
      refine (mod_unique (t := q + t.at v) ?_ (by omega) (by omega)).symm
      rw [hq, Int.mul_add, Int.neg_mul]; omega
    · exact new
  · exact new
theorem reaches_ok {h v s g f a z size write} {parts : List Part} (R : Rep v s g f) (c : Cong (a.at v) z)
    (room : ∀ p ∈ parts, 0 ≤ p.base.at v ∧ p.base.at v + p.bytes.at v < W) (e : reaches h parts s a size write = true) :
    Inside (parts.map fun p => ⟨p.base.at v, p.bytes.at v, p.write⟩) (z % W) size write := by
  simp only [reaches] at e; split at e
  · cases e
  · rename_i k t _; split at e
    · cases e
    · rename_i p hp; simp only [Bool.and_eq_true] at e
      have lo := shows_ok R e.1.2; have hi := shows_ok R e.2
      have m := List.mem_of_getElem? hp; have ro := room p m
      obtain ⟨q, hq⟩ := c
      simp only [at_shift, at_plus, Int.neg_mul] at lo hi
      have q' : z % W = p.base.at v + (a.at v - p.base.at v - W * t.at v) := by
        refine mod_unique (t := t.at v - q) ?_ (by omega) (by omega)
        rw [Int.mul_sub]; omega
      refine ⟨_, List.mem_map.2 ⟨p, m, rfl⟩, ?_, ?_, ?_⟩
      · intro w; simpa [w] using e.1.1.1
      · simp only; omega
      · simp only; omega

theorem at_subst (v σ) : ∀ t, (subst σ t).at v = ev (fun n => (σ n).at v) t := by
  intro t; induction t with
  | nil => simp [subst, ev]
  | cons p r ih => obtain ⟨x, k⟩ := p; simp only [subst, at_plus, ih, ev]; omega
theorem at_seen (v σ s) : (Sum.seen s σ).at v = s.at (fun n => (σ n).at v) := by
  rw [Sum.seen, at_shift, at_subst, Sum.at]; omega
theorem learn_ok {h v s g x y c} (R : Rep v s g (some (x, y))) (k : c.holds x y) :
    All v (learn h s c) ∧ ∀ z ∈ learn h s c, z.below s.names = true := by
  simp only [learn]; split
  · constructor <;> intro z hz <;> cases hz
  · rename_i a b e
    have l := R.flags a b e; simp only [Option.some.injEq, Prod.mk.injEq] at l; obtain ⟨rfl, rfl⟩ := l
    have B := R.flagsB a b e
    have d1 := below_plus (k := -1) B.2 B.1; have d2 := below_plus (k := -1) B.1 B.2
    cases c <;> simp only [Cond.holds] at k
    case ne =>
      simp only; split
      · rename_i q; have q := shows_ok R q; rw [at_plus] at q
        constructor <;> intro z hz <;> rw [List.mem_singleton.1 hz]
        · rw [at_shift, at_plus]; omega
        · exact below_shift d1
      · split
        · rename_i q; have q := shows_ok R q; rw [at_plus] at q
          constructor <;> intro z hz <;> rw [List.mem_singleton.1 hz]
          · rw [at_shift, at_plus]; omega
          · exact below_shift d2
        · constructor <;> intro z hz <;> cases hz
    all_goals
      constructor <;> intro z hz <;> simp only [List.mem_cons, List.not_mem_nil, or_false] at hz
      · rcases hz with rfl | rfl <;> simp only [at_shift, at_plus] <;> omega
      · rcases hz with rfl | rfl <;> first | exact d1 | exact d2 | exact below_shift d1 | exact below_shift d2

section main
variable {h : Helper} {parts : List Part} {shared : Nat} {start : List Sum} {lands : List Landing} {code : List Op}
/-- What is true of a landing in an accepted program. -/
structure Checked (h : Helper) (parts : List Part) (shared : Nat) (start : List Sum) (lands : List Landing) (code : List Op) : Prop where
  ways : ∀ l ∈ lands, way h parts shared lands code code.length (landed shared start l) l.place = true
  startB : ∀ f ∈ start, f.below shared = true
  partsB : ∀ p ∈ parts, p.base.below shared = true ∧ p.bytes.below shared = true
  regsB : ∀ l ∈ lands, ∀ p ∈ l.regs, p.2.below (shared + l.names) = true
  factsB : ∀ l ∈ lands, ∀ f ∈ l.facts, f.below (shared + l.names) = true

theorem landed_ok {v g f} {l : Landing} (hs : All v start) (hf : All v l.facts) (hr : ∀ p ∈ l.regs, Cong (p.2.at v) (g p.1))
    (sB : ∀ f ∈ start, f.below shared = true) (rB : ∀ p ∈ l.regs, p.2.below (shared + l.names) = true)
    (fB : ∀ f ∈ l.facts, f.below (shared + l.names) = true) : Rep v (landed shared start l) g f := by
  have find : ∀ {r x}, (landed shared start l).regs r = some x → ∃ p ∈ l.regs, p.1 = r ∧ p.2 = x := by
    intro r x e; simp only [landed, Option.map_eq_some_iff] at e
    obtain ⟨p, hp, e⟩ := e
    exact ⟨p, List.mem_of_find?_eq_some hp, by simpa using List.find?_some hp, e⟩
  refine ⟨?_, ?_, ?_, ?_, ?_, ?_⟩
  · intro x hx; rcases List.mem_append.1 hx with e | e
    · exact hs x e
    · exact hf x e
  · intro r x e; obtain ⟨p, m, rfl, rfl⟩ := find e; exact hr p m
  · intro x y e; cases e
  · intro x hx; rcases List.mem_append.1 hx with e | e
    · exact below_mono (sB x e) (Nat.le_add_right _ _)
    · exact fB x e
  · intro r x e; obtain ⟨p, m, rfl, rfl⟩ := find e; exact rB p m
  · intro x y e; cases e

theorem arrives_ok {v s g f f' to} (C : Checked h parts shared start lands code) (R : Rep v s g f) (S : All v start)
    (e : arrives h shared lands s to = true) :
    ∃ l ∈ lands, l.place = to ∧ ∃ u, Agree shared v u ∧ All u start ∧ Rep u (landed shared start l) g f' := by
  simp only [arrives] at e; split at e
  · rename_i l names hl _
    have m := List.mem_of_find?_eq_some hl
    have place : l.place = to := by simpa using List.find?_some hl
    simp only [Bool.and_eq_true, List.all_eq_true] at e
    let u : Val := fun x => (seenAs shared names x).at v
    have a : Agree shared v u := fun x hx => by simp [u, seenAs, hx]
    have S' : All u start := fun x hx => by rw [at_agree a (C.startB x hx)]; exact S x hx
    refine ⟨l, m, place, u, a, S', landed_ok S' ?_ ?_ C.startB (C.regsB l m) (C.factsB l m)⟩
    · intro x hx; have := shows_ok R (e.2 x hx); rwa [at_seen] at this
    · intro p hp; have q := e.1.2 p hp; split at q
      · rename_i x hx
        have eq : x.at v = p.2.at u := by
          simp only [Bool.or_eq_true, decide_eq_true_eq, Bool.and_eq_true] at q
          rcases q with q | q
          · have := congrArg (·.at v) q; simp only [at_plus, at_num, at_seen] at this; change x.at v = p.2.at (fun n => (seenAs shared names n).at v); omega
          · have a := shows_ok R q.1; have b := shows_ok R q.2
            simp only [at_plus, at_num, at_seen] at a b; change x.at v = p.2.at (fun n => (seenAs shared names n).at v); omega
        rw [← eq]; exact R.regs _ x hx
      · cases q
  · cases e

/-- What holds in every state an accepted program can reach. -/
def Inv (h : Helper) (parts : List Part) (shared : Nat) (start : List Sum) (lands : List Landing) (code : List Op) (v0 : Val) (st : State) : Prop :=
  ∃ v s n, Rep v s st.regs st.flags ∧ Words st.regs ∧ All v start ∧ Agree shared v0 v ∧ shared ≤ s.names ∧ way h parts shared lands code n s st.pc = true

theorem inv_land {v0 v s g f f' to} (C : Checked h parts shared start lands code) (R : Rep v s g f) (G : Words g) (S : All v start)
    (A : Agree shared v0 v) (e : arrives h shared lands s to = true) : Inv h parts shared start lands code v0 ⟨to, g, f'⟩ := by
  obtain ⟨l, m, rfl, u, a, S', R'⟩ := arrives_ok (f' := f') C R S e
  exact ⟨u, _, _, R', G, S', A.trans a (Nat.le_refl _), Nat.le_add_right _ _, C.ways l m⟩
/-- The way goes on with the next instruction, or it has come to a landing. -/
theorem inv_next {v0 v s g f n pc} (C : Checked h parts shared start lands code) (R : Rep v s g f) (G : Words g) (S : All v start)
    (A : Agree shared v0 v) (l : shared ≤ s.names)
    (e : (if lands.any (·.place == pc + 1) then arrives h shared lands s (pc + 1) else way h parts shared lands code n s (pc + 1)) = true) :
    Inv h parts shared start lands code v0 ⟨pc + 1, g, f⟩ := by
  split at e
  · exact inv_land C R G S A e
  · exact ⟨v, s, n, R, G, S, A, l, e⟩
theorem words_upd {g r x} (G : Words g) (h0 : 0 ≤ x) (h1 : x < W) : Words (upd g r x) := by
  intro q; simp only [upd]; split
  · exact ⟨h0, h1⟩
  · exact G q
theorem mod_word {w z} (hw : w ≤ 64) : 0 ≤ z % (2 : Int) ^ w ∧ z % (2 : Int) ^ w < W :=
  ⟨Int.emod_nonneg _ (Int.ne_of_gt (pow_pos w)), Int.lt_of_lt_of_le (Int.emod_lt_of_pos _ (pow_pos w)) (pow_le_W hw)⟩
theorem all_agree {v u} (a : Agree shared v u) (B : ∀ f ∈ start, f.below shared = true) (S : All v start) : All u start :=
  fun x hx => by rw [at_agree a (B x hx)]; exact S x hx

theorem inv_step {v0 s t} (C : Checked h parts shared start lands code) (I : Inv h parts shared start lands code v0 s) (e : Step code s t) :
    Inv h parts shared start lands code v0 t := by
  obtain ⟨v, k, n, R, G, S, A, l, w⟩ := I
  cases n with
  | zero => cases w
  | succ n =>
  cases e
  case set pc g f r e b hc =>
    by_cases hw : b ≤ 64
    case neg => simp [way, hc, one, hw] at w
    simp only [way, hc, one, if_pos hw] at w
    obtain ⟨u, a, R, c, b1, n1⟩ := lin_ok e R G
    obtain ⟨u', a', R, c', b2, n2⟩ := exact_ok (h := h) hw R c b1
    have a := a.trans a' n1
    refine inv_next C (put_ok R (.of_eq c') b2) (words_upd G (mod_word hw).1 (mod_word hw).2) (all_agree (fun x hx => a x (Nat.lt_of_lt_of_le hx l)) C.startB S)
      (A.trans (fun x hx => a x (Nat.lt_of_lt_of_le hx l)) (Nat.le_refl _)) (Nat.le_trans l (Nat.le_trans n1 n2)) w
  case any pc g f r most x hc h0 h1 =>
    by_cases hw : most < W
    case neg => simp [way, hc, one, hw] at w
    simp only [way, hc, one, if_pos hw] at w
    obtain ⟨u, a, R, c, b1, n1⟩ := fresh_ok R h0 h1
    refine inv_next C (put_ok R (.of_eq c) b1) (words_upd G h0 (by omega)) (all_agree (fun x hx => a x (Nat.lt_of_lt_of_le hx l)) C.startB S)
      (A.trans (fun x hx => a x (Nat.lt_of_lt_of_le hx l)) (Nat.le_refl _)) (by simp only [put]; omega) w
  case low pc g f r e b hc =>
    by_cases hw : b ≤ 64
    case neg => simp [way, hc, one, hw] at w
    simp only [way, hc, one, if_pos hw] at w
    obtain ⟨u, a, R, c, b1, n1⟩ := lin_ok e R G
    obtain ⟨u', a', R, c', b2, n2⟩ := exact_ok (h := h) hw R c b1
    have a := a.trans a' n1
    refine inv_next C (put_ok R (.of_eq c') b2) (words_upd G (mod_word hw).1 (mod_word hw).2) (all_agree (fun x hx => a x (Nat.lt_of_lt_of_le hx l)) C.startB S)
      (A.trans (fun x hx => a x (Nat.lt_of_lt_of_le hx l)) (Nat.le_refl _)) (Nat.le_trans l (Nat.le_trans n1 n2)) w
  case shift pc g f r e b j hc =>
    by_cases hw : b ≤ 64
    case neg => simp [way, hc, one, hw] at w
    simp only [way, hc, one, if_pos hw] at w
    obtain ⟨u, a, R, c, b1, n1⟩ := lin_ok e R G
    obtain ⟨u', a', R, c', b2, n2⟩ := exact_ok (h := h) hw R c b1
    have m := mod_word (z := e.val g) hw
    have m' := Int.emod_lt_of_pos (e.val g) (pow_pos b)
    have pj := pow_pos j
    have q0 : 0 ≤ e.val g % 2 ^ b / 2 ^ j := Int.ediv_nonneg m.1 (Int.le_of_lt pj)
    have q1 : e.val g % 2 ^ b / 2 ^ j ≤ e.val g % 2 ^ b := Int.ediv_le_self _ m.1
    obtain ⟨u2, a2, R, c2, b3, n3⟩ := fresh_ok (most := 2 ^ b - 1) R q0 (by omega)
    have d0 := Int.emod_nonneg (e.val g % 2 ^ b) (Int.ne_of_gt pj)
    have d1 := Int.emod_lt_of_pos (e.val g % 2 ^ b) pj
    have d2 := Int.emod_add_mul_ediv (e.val g % 2 ^ b) (2 ^ j)
    have c' : (exact h (lin k e).1 (lin k e).2 b).2.at u' = e.val g % 2 ^ b := c'
    have old := at_agree a2 b2
    have bd := below_plus (k := -(2 ^ j)) (below_mono b2 (Nat.le_of_lt (by rw [n3]; exact Nat.lt_succ_self _))) b3
    have R := R.more (x := (exact h (lin k e).1 (lin k e).2 b).2.plus (fresh (exact h (lin k e).1 (lin k e).2 b).1 (2 ^ b - 1)).2 (-(2 ^ j)))
      (by rw [at_plus, old, c', c2, Int.neg_mul]; omega) bd
    have R := R.more (x := (num (2 ^ j - 1)).plus ((exact h (lin k e).1 (lin k e).2 b).2.plus (fresh (exact h (lin k e).1 (lin k e).2 b).1 (2 ^ b - 1)).2 (-(2 ^ j))) (-1))
      (by rw [at_plus, at_plus, at_num, old, c', c2, Int.neg_mul, Int.neg_mul]; omega) (below_plus (below_num _ _) bd)
    have a := (a.trans a' n1).trans a2 (Nat.le_trans n1 n2)
    simp only [List.append_assoc, List.cons_append, List.nil_append] at R
    refine inv_next C (put_ok R (.of_eq c2) b3) (words_upd G q0 (by omega)) (all_agree (fun x hx => a x (Nat.lt_of_lt_of_le hx l)) C.startB S)
      (A.trans (fun x hx => a x (Nat.lt_of_lt_of_le hx l)) (Nat.le_refl _)) (by simp only [put]; omega) w
  case load pc g f r e size x hc h0 h1 =>
    by_cases hw : size ≤ 8
    case neg => simp [way, hc, one, hw] at w
    by_cases ok : reaches h parts (lin k e).1 (lin k e).2 size false = true
    case neg => simp [way, hc, one, hw, ok] at w
    simp only [way, hc, one, if_pos hw, if_pos ok] at w
    obtain ⟨u, a, R, c, b1, n1⟩ := lin_ok e R G
    obtain ⟨u', a', R, c', b2, n2⟩ := fresh_ok (most := 2 ^ (8 * size) - 1) R h0 (by omega)
    have a := a.trans a' n1
    have := pow_le_W (w := 8 * size) (by omega)
    refine inv_next C (put_ok R (.of_eq c') b2) (words_upd G h0 (by omega)) (all_agree (fun x hx => a x (Nat.lt_of_lt_of_le hx l)) C.startB S)
      (A.trans (fun x hx => a x (Nat.lt_of_lt_of_le hx l)) (Nat.le_refl _)) (by simp only [put]; omega) w
  case store pc g f e size hc =>
    by_cases ok : reaches h parts (lin k e).1 (lin k e).2 size true = true
    case neg => simp [way, hc, one, ok] at w
    simp only [way, hc, one, if_pos ok] at w
    obtain ⟨u, a, R, c, b1, n1⟩ := lin_ok e R G
    exact inv_next C R G (all_agree (fun x hx => a x (Nat.lt_of_lt_of_le hx l)) C.startB S)
      (A.trans (fun x hx => a x (Nat.lt_of_lt_of_le hx l)) (Nat.le_refl _)) (Nat.le_trans l n1) w
  case flags pc g f x y b hc =>
    by_cases hw : b ≤ 64
    case neg => simp [way, hc, one, hw] at w
    simp only [way, hc, one, if_pos hw] at w
    obtain ⟨u1, a1, R, c1, b1, n1⟩ := lin_ok x R G
    obtain ⟨u2, a2, R, c2, b2, n2⟩ := exact_ok (h := h) hw R c1 b1
    obtain ⟨u3, a3, R, c3, b3, n3⟩ := lin_ok y R G
    obtain ⟨u4, a4, R, c4, b4, n4⟩ := exact_ok (h := h) hw R c3 b3
    have a := ((a1.trans a2 n1).trans a3 (Nat.le_trans n1 n2)).trans a4 (Nat.le_trans n1 (Nat.le_trans n2 n3))
    have a34 := a3.trans a4 n3
    have b2' := below_mono b2 (Nat.le_trans n3 n4)
    have R' : Rep u4 { (exact h (lin (exact h (lin k x).1 (lin k x).2 b).1 y).1 (lin (exact h (lin k x).1 (lin k x).2 b).1 y).2 b).1 with
        flags := some ((exact h (lin k x).1 (lin k x).2 b).2, (exact h (lin (exact h (lin k x).1 (lin k x).2 b).1 y).1 (lin (exact h (lin k x).1 (lin k x).2 b).1 y).2 b).2) }
        g (some (x.val g % 2 ^ b, y.val g % 2 ^ b)) := by
      refine ⟨R.facts, R.regs, ?_, R.factsB, R.regsB, ?_⟩
      · intro p q e; simp only [Option.some.injEq, Prod.mk.injEq] at e; obtain ⟨rfl, rfl⟩ := e
        rw [at_agree a34 b2, c2, c4]
      · intro p q e; simp only [Option.some.injEq, Prod.mk.injEq] at e; obtain ⟨rfl, rfl⟩ := e
        exact ⟨b2', b4⟩
    exact inv_next C R' G (all_agree (fun x hx => a x (Nat.lt_of_lt_of_le hx l)) C.startB S)
      (A.trans (fun x hx => a x (Nat.lt_of_lt_of_le hx l)) (Nat.le_refl _)) (Nat.le_trans l (Nat.le_trans n1 (Nat.le_trans n2 (Nat.le_trans n3 n4)))) w
  case goes pc g x y c to hc hk =>
    by_cases ha : arrives h shared lands { k with facts := k.facts ++ learn h k c } to = true
    case neg => simp [way, hc, one, ha] at w
    have L := learn_ok (h := h) R hk
    exact inv_land C (s := { k with facts := k.facts ++ learn h k c }) (f := some (x, y))
      ⟨fun z hz => (List.mem_append.1 hz).elim (R.facts z) (L.1 z), R.regs, R.flags, fun z hz => (List.mem_append.1 hz).elim (R.factsB z) (L.2 z), R.regsB, R.flagsB⟩ G S A ha
  case stays pc g x y c to hc hk =>
    by_cases ha : arrives h shared lands { k with facts := k.facts ++ learn h k c } to = true
    case neg => simp [way, hc, one, ha] at w
    simp only [way, hc, one, if_pos ha] at w
    have hk : c.not.holds x y := by cases c <;> simp only [Cond.holds, Cond.not] at hk ⊢ <;> omega
    have L := learn_ok (h := h) R hk
    exact inv_next C (s := { k with facts := k.facts ++ learn h k c.not })
      ⟨fun z hz => (List.mem_append.1 hz).elim (R.facts z) (L.1 z), R.regs, R.flags, fun z hz => (List.mem_append.1 hz).elim (R.factsB z) (L.2 z), R.regsB, R.flagsB⟩ G S A l w
  case either pc g c to x y hc =>
    exact ⟨v, k, n + 1, ⟨R.facts, R.regs, fun p q e => (nomatch R.flags p q e), R.factsB, R.regsB, R.flagsB⟩, G, S, A, l, w⟩
  case go pc g f to hc =>
    by_cases ha : arrives h shared lands k to = true
    case neg => simp [way, hc, one, ha] at w
    exact inv_land C R G S A ha

theorem inv_good {v0 s} (I : Inv h parts shared start lands code v0 s) (B : ∀ p ∈ parts, p.base.below shared = true ∧ p.bytes.below shared = true)
    (room : ∀ p ∈ parts, 0 ≤ p.base.at v0 ∧ p.base.at v0 + p.bytes.at v0 < W) :
    ¬ Bad code (parts.map fun p => ⟨p.base.at v0, p.bytes.at v0, p.write⟩) s := by
  obtain ⟨v, k, n, R, G, S, A, l, w⟩ := I
  cases n with
  | zero => cases w
  | succ n =>
  have same : ∀ {u}, Agree shared v0 u → (parts.map fun p => (⟨p.base.at u, p.bytes.at u, p.write⟩ : Region)) = parts.map fun p => ⟨p.base.at v0, p.bytes.at v0, p.write⟩ := by
    intro u a; apply List.map_congr_left; intro p hp; rw [at_agree a (B p hp).1, at_agree a (B p hp).2]
  have room' : ∀ {u}, Agree shared v0 u → ∀ p ∈ parts, 0 ≤ p.base.at u ∧ p.base.at u + p.bytes.at u < W := by
    intro u a p hp; rw [at_agree a (B p hp).1, at_agree a (B p hp).2]; exact room p hp
  simp only [Bad]
  cases hc : code[s.pc]? with
  | none => simp [way, hc] at w
  | some op =>
    cases op <;> try exact id
    case load r e size =>
      simp only [Classical.not_not]
      by_cases hw : size ≤ 8
      case neg => simp [way, hc, one, hw] at w
      by_cases ok : reaches h parts (lin k e).1 (lin k e).2 size false = true
      case neg => simp [way, hc, one, hw, ok] at w
      obtain ⟨u, a, R, c, _, _⟩ := lin_ok e R G
      have a := A.trans a l
      have := reaches_ok R c (room' a) ok; rwa [same a] at this
    case store e size =>
      simp only [Classical.not_not]
      by_cases ok : reaches h parts (lin k e).1 (lin k e).2 size true = true
      case neg => simp [way, hc, one, ok] at w
      obtain ⟨u, a, R, c, _, _⟩ := lin_ok e R G
      have a := A.trans a l
      have := reaches_ok R c (room' a) ok; rwa [same a] at this

/-- Whatever the helper says and whatever stands in memory: accepted code, called as its contract says, never does what it must not. -/
theorem safe {regs : List (Nat × Sum)} {v0 : Val} {g0 : Nat → Int} {s : State}
    (ok : accept h parts shared start lands code regs = true)
    (contract : All v0 start) (args : ∀ p ∈ regs, Cong (p.2.at v0) (g0 p.1)) (words : Words g0)
    (room : ∀ p ∈ parts, 0 ≤ p.base.at v0 ∧ p.base.at v0 + p.bytes.at v0 < W)
    (r : Reach code ⟨0, g0, none⟩ s) : ¬ Bad code (parts.map fun p => ⟨p.base.at v0, p.bytes.at v0, p.write⟩) s := by
  simp only [accept, Bool.and_eq_true, List.all_eq_true] at ok
  obtain ⟨⟨⟨⟨⟨w0, ws⟩, sB⟩, rB⟩, pB⟩, lB⟩ := ok
  have C : Checked h parts shared start lands code := ⟨ws, sB, pB, fun l hl => (lB l hl).1, fun l hl => (lB l hl).2⟩
  have I : Inv h parts shared start lands code v0 s := by
    induction r with
    | start =>
      refine ⟨v0, _, _, landed_ok (l := ⟨0, 0, regs, []⟩) contract (by intro f hf; cases hf) args sB (by simpa using rB) (by intro f hf; cases hf), words, contract, Agree.refl _ _, Nat.le_add_right _ _, w0⟩
    | step _ e ih => exact inv_step C ih e
  exact inv_good I pB room
end main

/-! ## 3. The end

Each landing has a list of numbers that are not negative. On every way from one landing to the next, one of them gets smaller,
and all before it do not get larger. -/
def Falls : List Nat → List Nat → Prop
  | b :: q, a :: r => b < a ∨ b ≤ a ∧ Falls q r
  | _, _ => False
/-- No list is longer than n: a program has finitely many landings. -/
def Next (n : Nat) (m l : List Nat) : Prop := m.length ≤ n ∧ Falls m l
theorem next_ends : ∀ n (l : List Nat), l.length ≤ n → Acc (Next n) l := by
  intro n; induction n with
  | zero => intro l hl; have : l = [] := by simpa using hl
            subst this; exact ⟨_, fun m e => by cases m <;> cases e.2⟩
  | succ n ih =>
    have step : ∀ a, ∀ q : List Nat, q.length ≤ n → Acc (Next (n + 1)) (a :: q) := by
      intro a; induction a using Nat.strongRecOn with
      | ind a small =>
        intro q hq
        have hr := ih q hq
        induction hr with
        | intro q _ iq =>
          exact ⟨_, fun m e => by
            obtain ⟨len, e⟩ := e
            cases m with
            | nil => cases e
            | cons b p =>
              have lp : p.length ≤ n := by simpa using len
              rcases e with e | ⟨e, f⟩
              · exact small b e p lp
              · rcases Nat.lt_or_eq_of_le e with e | e
                · exact small b e p lp
                · subst e; exact iq p ⟨lp, f⟩ lp⟩
    intro l hl
    cases l with
    | nil => exact ⟨_, fun m e => by cases m <;> cases e.2⟩
    | cons a r => exact step a r (by simpa using hl)
/-- So nobody goes from landing to landing for ever, and between two of them there are only as many steps as there is code. -/
theorem no_endless_way (n : Nat) (rank : Nat → List Nat) (short : ∀ i, (rank i).length ≤ n) : ¬ ∀ i, Falls (rank (i + 1)) (rank i) := by
  intro f
  have : ∀ l, Acc (Next n) l → ∀ i, rank i = l → False := by
    intro l a; induction a with
    | intro l _ ih => intro i e; exact ih (rank (i + 1)) ⟨short _, e ▸ f i⟩ (i + 1) rfl
  exact this _ (next_ends n _ (short 0)) 0 rfl

/-! ## 4. Single rules of the real checker

Numbers here are what registers hold, so not negative. -/
/-- `and`, `or`, `exclusive or`, and everything called `Under`. -/
theorem and_rule (x y : Nat) : x &&& y ≤ x ∧ x &&& y ≤ y := ⟨Nat.and_le_left, Nat.and_le_right⟩
theorem or_rule (x y : Nat) : x ≤ x ||| y ∧ y ≤ x ||| y := ⟨Nat.left_le_or, Nat.right_le_or⟩
/-- A choice between two values a fixed distance apart, with b = 1 if the condition holds and 0 if not. -/
theorem pick_rule (c : Prop) [Decidable c] (x y : Int) : (if c then x else y) = y + (x - y) * (if c then 1 else 0) := by split <;> simp <;> omega
/-- Dividing: the quotient is not above what is divided, the rest is below the divisor, and together they give it back. -/
theorem divide_rule (x d : Nat) (h : 1 ≤ d) : x / d ≤ x ∧ x % d ≤ x ∧ x % d + 1 ≤ d ∧ d * (x / d) = x - x % d :=
  ⟨Nat.div_le_self _ _, Nat.mod_le _ _, Nat.mod_lt _ h, by have := Nat.div_add_mod x d; omega⟩
/-- ARM64: adding a number above 0 sets the flags like taking away its negative. Carry: nothing was borrowed. -/
theorem add_flags (x c m : Nat) (h1 : c < m) : m ≤ x + c ↔ m - c ≤ x := by omega
/-- A second comparison made only if the first holds, and otherwise bits b: if the condition does not hold for b, both were made. -/
theorem also_rule (first second bits : Prop) [Decidable first] (h : if first then second else bits) (n : ¬ bits) : first ∧ second := by
  split at h
  · exact ⟨‹_›, h⟩
  · exact absurd h n
/-- The stack pointer rounded down to a multiple of 2^k is at most 2^k - 1 lower. -/
theorem round_rule (s z : Int) (h : 0 < z) : s - (z - 1) ≤ s - s % z ∧ s - s % z ≤ s := by
  have := Int.emod_nonneg s (Int.ne_of_gt h); have := Int.emod_lt_of_pos s h; omega

/-! ## An example, so that nobody can say that nothing is ever accepted

The sum of an array: `for (i = 0; i < n; i++) s = a[i];` with a in register 0 and n in register 1. The helper tries facts one by
one and in pairs. With a wrong comparison the last round reads behind the array, and the same helper cannot explain it. -/
def tries (s : Known) (goal : Sum) : Option Proof :=
  let l := List.range s.facts.length
  let r : List Reason := ⟨1, []⟩ :: (l.flatMap fun i => [1, 4].flatMap fun k => ⟨1, [(i, k)]⟩ :: l.map fun j => ⟨1, [(i, k), (j, 1)]⟩)
  (r.find? fun r => holds s.facts goal r).map fun r => ⟨[], r⟩
def simple : Helper where
  reason := tries
  wrap := fun _ _ _ => some (num 0)
  memory := fun _ _ _ _ => some (0, num 0)
  arrive := fun s to => if to = 1 then (s.regs 2).map ([·]) else some []
/-- Names: 0 is a, 1 is n; at the landing 2 is i. -/
def loop (c : Cond) : List Op :=
  [.set 2 ⟨0, 0, 0, 0, 0⟩ 64, .flags ⟨0, 2, 1, 0, 0⟩ ⟨0, 1, 1, 0, 0⟩ 64, .jump c 6, .load 3 ⟨0, 0, 1, 2, 4⟩ 4, .set 2 ⟨1, 2, 1, 0, 0⟩ 64, .go 1, .ret]
def array : List Part := [⟨name 0, (num 0).plus (name 1) 4, false⟩]
def given : List Sum := [name 0, name 1, (num (2 ^ 61)).plus (name 1) (-1)]
def places : List Landing := [⟨1, 1, [(0, name 0), (1, name 1), (2, name 2)], [name 2, (name 1).plus (name 2) (-1)]⟩, ⟨6, 0, [], []⟩]
example : accept simple array 2 given places (loop .aboveEq) [(0, name 0), (1, name 1)] = true := by decide +kernel
example : accept simple array 2 given places (loop .above) [(0, name 0), (1, name 1)] = false := by decide +kernel
end Canary
