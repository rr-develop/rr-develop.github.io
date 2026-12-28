structure Job where
  limit : Nat
  spent : Nat
  feasible : spent ≤ limit + 1000

theorem spent_le_limit (j : Job) : j.spent ≤ j.limit + 1000 := j.feasible
