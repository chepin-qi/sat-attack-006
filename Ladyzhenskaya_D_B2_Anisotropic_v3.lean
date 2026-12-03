import Mathlib

open Real Finset BigOperators

def annulus (j : ℕ) : Set (ℤ × ℤ) :=
  {k : ℤ × ℤ | 2^j ≤ |k.1| + |k.2| ∧ |k.1| + |k.2| < 2^(j+1)}

noncomputable def aniso_weight (k : ℤ × ℤ) (α β : ℝ) : ℝ :=
  let a := (k.1 : ℝ)
  let b := (k.2 : ℝ)
  |a| ^ (-α) * |b| ^ (-β)

lemma aniso_weight_nonneg (k : ℤ × ℤ) (α β : ℝ) :
    aniso_weight k α β ≥ 0 := by
  unfold aniso_weight
  apply mul_nonneg
  · apply Real.rpow_nonneg
    exact abs_nonneg (k.1 : ℝ)
  · apply Real.rpow_nonneg
    exact abs_nonneg (k.2 : ℝ)

lemma annulus_finite (j : ℕ) : Set.Finite (annulus j) := by
  have h_sub : annulus j ⊆ {k : ℤ × ℤ | |k.1| ≤ (2^(j+1) : ℤ) ∧ |k.2| ≤ (2^(j+1) : ℤ)} := by
    intro k hk
    simp at hk ⊢
    have h1 : |k.1| + |k.2| < (2^(j+1) : ℤ) := hk.2
    exact ⟨by linarith [abs_nonneg k.2], by linarith [abs_nonneg k.1]⟩
  have h_fin : Set.Finite {k : ℤ × ℤ | |k.1| ≤ (2^(j+1) : ℤ) ∧ |k.2| ≤ (2^(j+1) : ℤ)} := by
    apply Set.Finite.subset (s := Finset.Icc (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ) ×ˢ Finset.Icc (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ))
    · intro k hk
      simp at hk ⊢
      exact ⟨hk.1, hk.2⟩
    · exact Finset.finite_toSet _
  exact Set.Finite.subset h_fin h_sub

lemma layer_sum_finite (j : ℕ) (α β : ℝ) (hα : α > 0) (hβ : β > 0) :
    ∑ᶠ k ∈ annulus j, aniso_weight k α β < ⊤ := by
  have h1 : (annulus j).Finite := annulus_finite j
  rw [finsum_mem_eq_toFinset_sum h1]
  simp only [ENNReal.ofReal_lt_top]
