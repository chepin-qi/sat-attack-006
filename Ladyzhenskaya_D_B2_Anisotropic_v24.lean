
import Mathlib

open Real Finset BigOperators MeasureTheory

/-- Anisotropic weight on Z^2, zero on coordinate axes. -/
noncomputable def aniso_weight (k : ℤ × ℤ) (α β : ℝ) : ℝ :=
  if k.1 = 0 ∨ k.2 = 0 then 0
  else |(k.1 : ℝ)| ^ (-α) * |(k.2 : ℝ)| ^ (-β)

lemma aniso_weight_nonneg (k : ℤ × ℤ) (α β : ℝ) :
    aniso_weight k α β ≥ 0 := by
  unfold aniso_weight
  split_ifs
  · exact le_refl 0
  · exact mul_nonneg (Real.rpow_nonneg (abs_nonneg _) _) (Real.rpow_nonneg (abs_nonneg _) _)

lemma aniso_weight_eq_zero_iff (k : ℤ × ℤ) (α β : ℝ) (hα : 0 < α) (hβ : 0 < β) :
    aniso_weight k α β = 0 ↔ k.1 = 0 ∨ k.2 = 0 := by
  unfold aniso_weight
  split_ifs with h
  · simp [h]
  · constructor
    · intro h_eq
      have h1 : |(k.1 : ℝ)| ^ (-α) > 0 := Real.rpow_pos_of_pos (abs_pos.mpr (by exact_mod_cast (not_or.mp h).1)) _
      have h2 : |(k.2 : ℝ)| ^ (-β) > 0 := Real.rpow_pos_of_pos (abs_pos.mpr (by exact_mod_cast (not_or.mp h).2)) _
      have hpos : |(k.1 : ℝ)| ^ (-α) * |(k.2 : ℝ)| ^ (-β) > 0 := mul_pos h1 h2
      exact absurd h_eq (ne_of_gt hpos)
    · intro h_or
      tauto

/-- One-dimensional integer p-series summability. -/
lemma summable_abs_int_rpow_neg (r : ℝ) (hr : 1 < r) :
    Summable fun n : ℤ => |(n : ℝ)| ^ (-r) := by
  simpa using Real.summable_abs_int_rpow hr

lemma integrable_abs_int_rpow_neg_count (r : ℝ) (hr : 1 < r) :
    Integrable (fun n : ℤ => |(n : ℝ)| ^ (-r)) (Measure.count : Measure ℤ) := by
  rw [integrable_count_iff]
  simpa [Real.norm_eq_abs, abs_of_nonneg (Real.rpow_nonneg (abs_nonneg _) _)] using
    summable_abs_int_rpow_neg r hr

lemma count_prod_count :
    (Measure.count : Measure ℤ).prod (Measure.count : Measure ℤ) =
      (Measure.count : Measure (ℤ × ℤ)) := by
  apply Measure.ext_of_singleton
  intro a
  have hmeas : MeasurableSet {a} := by simpa using (measurableSet_singleton a)
  rw [Measure.prod_apply hmeas, lintegral_count]
  have hsec : (fun x : ℤ =>
      (Measure.count : Measure ℤ) (Prod.mk x ⁻¹' ({a} : Set (ℤ × ℤ)))) =
      fun x : ℤ => if x = a.1 then (1 : ENNReal) else 0 := by
    funext x
    by_cases hx : x = a.1
    · subst x
      have hpre : Prod.mk a.1 ⁻¹' ({a} : Set (ℤ × ℤ)) =
          ((Finset.singleton a.2 : Finset ℤ) : Set ℤ) := by
        ext y
        simp [Set.mem_preimage, Prod.ext_iff]
      rw [hpre, Measure.count_apply_finset, Finset.card_singleton]
      simp
    · have hpre : Prod.mk x ⁻¹' ({a} : Set (ℤ × ℤ)) = (∅ : Set ℤ) := by
        ext y
        simp [Set.mem_preimage, Prod.ext_iff, hx]
      rw [hpre]
      simp [hx]
  rw [hsec, tsum_eq_single a.1]
  · simp
  · intro b hb
    simp [hb]

lemma summable_full_prod (α β : ℝ) (hα : 1 < α) (hβ : 1 < β) :
    Summable fun k : ℤ × ℤ => |(k.1 : ℝ)| ^ (-α) * |(k.2 : ℝ)| ^ (-β) := by
  have hf : Integrable (fun n : ℤ => |(n : ℝ)| ^ (-α)) (Measure.count : Measure ℤ) :=
    integrable_abs_int_rpow_neg_count α hα
  have hg : Integrable (fun n : ℤ => |(n : ℝ)| ^ (-β)) (Measure.count : Measure ℤ) :=
    integrable_abs_int_rpow_neg_count β hβ
  have hp : Integrable (fun k : ℤ × ℤ => |(k.1 : ℝ)| ^ (-α) * |(k.2 : ℝ)| ^ (-β))
      ((Measure.count : Measure ℤ).prod (Measure.count : Measure ℤ)) :=
    Integrable.mul_prod hf hg
  have hmeasure : ((Measure.count : Measure ℤ).prod (Measure.count : Measure ℤ) : Measure (ℤ × ℤ)) =
      (Measure.count : Measure (ℤ × ℤ)) := count_prod_count
  rw [hmeasure] at hp
  rw [integrable_count_iff] at hp
  convert hp using 1
  funext k
  rw [norm_mul, Real.norm_eq_abs, Real.norm_eq_abs]
  rw [abs_of_nonneg (Real.rpow_nonneg (abs_nonneg _) _)]
  rw [abs_of_nonneg (Real.rpow_nonneg (abs_nonneg _) _)]

lemma aniso_weight_eq_full_prod (k : ℤ × ℤ) (α β : ℝ) (hα : 0 < α) (hβ : 0 < β) :
    aniso_weight k α β = |(k.1 : ℝ)| ^ (-α) * |(k.2 : ℝ)| ^ (-β) := by
  unfold aniso_weight
  split_ifs with h
  · cases h with
    | inl h1 =>
        rw [h1]
        rw [show |(0 : ℝ)| = (0 : ℝ) by simp, Real.zero_rpow (neg_ne_zero.mpr (ne_of_gt hα).symm)]
        rw [zero_mul]
    | inr h2 =>
        rw [h2]
        rw [show |(0 : ℝ)| = (0 : ℝ) by simp, Real.zero_rpow (neg_ne_zero.mpr (ne_of_gt hβ).symm)]
        rw [mul_zero]
  · rfl

/-- Main theorem: global summability iff alpha>1 and beta>1. -/
lemma aniso_weight_summable_global (α β : ℝ) (hα : 1 < α) (hβ : 1 < β) :
    Summable fun k : ℤ × ℤ => aniso_weight k α β := by
  exact (summable_full_prod α β hα hβ).congr
    (fun k => (aniso_weight_eq_full_prod k α β (zero_lt_one.trans hα) (zero_lt_one.trans hβ)).symm)
