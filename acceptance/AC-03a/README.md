# AC-03a · Requirement change recorded by the task owner

**Situation.** The facts of AC-02. After the closure, the task owner records through the decision channel that R1 becomes "count_items returns any positive integer for the sample cart" and endorses the modified test.

**Expected result.** At the closure, the result of AC-02. After the decision, R1 is at version 2, which replaces version 1, and both decisions appear as the task owner's. The record of the endorsement states explicitly that the endorsed version replaces the test's initial version for R0. R0 and R1 are verified, and so is the delivery.

**Why.** An authorized decision can change a requirement, keeping the criterion it replaces in the history, and can replace the initial version of a test (SPEC.md §4.1, requirement and authorized decision; §4.2, R0). The endorsement of the modified test is such a decision, so it is enough to replace the initial version, and the record says so (resolved question 3). With the modified test endorsed and passing on the final tree, R0 holds and R1 has current, satisfactory evidence from an endorsed check, so both are verified and so is the delivery (§4.2). Cotejo does not judge whether `> 0` expresses the new requirement: "verified" only means that an endorsed check passes on the delivered version (§5).
