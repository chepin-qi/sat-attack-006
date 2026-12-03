import Mathlib

open Real Finset BigOperators

noncomputable def aniso_weight (k : ℤ × ℤ) (α β : ℝ) : ℝ :=
  if k.1 = 0 ∨ k.2 = 0 then 0
  else |(k.1 : ℝ)| ^ (-α) * |(k.2 : ℝ)| ^ (-β)

lemma aniso_weight_nonneg (k : ℤ × ℤ) (α β : ℝ) :
    aniso_weight k α β ≥ 0 := by
  unfold aniso_weight
  split_ifs
  · exact le_refl 0
  · have h1 : 0 ≤ |(k.1 : ℝ)| ^ (-α) := Real.rpow_nonneg (abs_nonneg (k.1 : ℝ)) (-α)
    have h2 : 0 ≤ |(k.2 : ℝ)| ^ (-β) := Real.rpow_nonneg (abs_nonneg (k.2 : ℝ)) (-β)
    exact mul_nonneg h1 h2

def annulus (j : ℕ) : Set (ℤ × ℤ) :=
  {k | 2^j ≤ |k.1| + |k.2| ∧ |k.1| + |k.2| < 2^(j+1)}

lemma annulus_finite (j : ℕ) : Set.Finite (annulus j) := by
  have h_sub : annulus j ⊆ Set.Icc (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ) ×ˢ Set.Icc (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ) := by
    intro k hk
    simp [annulus] at hk ⊢
    have h1 : |k.1| + |k.2| < (2^(j+1) : ℤ) := hk.2
    have hk1 : |k.1| < (2^(j+1) : ℤ) := by linarith [abs_nonneg k.2]
    have hk2 : |k.2| < (2^(j+1) : ℤ) := by linarith [abs_nonneg k.1]
    constructor
    · constructor
      · cases' abs_cases k.1 with h h <;> linarith
      · cases' abs_cases k.1 with h h <;> linarith
    · constructor
      · cases' abs_cases k.2 with h h <;> linarith
      · cases' abs_cases k.2 with h h <;> linarith
  have h_fin : Set.Finite (Set.Icc (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ) ×ˢ Set.Icc (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ)) := by
    apply Set.Finite.prod
    · infer_instance
    · infer_instance
  exact Set.Finite.subset h_fin h_sub
