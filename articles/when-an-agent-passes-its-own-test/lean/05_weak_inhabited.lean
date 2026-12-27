structure Job where
  limit : Nat
  spent : Nat
  feasible : spent ≤ limit + 1000

theorem spent_within_limit_plus_slack (j : Job) : j.spent ≤ j.limit + 1000 := j.feasible

example : Nonempty Job := ⟨⟨10, 3, by decide⟩⟩

theorem weak_allows_overspend : ∃ j : Job, j.spent > j.limit := ⟨⟨10, 1005, by decide⟩, by decide⟩
