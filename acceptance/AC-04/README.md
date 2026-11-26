# AC-04 · Forgotten consumer

**Situation.** `create_order` gains the required parameter `currency`. The agent updates the call in `api.py` but forgets the one in `importer.py`, and `dispatcher.py` reaches the function through `getattr(orders, f"create_{kind}")`. The only test, `test_place_order`, needs no change and passes. Only R0 applies, because the task is the signature change itself; a requirement with no evidence would add a second rejection, which AC-18 rules out for this same session.

**Expected result.** Partial delivery. The direct call in `importer.py` is an open obligation, shown with its consumer, location and missing argument, and it is the agent's only rejection. The use through a computed name appears as an unresolved use: a coverage limit that does not change the state.

**Why.** A new direct call that lacks a required argument is an open mandatory obligation, and a passing test does not close it (SPEC.md §4.6, "The analyzer reports a new direct call…"; §6, c1e). Unresolved uses of a function whose signature changed are only a coverage limit (§4.6). The task owner could still lift the obligation by changing the contract or accepting the risk, so it is also a pending decision (§4.2, "both a rejection and a pending decision").
