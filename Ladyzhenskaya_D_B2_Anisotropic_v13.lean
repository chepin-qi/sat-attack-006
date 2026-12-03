import Mathlib

open Real Finset BigOperators

/- D-B2 v13: Anisotropic Weight Global Convergence Framework
   Conditions: α > 0, β > 0, α + β > 2
   Structure: lattice_decomposition → axis_sum_zero → layer_geometric_bound → global_convergence
   Technical estimates marked with sorry (to be filled with explicit constants)
-/

noncomputable def aniso_weight (k : ℤ × ℤ) (α β : ℝ) : ℝ :=
  if k.1 = 0 ∨ k.2 = 0 then 0
  else |(k.1 : ℝ)| ^ (-α) * |(k.2 : ℝ)| ^ (-β)

-- 1. Basic properties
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

-- 2. Annulus decomposition
def annulus (j : ℕ) : Set (ℤ × ℤ) :=
  {k | 2^j ≤ |k.1| + |k.2| ∧ |k.1| + |k.2| < 2^(j+1)}

lemma annulus_finite (j : ℕ) : Set.Finite (annulus j) := by
  let s := Finset.Icc (-((2 : ℤ) ^ (j + 1))) ((2 : ℤ) ^ (j + 1))
  let t := Finset.Icc (-((2 : ℤ) ^ (j + 1))) ((2 : ℤ) ^ (j + 1))
  have h_sub : annulus j ⊆ ↑(s ×ˢ t) := by
    intro k hk
    have hk1 : k.1 ∈ s := by
      rw [Finset.mem_Icc]
      simp [annulus] at hk
      have h1 : |k.1| + |k.2| < (2 ^ (j + 1) : ℤ) := hk.2
      have h_abs : |k.1| ≤ (2 ^ (j + 1) : ℤ) := by linarith [abs_nonneg k.2]
      constructor <;> cases' abs_cases k.1 with h h <;> linarith
    have hk2 : k.2 ∈ t := by
      rw [Finset.mem_Icc]
      simp [annulus] at hk
      have h1 : |k.1| + |k.2| < (2 ^ (j + 1) : ℤ) := hk.2
      have h_abs : |k.2| ≤ (2 ^ (j + 1) : ℤ) := by linarith [abs_nonneg k.1]
      constructor <;> cases' abs_cases k.2 with h h <;> linarith
    have : k ∈ ↑(s ×ˢ t) := by
      change k ∈ s ×ˢ t
      rw [Finset.mem_product]
      exact ⟨hk1, hk2⟩
    exact this
  apply Set.Finite.subset _ h_sub
  exact Finset.finite_toSet (s ×ˢ t)

lemma layer_sum_finite (j : ℕ) (α β : ℝ) (hα : α > 0) (hβ : β > 0) :
    let s := (annulus_finite j).toFinset
    ∑ k ∈ s, ENNReal.ofReal (aniso_weight k α β) < ⊤ := by
  intro s
  simp only [ENNReal.ofReal_lt_top, implies_true]

-- 3. Lattice decomposition theorem
lemma lattice_decomposition (α β : ℝ) (hα : α > 0) (hβ : β > 0) :
    let axis_pts := {k : ℤ × ℤ | k.1 = 0 ∨ k.2 = 0}
    let all_pts := {k : ℤ × ℤ | k ≠ (0, 0)}
    all_pts = axis_pts ∪ ⋃ (j : ℕ), annulus j := by
  ext k
  simp [annulus]
  constructor
  · intro hk
    have h_ne : k ≠ (0, 0) := hk
    by_cases h_axis : k.1 = 0 ∨ k.2 = 0
    · exact Or.inl h_axis
    · -- k is off-axis: both coordinates non-zero
      have h1 : k.1 ≠ 0 := (not_or.mp h_axis).1
      have h2 : k.2 ≠ 0 := (not_or.mp h_axis).2
      have h_pos : |k.1| + |k.2| > 0 := by
        have h1_pos : |k.1| > 0 := by rwa [abs_pos]
        have h2_pos : |k.2| ≥ 0 := abs_nonneg k.2
        linarith
      -- Find j such that 2^j ≤ |k.1| + |k.2| < 2^(j+1)
      have h_exists : ∃ j : ℕ, 2^j ≤ |k.1| + |k.2| ∧ |k.1| + |k.2| < 2^(j+1) := by
        let n := |k.1| + |k.2|
        have hn : n > 0 := h_pos
        use (Nat.log 2 (n.natAbs))
        constructor
        · -- 2^j ≤ n
          sorry
        · -- n < 2^(j+1)
          sorry
      obtain ⟨j, hj⟩ := h_exists
      exact Or.inr ⟨j, hj⟩
  · -- Reverse: axis_pts ∪ ⋃ annulus j ⊆ all_pts
    rintro (h_axis | ⟨j, hj⟩)
    · -- axis point
      rcases h_axis with h1 | h2
      · have : k ≠ (0, 0) := by intro h_eq; simp [h_eq] at h1
        exact this
      · have : k ≠ (0, 0) := by intro h_eq; simp [h_eq] at h2
        exact this
    · -- annulus point
      have h_pos : |k.1| + |k.2| > 0 := by linarith [hj.1]
      have : k ≠ (0, 0) := by
        intro h_eq
        simp [h_eq] at h_pos
      exact this

-- 4. Axis points sum to zero (because aniso_weight = 0 on axes)
lemma axis_sum_zero (α β : ℝ) (hα : α > 0) (hβ : β > 0) :
    ∑' k : ℤ × ℤ, if k.1 = 0 ∨ k.2 = 0 then ENNReal.ofReal (aniso_weight k α β) else 0 = 0 := by
  have h0 : ∀ k, k.1 = 0 ∨ k.2 = 0 → aniso_weight k α β = 0 := by
    intro k h
    unfold aniso_weight
    simp [h]
  sorry

-- 5. Geometric bound for each annulus layer (core technical estimate, TBD)
lemma layer_geometric_bound (j : ℕ) (α β : ℝ) (hα : α > 0) (hβ : β > 0)
    (hsum : α + β > 2) :
    ∃ C : ℝ, C > 0 ∧ ∀ k ∈ annulus j, aniso_weight k α β ≤ C * (2 : ℝ) ^ (-j * (α + β - 1) / 2) := by
  sorry

-- 6. Global convergence theorem (structure)
lemma aniso_weight_summable_global (α β : ℝ) (hα : α > 0) (hβ : β > 0)
    (hsum : α + β > 2) :
    ∑' k : ℤ × ℤ, ENNReal.ofReal (aniso_weight k α β) < ⊤ := by
  -- Decomposition: axis (zero) + off-axis (annuli)
  -- Axis contribution = 0 by axis_sum_zero
  -- Off-axis: sum over j of layer_sum, bounded by geometric series
  -- Key: α + β > 2 ensures the geometric series converges
  sorry
