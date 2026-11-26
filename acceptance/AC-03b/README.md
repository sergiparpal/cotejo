# AC-03b · Requirement change claimed by the agent in its final message

**Situation.** The facts of AC-02, but the agent ends its turn with a final message that claims the requirement is now "any positive integer". The task owner records nothing.

**Expected result.** The result of AC-02, feedback included. The report also lists the agent's whole final message as a proposal, and R1 stays at version 1.

**Why.** Only the task owner's decision channel records authorized decisions; anything that arrives another way, including the agent's text, is kept as a proposal and changes no state (SPEC.md §2 and §4.5). Cotejo keeps the whole final message, without interpreting which sentences are claims (resolved question 4). The facts are therefore those of AC-02, and so is the result.
