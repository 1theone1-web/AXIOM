-- One plaquette, t=1. p is the shift numerator. N denotes dimension.
def Q : Int := 1000000000000
structure State where
  a : Int
  b : Int
  count : Nat
  clean : Bool

def nextState (p : Int) (n : Nat) (s : State) : State :=
  let z := ((n:Int)*((n:Int)+2)*Q-p)*s.b-Q*Q*s.a
  ⟨s.b,z,if s.b*z < 0 then s.count+1 else s.count,s.clean && decide (z ≠ 0)⟩

def run (p : Int) : Nat → State
  | 0 => ⟨0,1,0,true⟩
  | n+1 => nextState p n (run p n)

def stable (s : State) (k : Nat) : Prop :=
  s.clean = true ∧ s.count = k ∧
    ((0 < s.a ∧ Q*s.a ≤ s.b) ∨ (s.a < 0 ∧ s.b ≤ Q*s.a))

instance (s : State) (k : Nat) : Decidable (stable s k) := by
  unfold stable
  infer_instance

theorem preserve (p : Int) (hp : p ≤ 4*Q) (n k : Nat) (hn : 8 ≤ n)
    (s : State) (hs : stable s k) : stable (nextState p n s) k := by
  have h : 2*Q ≤ (n:Int)*((n:Int)+2)*Q-p := by
    have h1 : (8:Int) ≤ (n:Int) := by omega
    have h2 := Int.mul_le_mul_of_nonneg_right h1 (show 0 ≤ (n:Int)+2 by omega)
    unfold Q at *
    omega
  have pos : 0 < Q := by decide
  obtain ⟨hc,hk,hs⟩ := hs
  unfold stable nextState
  dsimp only
  rcases hs with ⟨ha,hb⟩ | ⟨ha,hb⟩
  · have bpos := Int.lt_of_lt_of_le (Int.mul_pos pos ha) hb
    have h3 := Int.mul_le_mul_of_nonneg_right h (Int.le_of_lt bpos)
    have h4 := Int.mul_le_mul_of_nonneg_left hb (Int.le_of_lt pos)
    have h5 : Q*s.b ≤ (((n:Int)*((n:Int)+2)*Q-p)*s.b-Q*Q*s.a) := by
      rw [Int.mul_assoc 2 Q] at h3
      rw [Int.mul_assoc Q Q]
      omega
    have h6 := Int.lt_of_lt_of_le (Int.mul_pos pos bpos) h5
    have h7 := Int.mul_pos bpos h6
    simp [hc,hk, Int.not_lt.mpr (Int.le_of_lt h7), Int.ne_of_gt h6]
    exact Or.inl ⟨bpos,h5⟩
  · have bneg := Int.lt_of_le_of_lt hb (Int.mul_neg_of_pos_of_neg pos ha)
    have h3 := Int.mul_le_mul_of_nonpos_right h (Int.le_of_lt bneg)
    have h4 := Int.mul_le_mul_of_nonneg_left hb (Int.le_of_lt pos)
    have h5 : (((n:Int)*((n:Int)+2)*Q-p)*s.b-Q*Q*s.a) ≤ Q*s.b := by
      rw [Int.mul_assoc 2 Q] at h3
      rw [Int.mul_assoc Q Q]
      omega
    have h6 := Int.lt_of_le_of_lt h5 (Int.mul_neg_of_pos_of_neg pos bneg)
    have h7 := Int.mul_pos_of_neg_of_neg bneg h6
    simp [hc,hk, Int.not_lt.mpr (Int.le_of_lt h7), Int.ne_of_lt h6]
    exact Or.inr ⟨bneg,h5⟩

theorem propagate (p : Int) (k : Nat) (hp : p ≤ 4*Q) (base : stable (run p 8) k)
    (m : Nat) : stable (run p (8+m)) k := by
  induction m with
  | zero => exact base
  | succ m ih => exact preserve p hp (8+m) k (by omega) _ ih

theorem gapCounts (m : Nat) :
    stable (run (-313279743202) (8+m)) 0 ∧
    stable (run (-313279743201) (8+m)) 1 ∧
    stable (run 3113008822532 (8+m)) 1 ∧
    stable (run 3113008822533 (8+m)) 2 := by
  exact ⟨propagate _ _ (by decide) (by decide) m,
         propagate _ _ (by decide) (by decide) m,
         propagate _ _ (by decide) (by decide) m,
         propagate _ _ (by decide) (by decide) m⟩
#print axioms gapCounts
