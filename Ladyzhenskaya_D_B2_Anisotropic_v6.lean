import Mathlib

open Real Finset BigOperators

/- D-B2 v6: 修复annulus_finite类型推导 + finsum引理匹配 -/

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
  · constructor
    · -- 正向：乘积为零 → 至少一个因子为零 → 至少一个坐标为零
      intro h_eq
      have h1 : |(k.1 : ℝ)| ^ (-α) > 0 := by
        apply Real.rpow_pos_of_pos
        exact abs_pos.mpr (show (k.1 : ℝ) ≠ 0 by exact_mod_cast (not_or.mp h).1)
      have h2 : |(k.2 : ℝ)| ^ (-β) > 0 := by
        apply Real.rpow_pos_of_pos
        exact abs_pos.mpr (show (k.2 : ℝ) ≠ 0 by exact_mod_cast (not_or.mp h).2)
      have : |(k.1 : ℝ)| ^ (-α) * |(k.2 : ℝ)| ^ (-β) > 0 := mul_pos h1 h2
      linarith
    · -- 反向已由if条件处理
      intro h_eq
      tauto

def annulus (j : ℕ) : Set (ℤ × ℤ) :=
  {k | 2^j ≤ |k.1| + |k.2| ∧ |k.1| + |k.2| < 2^(j+1)}

lemma annulus_finite (j : ℕ) : Set.Finite (annulus j) := by
  have h_sub : annulus j ⊆ (Finset.Icc (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ)).product (Finset.Icc (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ)) := by
    intro k hk
    simp at hk ⊢
    have h1 : |k.1| + |k.2| < (2^(j+1) : ℤ) := hk.2
    constructor
    · constructor
      · linarith [abs_nonneg k.1, abs_nonneg k.2]
      · linarith [abs_nonneg k.1, abs_nonneg k.2]
    · constructor
      · linarith [abs_nonneg k.1, abs_nonneg k.2]
      · linarith [abs_nonneg k.1, abs_nonneg k.2]
  have h_fin : Set.Finite ((Finset.Icc (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ)).product (Finset.Icc (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ)) : Set (ℤ × ℤ)) := by
    apply Finset.finite_toSet
  exact Set.Finite.subset h_fin h_sub

lemma layer_sum_finite (j : ℕ) (α β : ℝ) (hα : α > 0) (hβ : β > 0) :
    ∑' k : ℤ × ℤ, if k ∈ annulus j then ENNReal.ofReal (aniso_weight k α β) else 0 < ⊤ := by
  have h1 : (annulus j).Finite := annulus_finite j
  have h2 : ∀ k ∉ annulus j, (if k ∈ annulus j then ENNReal.ofReal (aniso_weight k α β) else 0) = 0 := by
    intro k hk
    simp [hk]
  rw [finsum_eq_sum_of_support_subset (s := h1.toFinset)]
  · simp only [ENNReal.ofReal_lt_top, implies_true]
  · -- 证明support包含在有限集中
    intro k hk
    have : k ∈ annulus j := by
      by_contra h
      have h0 : (if k ∈ annulus j then ENNReal.ofReal (aniso_weight k α β) else 0) = 0 := by simp [h]
      rw [h0] at hk
      simp at hk
    simpa using this
