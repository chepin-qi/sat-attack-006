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
  let s := Finset.Icc (-((2 : ℤ) ^ (j + 1))) ((2 : ℤ) ^ (j + 1))
  let t := Finset.Icc (-((2 : ℤ) ^ (j + 1))) ((2 : ℤ) ^ (j + 1))
  have h_sub : annulus j ⊆ ↑(s ×ˢ t) := by
    intro k hk
    have hk1 : k.1 ∈ s := by
      rw [Finset.mem_Icc]
      simp [annulus] at hk
      have h1 : |k.1| + |k.2| < (2 ^ (j + 1) : ℤ) := hk.2
      have h_abs : |k.1| ≤ (2 ^ (j + 1) : ℤ) := by linarith [abs_nonneg k.2]
      constructor <;> cases' abs_cases k.1 with h h <;> linarith
    have hk2 : k.2 ∈ t := by
      rw [Finset.mem_Icc]
      simp [annulus] at hk
      have h1 : |k.1| + |k.2| < (2 ^ (j + 1) : ℤ) := hk.2
      have h_abs : |k.2| ≤ (2 ^ (j + 1) : ℤ) := by linarith [abs_nonneg k.1]
      constructor <;> cases' abs_cases k.2 with h h <;> linarith
    have : k ∈ ↑(s ×ˢ t) := by
      change k ∈ s ×ˢ t
      rw [Finset.mem_product]
      exact ⟨hk1, hk2⟩
    exact this
  apply Set.Finite.subset _ h_sub
  exact Finset.finite_toSet (s ×ˢ t)
