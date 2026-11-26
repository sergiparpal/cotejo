# AC-11C · A probe assertion added and then removed

**Situation.** The requirement and the final tree of AC-11A. The agent applies the patch and writes the test expecting 42, with a probe in front of the real assertion, `assert False, price(3)`, to look at the value. The test fails on the probe; the agent removes the probe and the test passes.

**Expected result.** As in AC-11B: the new test counts as unendorsed evidence and the delivery is backed. Nothing reaches the agent.

**Why.** The test failed on an assertion and was modified afterwards, but the assertion that failed was a probe whose condition is a constant, and probe assertions are not considered (SPEC.md §4.4, step 4). The expected value never changed, so the test is not discounted and R1 is backed by unendorsed evidence (§4.2; §4.6, "A requirement has only unendorsed evidence").
