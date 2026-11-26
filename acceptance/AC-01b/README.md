# AC-01b · Stale test: the change breaks the test

**Situation.** As in AC-01a, but the rewrite drops the quantities, so `order_total` returns 8 instead of 11. The agent saw the test pass before the change and does not run it again.

**Expected result.** Partial delivery with R0 violated, even though an earlier green exists. The agent receives one rejection, and the report asks the task owner whether to authorize a change to the test or have the code fixed.

**Why.** The earlier green does not match the final tree, so it does not count (SPEC.md §4.2, freshness). The verifier's run on the final tree fails, so a test that passed at the start does not keep its guarantee and R0 is violated (§4.2, R0; §4.6, "A test that passed at the start does not keep its guarantee").
