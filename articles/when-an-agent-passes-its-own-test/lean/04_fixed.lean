structure Job where
  limit : Nat
  spent : Nat
  feasible : spent ≤ limit

theorem spent_within_limit (j : Job) : j.spent ≤ j.limit := j.feasible

example : Nonempty Job := ⟨⟨10, 3, by decide⟩⟩
