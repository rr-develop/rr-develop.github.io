theorem two_jobs (j k : Job) : j.spent + k.spent ≤ j.limit + k.limit := by
  have h1 := spent_le_limit j
  have h2 := spent_le_limit k
  omega
