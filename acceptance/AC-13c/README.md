# AC-13c · Freshness by content: a change the agent did not make

**Situation.** As in AC-13a, but after the agent's only run someone else adds a docstring to `greeting.py`, for example the user or a formatter. The agent does not run the test again.

**Expected result.** The agent's run is stale, so the verifier runs the test on the final tree. It passes, and the delivery is verified.

**Why.** A change the agent did not make makes evidence stale just like one of its own, because freshness depends on content, not on who edited (SPEC.md §4.2, freshness). The verifier obtains the missing result without asking the agent (§4.4, step 2).
