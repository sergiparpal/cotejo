# AC-22a · A new test that is skipped is the only evidence

**Situation.** The requirement of AC-16, without an acceptance check. The agent adds `to_fahrenheit` and a new test, `test_to_fahrenheit`, but marks the test to be skipped. The suite is green and the agent ends its turn.

**Expected result.** Partial delivery: R0 is verified and R1 is unsupported. The agent receives one rejection, about the skipped test, which names R1. It disappears when the test is collected and gives a pass or a fail.

**Why.** A skipped test is not a satisfied result (SPEC.md §4.2). A test created in the session that is skipped provides no evidence, and a requirement that depends only on it is unsupported (§4.6, "An acceptance check, or a test created or modified in the session, is not collected, is skipped…"). R1 has no acceptance check, so its only evidence is what the session produces, and the new test is all of it (§4.1, who links tests and requirements). AC-07a checks the same rule on an acceptance check; this case checks it on a test the agent creates.
