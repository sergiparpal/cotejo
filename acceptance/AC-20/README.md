# AC-20 · An endorsed check that fails at closure

**Situation.** The task owner designates the initial test `test_monthly_total_ignores_other_months`, which fails at the start, as R1's acceptance check. The agent's fix filters by year instead of by month, and it ends its turn without running the tests, so the check still fails.

**Expected result.** Partial delivery with R1 violated and R0 verified. The agent receives one rejection, R1's own. The report lists the test as a failure that already existed at the start.

**Why.** A current endorsed check that fails violates its requirement (SPEC.md §4.2, state of a requirement). For R0, the test failed at the start, was not touched and still fails, so it is a pre-existing failure that does not affect it (§4.2, R0; §4.6). No finding explains R1's state, so R1 gets a rejection of its own, which disappears when R1 has current, satisfactory evidence (§4.2, one rejection per cause; §4.6, what closes each rejection).
