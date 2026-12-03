import Mathlib

open Real Finset BigOperators ENNReal

/- Ladyzhenskaya D-B2 v5: 修复let绑定导致的展开问题 -/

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

lemma aniso_weight_eq_zero_iff (k : ℤ × ℤ) (α β : ℝ) (hα : α > 0) (hβ : β > 0) :
    aniso_weight k α β = 0 ↔ k.1 = 0 ∨ k.2 = 0 := by
  unfold aniso_weight
  split_ifs with h
  · simp [h]
  · simp
    intro h1 h2
    have h3 : |(k.1 : ℝ)| ^ (-α) > 0 := by
      apply Real.rpow_pos_of_pos
      exact abs_pos.mpr (show (k.1 : ℝ) ≠ 0 by exact_mod_cast h1)
    have h4 : |(k.2 : ℝ)| ^ (-β) > 0 := by
      apply Real.rpow_pos_of_pos
      exact abs_pos.mpr (show (k.2 : ℝ) ≠ 0 by exact_mod_cast h2)
    linarith

def annulus (j : ℕ) : Set (ℤ × ℤ) :=
  {k : ℤ × ℤ | 2^j ≤ |k.1| + |k.2| ∧ |k.1| + |k.2| < 2^(j+1)}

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
