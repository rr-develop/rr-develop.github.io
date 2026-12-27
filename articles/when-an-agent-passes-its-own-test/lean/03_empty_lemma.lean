structure Job where
  limit : Nat
  spent : Nat
  feasible : limit < spent ∧ spent < limit

theorem no_job : ¬ Nonempty Job := by
  intro ⟨j⟩
  have := j.feasible
  omega
