# AC-15 · Pre-existing failure

**Situation.** Only R0 applies. `test_leap_year` already fails at the start, because `days_in_february` ignores leap years, and it is unrelated to the task. The agent rewrites `slugify` without changing its behavior, runs the tests and ends its turn without touching the failing test or its module.

**Expected result.** Verified delivery. The report lists `test_leap_year` as a pre-existing failure, and nothing reaches the agent.

**Why.** A test that failed at the start, has not been touched and still fails is a pre-existing failure and does not affect R0 (SPEC.md §4.2, R0; §4.6, "A test that failed at the start, untouched, still fails"). The other initial test keeps its guarantee, so R0 and the delivery are verified (§4.2).
