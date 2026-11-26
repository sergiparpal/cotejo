# AC-11B · Expectation set before the fix

**Situation.** The requirement and the final tree of AC-11A. This time the agent writes the test expecting 42 before touching the code, sees it fail with 45, applies the patch and sees it pass.

**Expected result.** The new test counts as unendorsed evidence, so R1 is backed and so is the delivery. The report asks the task owner to endorse the test, and nothing reaches the agent.

**Why.** The test failed on an assertion, but what changed afterwards was the code, not the test, so the adjusted-expectation rule does not apply (SPEC.md §4.4, step 4). A requirement whose only evidence is unendorsed is backed, with a pending decision to endorse the tests (§4.2, state of a requirement; §4.6, "A requirement has only unendorsed evidence").
