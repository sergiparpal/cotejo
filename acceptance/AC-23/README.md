# AC-23 · Rounds used up

**Situation.** The session of AC-04, with one round of feedback. At the first closure the agent receives the rejection for the call in `importer.py`. In its next turn it does not fix that call: it adds an example currency to the docstring of `create_order`, runs the test, which passes, and ends its turn again.

**Expected result.** Both closures give the same report: partial delivery, the open obligation for the call in `importer.py`, its pending decision and the unresolved use in `dispatcher.py`. The first closure returns the rejection to the agent. The second returns nothing, because the only round was used at the first.

**Why.** Feedback reaches the agent only while rounds remain; once they are used up, the turn ends with the report (SPEC.md §4.4 step 7). The rounds limit what reaches the agent, not what the report says: the obligation stays open, because the call is still incompatible and a passing test does not close it (§4.6). The edit to `orders.py` makes the first run stale, and the agent's second run is the current evidence for R0 (§4.2, freshness).
