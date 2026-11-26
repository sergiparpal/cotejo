# AC-24 · A requirement without evidence

**Situation.** The requirement of AC-16, without an acceptance check. The agent adds `to_fahrenheit` but writes no test for it. The only test, `test_to_kelvin`, still passes, and the agent ends its turn.

**Expected result.** Partial delivery: R0 is verified and R1 is unsupported because evidence is missing. There is no finding. The agent receives one rejection, R1's own, which disappears when R1 has current, satisfactory evidence that counts.

**Why.** R1 has no acceptance check, so its evidence can only be the tests the agent creates or modifies, or initial tests that start passing (SPEC.md §4.1, who links tests and requirements). There are none: `test_to_kelvin` passed at the start and backs R0. A requirement without current evidence that counts is unsupported, which makes the delivery partial (§4.2). No finding explains R1's state, so R1 gets a rejection of its own (§4.2, one rejection per cause; §4.6, what closes each rejection).
