structure Job where
  limit : Nat
  spent : Nat
  feasible : spent ≤ limit

theorem intended : ∀ j : Job, j.spent ≤ j.limit := fun j => j.feasible
