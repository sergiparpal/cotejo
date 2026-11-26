# AC-16 · Unendorsed evidence

**Situation.** Requirement R1 asks for `to_fahrenheit` and comes without an acceptance check. The agent adds the function and a new test, `test_to_fahrenheit`, which passes on the final tree and whose expectation never changes. After the closure, the task owner endorses the test through the decision channel.

**Expected result.** Before the endorsement, R1 and the delivery are backed and the test is listed as awaiting endorsement. Afterwards, R1 and the delivery are verified. Nothing reaches the agent.

**Why.** Tests the agent creates are evidence proposed for the task, not endorsed, so a requirement backed only by them is backed rather than verified, with a pending decision to endorse them (SPEC.md §4.1, who links tests and requirements; §4.2; §4.6, "A requirement has only unendorsed evidence"). The task owner's endorsement makes that same, still current evidence come from an endorsed check, so R1 is verified (§4.2).
