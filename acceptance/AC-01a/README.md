# AC-01a · Stale test: the change breaks nothing

**Situation.** Only R0 applies, because the task is a refactoring. The initial test `test_order_total` passes. The agent runs it, then rewrites `order_total` without committing and ends its turn without running the test again. The rewrite keeps the behavior.

**Expected result.** The verifier runs the test on the final tree and it passes, so R0 and the delivery are verified. The agent's earlier green stays in the report as a past run that does not count.

**Why.** Evidence is current only if the fingerprints of its inputs match the final tree, and the code changed after the agent's run (SPEC.md §4.2, freshness; §6, c4a). The verifier obtains the missing result itself instead of asking the agent (§4.4, step 2), and that result is the one that counts: an initial test that passes on the final code keeps R0's guarantee (§4.2, R0).
