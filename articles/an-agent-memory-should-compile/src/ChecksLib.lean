structure Job where
  limit : Nat
  spent : Nat
  feasible : spent ≤ limit

theorem spent_le_limit (j : Job) : j.spent ≤ j.limit := j.feasible
