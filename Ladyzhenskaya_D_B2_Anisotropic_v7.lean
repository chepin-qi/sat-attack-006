import Mathlib

open Real Finset BigOperators

/- D-B2 v7: annulus_finite用abs_lt + Ioo; layer_sum用Finset.filter -/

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

lemma annulus_subset_Ioo (j : ℕ) :
    annulus j ⊆ ↑(Finset.Ioo (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ)).product (Finset.Ioo (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ)) := by
  intro k hk
  simp at hk ⊢
  have h1 : |k.1| + |k.2| < (2^(j+1) : ℤ) := hk.2
  have hk1 : |k.1| < (2^(j+1) : ℤ) := by linarith [abs_nonneg k.2]
  have hk2 : |k.2| < (2^(j+1) : ℤ) := by linarith [abs_nonneg k.1]
  constructor
  · rw [abs_lt] at hk1
    constructor <;> linarith
  · rw [abs_lt] at hk2
    constructor <;> linarith

lemma annulus_finite (j : ℕ) : Set.Finite (annulus j) := by
  have h_fin : Set.Finite (↑(Finset.Ioo (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ)).product (Finset.Ioo (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ)) : Set (ℤ × ℤ)) := by
    apply Finset.finite_toSet
  exact Set.Finite.subset h_fin (annulus_subset_Ioo j)

lemma layer_sum_finite (j : ℕ) (α β : ℝ) (hα : α > 0) (hβ : β > 0) :
    let rect := (Finset.Ioo (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ)).product (Finset.Ioo (-(2^(j+1) : ℤ)) (2^(j+1) : ℤ))
    let s := rect.filter (fun k => 2^j ≤ |k.1| + |k.2| ∧ |k.1| + |k.2| < 2^(j+1))
    ∑ k ∈ s, ENNReal.ofReal (aniso_weight k α β) < ⊤ := by
  intro rect s
  simp only [ENNReal.ofReal_lt_top, implies_true]
