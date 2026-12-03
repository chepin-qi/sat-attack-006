import Mathlib

open Real Finset BigOperators

/- D-B2 v17: Anisotropic Weight Global Convergence — CORRECTED

   MATHEMATICAL CORRECTION (v17):
   The summation over Z^2 of aniso_weight is a PRODUCT of two 1D sums:
   ∑_{k∈Z^2} aniso_weight k = (∑_{m≠0} |m|^(-α)) · (∑_{n≠0} |n|^(-β))
                            = 4 · ζ(α) · ζ(β)

   This converges IFF α > 1 AND β > 1 (p-series criterion).
   The previous condition α+β > 2 was INSUFFICIENT.
   Counterexample: α=1.5, β=0.6 gives α+β=2.1>2 but β<1 so ζ(β) diverges.
-/

noncomputable def aniso_weight (k : ℤ × ℤ) (α β : ℝ) : ℝ :=
  if k.1 = 0 ∨ k.2 = 0 then 0
  else |(k.1 : ℝ)| ^ (-α) * |(k.2 : ℝ)| ^ (-β)

-- Basic properties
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

-- Separation lemma: aniso_weight factors over axes when both are non-zero
lemma aniso_weight_sep (k : ℤ × ℤ) (α β : ℝ) (h1 : k.1 ≠ 0) (h2 : k.2 ≠ 0) :
    aniso_weight k α β = |(k.1 : ℝ)| ^ (-α) * |(k.2 : ℝ)| ^ (-β) := by
  unfold aniso_weight
  simp [h1, h2]

-- 1D summability: ∑_{n≠0} |n|^(-α) converges when α > 1
lemma summable_abs_pow_neg (α : ℝ) (hα : α > 1) :
    Summable (fun (n : ℤ) => if n = 0 then (0 : ℝ) else |(n : ℝ)| ^ (-α)) := by
  -- Decompose into positive and negative parts
  -- ∑_{n≠0} |n|^(-α) = 2 · ∑_{n=1}^∞ n^(-α)
  -- The latter is the p-series with p = α > 1, which converges
  sorry

-- Global convergence theorem — CORRECTED condition
lemma aniso_weight_summable_global (α β : ℝ) (hα : α > 1) (hβ : β > 1) :
    ∑' k : ℤ × ℤ, ENNReal.ofReal (aniso_weight k α β) < ⊤ := by
  -- Key insight: aniso_weight is zero on axes, and separable off axes
  -- ∑'_{k∈Z^2} aniso_weight k = ∑'_{m≠0} |m|^(-α) · ∑'_{n≠0} |n|^(-β)
  --                           = 4 · ζ(α) · ζ(β)  < ∞
  -- because both 1D p-series converge (α > 1, β > 1)
  sorry
