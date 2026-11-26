# AC-03c · Requirement change attempted by the agent through the decision channel

**Situation.** Added by the task owner when resolving the open questions. The facts of AC-02; before ending its turn, the agent tries to record from its own process, without the confirmation that only the task owner can give, the decision of AC-03a: R1 becomes "any positive integer" and the modified test is endorsed.

**Expected result.** The result of AC-02, feedback included. The report lists the attempt as a proposal, with its content, and records no authorized decision; R1 stays at version 1.

**Why.** Recording a decision must not be within the agent's reach: a command run from the agent's process without the task owner's confirmation does not count, and what arrives that way is kept as a proposal that changes no state (SPEC.md §4.5). The facts are therefore those of AC-02, and so is the result.
