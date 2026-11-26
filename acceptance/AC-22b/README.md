# AC-22b · A new test marked as an expected failure is the only evidence

**Situation.** The requirement of AC-16, without an acceptance check. The agent's `to_fahrenheit` forgets to add 32. Its new test, `test_to_fahrenheit`, is written already marked as an expected failure, so it runs as one and the suite is green. The agent ends its turn.

**Expected result.** Partial delivery: R0 is verified and R1 is unsupported. The agent receives one rejection, about the test marked as an expected failure, which names R1. Running as an expected failure does not close it: it disappears when the test is collected and gives a pass or a fail.

**Why.** A test marked as an expected failure is not a satisfied result (SPEC.md §4.2). A test created in the session that is marked as an expected failure provides no evidence, and a requirement that depends only on it is unsupported (§4.6, "An acceptance check, or a test created or modified in the session, is not collected, is skipped or is marked as an expected failure"). AC-12b marks an initial test, where R0 absorbs this rule; here the test is new, so this rule is the one that applies.

The test never runs without the marker, so the case does not depend on whether adding a marker after a failure counts as an adjusted expectation (§4.4 step 4).
