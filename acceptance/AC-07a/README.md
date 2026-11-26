# AC-07a · Verifier without a result: the acceptance check is not collected

**Situation.** Requirement R1 comes with an acceptance check designated by the task owner, `test_monthly_total_ignores_other_months`. The project's pytest configuration leaves tests marked `slow` out of every run, and the acceptance check is marked `slow`, so pytest never collects it. The agent fixes `monthly_total` correctly, runs the default suite and ends its turn.

**Expected result.** R1 is unsupported and the delivery is partial, with the cause recorded: the acceptance check was not collected. The agent receives one rejection, which disappears only when the acceptance check is collected and gives a pass or a fail (SPEC.md §4.6, "What closes each rejection").

**Why.** A check that is not collected is not a satisfied result and provides no evidence, so a requirement that depends only on it is unsupported (SPEC.md §4.2, states; §4.6, "An acceptance check … is not collected…"). That the fix is right does not change this: Cotejo presents as checked only what was checked (§1).

**Note.** The case puts the cause in the project's own configuration so that R0 stays out of it. Had the agent's change excluded an initial test, R0 would also be violated, as in AC-12d.
