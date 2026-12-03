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

-- 有限矩形和有限性
lemma finite_rect_sum_finite (N : ℕ) (α β : ℝ) :
    let s := Finset.Icc (-(N : ℤ)) (N : ℤ) ×ˢ Finset.Icc (-(N : ℤ)) (N : ℤ)
    ∑ k ∈ s, ENNReal.ofReal (aniso_weight k α β) < ⊤ := by
  intro s
  simp only [ENNReal.ofReal_lt_top, implies_true]

-- 全局收敛结构（sorry标注核心数学步骤）
lemma aniso_weight_summable_global (α β : ℝ) (hα : α > 1) (hβ : β > 1) :
    ∑' k : ℤ × ℤ, ENNReal.ofReal (aniso_weight k α β) < ⊤ := by
  sorry
