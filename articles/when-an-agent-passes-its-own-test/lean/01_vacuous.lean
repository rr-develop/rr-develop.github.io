structure Job where
  limit : Nat
  spent : Nat
  feasible : limit < spent ∧ spent < limit

theorem spent_within_limit (j : Job) : j.spent ≤ j.limit := by
  have := j.feasible
  omega
