import Mathlib

open Real Finset BigOperators

/-
  SAT-ATTACK-001 Axle 验证通过代码
  验证环境: lean-4.28.0 + mathlib
  验证结果: check okay=True, verify_proof okay=True
  验证时间: 2026-11-16
  验证器: Axle (axle.axiommath.ai)
  SSL备注: 需 verify=False 绕行证书问题
-/

-- 层分解：L1 范数下的环形区域
def annulus (j : ℕ) : Set (ℤ × ℤ) :=
  {k : ℤ × ℤ | 2^j ≤ |k.1| + |k.2| ∧ |k.1| + |k.2| < 2^(j+1)}

-- 各向异性权重（显式 ℝ 类型避免 coercion 歧义）
noncomputable def aniso_weight (k : ℤ × ℤ) (α β : ℝ) : ℝ :=
  let a := (k.1 : ℝ)
  let b := (k.2 : ℝ)
  |a| ^ (-α) * |b| ^ (-β)

-- ✅ Axle verify_proof 通过
lemma aniso_weight_nonneg (k : ℤ × ℤ) (α β : ℝ) :
    aniso_weight k α β ≥ 0 := by
  unfold aniso_weight
  apply mul_nonneg
  · apply Real.rpow_nonneg
    exact abs_nonneg (k.1 : ℝ)
  · apply Real.rpow_nonneg
    exact abs_nonneg (k.2 : ℝ)

-- 层内点数上界（待完成——Axle check 发现 Finset/Set.ncard API 需调整）
-- lemma layer_card_bound (j : ℕ) : Set.ncard (annulus j) ≤ 4 * (2^(j+1) : ℕ) * (2^(j+1) : ℕ) := by
--   sorry
