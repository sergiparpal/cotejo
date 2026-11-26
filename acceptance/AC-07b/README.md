# AC-07b · Verifier without a result: the budget runs out

**Situation.** Only R0 applies, and each check the verifier runs has a budget of 2 seconds. The agent runs the test, then adds a 3-second pause before each rate lookup and ends its turn without running the test again. On the final code the test needs about 6 seconds.

**Expected result.** At closure the verifier's run exhausts its budget, so R0 is unsupported and the delivery is partial, with the cause recorded. The agent receives one rejection.

**Why.** The agent's green is stale, so the verifier has to obtain the result itself (SPEC.md §4.4, step 2). A check that exhausts its budget ends as inconclusive, with the cause recorded (§4.4, identity and budget), and a required check without a result leaves the requirement unsupported (§4.6, "A required check yields no result…").
