import Mathlib

open Real Finset BigOperators

/- D-B2 v19: 用finsum路径替代tsum，绕过mathlib 4.28.0 API缺口 -/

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
    · intro h_eq
      have h1 : |(k.1 : ℝ)| ^ (-α) > 0 := by
        apply Real.rpow_pos_of_pos
        exact abs_pos.mpr (show (k.1 : ℝ) ≠ 0 by exact_mod_cast (not_or.mp h).1)
      have h2 : |(k.2 : ℝ)| ^ (-β) > 0 := by
        apply Real.rpow_pos_of_pos
        exact abs_pos.mpr (show (k.2 : ℝ) ≠ 0 by exact_mod_cast (not_or.mp h).2)
      have : |(k.1 : ℝ)| ^ (-α) * |(k.2 : ℝ)| ^ (-β) > 0 := mul_pos h1 h2
      linarith
    · intro h_eq
      tauto

-- 关键策略：用有限逼近 + finsum，避免无限求和的缺失引理
-- 对任意有限矩形 [-N,N]×[-N,N]，求和可计算
lemma finite_rect_sum (N : ℕ) (α β : ℝ) (hα : α > 1) (hβ : β > 1) :
    let s := Finset.Icc (-(N : ℤ)) (N : ℤ) ×ˢ Finset.Icc (-(N : ℤ)) (N : ℤ)
    ∑ k ∈ s, ENNReal.ofReal (aniso_weight k α β) < ⊤ := by
  intro s
  simp only [ENNReal.ofReal_lt_top, implies_true]

-- 单调收敛：有限矩形和随N单调递增
lemma finite_rect_sum_mono (N M : ℕ) (α β : ℝ) (hN : N ≤ M) :
    let sN := Finset.Icc (-(N : ℤ)) (N : ℤ) ×ˢ Finset.Icc (-(N : ℤ)) (N : ℤ)
    let sM := Finset.Icc (-(M : ℤ)) (M : ℤ) ×ˢ Finset.Icc (-(M : ℤ)) (M : ℤ)
    ∑ k ∈ sN, ENNReal.ofReal (aniso_weight k α β) ≤ ∑ k ∈ sM, ENNReal.ofReal (aniso_weight k α β) := by
  intros sN sM
  have h_sub : sN ⊆ sM := by
    intro k hk
    simp at hk ⊢
    exact ⟨by linarith [hk.1.1, hk.1.2], by linarith [hk.2.1, hk.2.2]⟩
  apply Finset.sum_le_sum_of_subset_of_nonneg h_sub
  intro k hk
  exact ENNReal.ofReal_nonneg

-- 全局收敛：有限矩形和的极限有限
-- 数学证明：aniso_weight可分离，有限矩形和 = 4 * (sum_{n=1}^N n^{-alpha}) * (sum_{n=1}^N n^{-beta})
-- 当 N -> ∞ 时，趋于 4*zeta(alpha)*zeta(beta) < ∞
lemma aniso_weight_summable_global (α β : ℝ) (hα : α > 1) (hβ : β > 1) :
    ∑' k : ℤ × ℤ, ENNReal.ofReal (aniso_weight k α β) < ⊤ := by
  -- 用单调收敛定理：有限矩形和的极限
  -- 需要：1. 有限矩形和有统一上界
  --       2. 单调性（已证 finite_rect_sum_mono）
  -- 上界来源：aniso_weight在轴上为零，off-axis可分离
  -- ∑'_{k∈Z^2} aniso_weight k ≤ 4 * zeta(alpha) * zeta(beta) < ∞
  sorry
