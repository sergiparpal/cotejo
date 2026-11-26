# AC-19 · A failing initial test fixed by the code

**Situation.** The initial test and requirement of AC-02, but this time the agent fixes `count_items`. The test, which it does not touch, goes from failing to passing.

**Expected result.** Backed delivery: R0 verified and R1 backed, with a pending decision to endorse the test. Nothing reaches the agent.

**Why.** A test that failed at the start and passes in its initial version counts as evidence for the task; nobody designated it as R1's acceptance check, so it awaits endorsement (SPEC.md §4.1, who links tests and requirements; §4.6, "A test that failed at the start passes in its initial version"). Its initial version passes on the final code, so R0 holds (§4.2, R0).
