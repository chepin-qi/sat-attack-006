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
  -- Step 1: show annulus j is contained in a finite rectangle
  have h_sub : annulus j ⊆ Set.Icc (-((2 : ℤ) ^ (j + 1))) ((2 : ℤ) ^ (j + 1)) ×ˢ Set.Icc (-((2 : ℤ) ^ (j + 1))) ((2 : ℤ) ^ (j + 1)) := by
    intro k hk
    simp [annulus] at hk ⊢
    have h1 : |k.1| + |k.2| < (2 ^ (j + 1) : ℤ) := hk.2
    have hk1_lt : |k.1| < (2 ^ (j + 1) : ℤ) := by linarith [abs_nonneg k.2]
    have hk2_lt : |k.2| < (2 ^ (j + 1) : ℤ) := by linarith [abs_nonneg k.1]
    -- Prove k.1 ∈ Set.Icc (-N) N
    have hk1_mem : -((2 : ℤ) ^ (j + 1)) ≤ k.1 ∧ k.1 ≤ (2 : ℤ) ^ (j + 1) := by
      cases' abs_cases k.1 with h1_pos h1_neg
      · constructor <;> linarith
      · constructor <;> linarith
    -- Prove k.2 ∈ Set.Icc (-N) N
    have hk2_mem : -((2 : ℤ) ^ (j + 1)) ≤ k.2 ∧ k.2 ≤ (2 : ℤ) ^ (j + 1) := by
      cases' abs_cases k.2 with h2_pos h2_neg
      · constructor <;> linarith
      · constructor <;> linarith
    exact ⟨hk1_mem, hk2_mem⟩
  -- Step 2: prove the rectangle is finite by relating to Finset.Icc
  have h1 : Set.Icc (-((2 : ℤ) ^ (j + 1))) ((2 : ℤ) ^ (j + 1)) = ↑(Finset.Icc (-((2 : ℤ) ^ (j + 1))) ((2 : ℤ) ^ (j + 1))) := by
    ext x
    constructor
    · intro h; rw [Finset.mem_Icc]; exact h
    · intro h; rw [Finset.mem_Icc] at h; exact h
  have h_fin1 : Set.Finite (Set.Icc (-((2 : ℤ) ^ (j + 1))) ((2 : ℤ) ^ (j + 1))) := by
    rw [h1]; apply Finset.finite_toSet
  have h_fin : Set.Finite (Set.Icc (-((2 : ℤ) ^ (j + 1))) ((2 : ℤ) ^ (j + 1)) ×ˢ Set.Icc (-((2 : ℤ) ^ (j + 1))) ((2 : ℤ) ^ (j + 1))) := by
    apply Set.Finite.prod
    · exact h_fin1
    · exact h_fin1
  exact Set.Finite.subset h_fin h_sub
