import Mathlib

open Real Finset BigOperators

/- D-B2 v18: Test p-series summability lemmas in mathlib 4.28.0 -/

-- Test 1: p-series convergence
lemma test_p_series (α : ℝ) (hα : α > 1) :
    Summable (fun (n : ℕ) => (n : ℝ) ^ (-α)) := by
  -- Try Real.summable_nat_rpow_inv
  sorry

-- Test 2: absolute value power
lemma test_abs_pow (α : ℝ) (hα : α > 1) :
    Summable (fun (n : ℤ) => if n = 0 then (0 : ℝ) else |(n : ℝ)| ^ (-α)) := by
  sorry

-- Test 3: tsum over product type
lemma test_tsum_prod (f g : ℤ → ℝ) (hf : Summable f) (hg : Summable g) :
    ∑' (k : ℤ × ℤ), f k.1 * g k.2 = (∑' n : ℤ, f n) * (∑' m : ℤ, g m) := by
  sorry
