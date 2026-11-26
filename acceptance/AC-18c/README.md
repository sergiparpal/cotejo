# AC-18c · What reaches the agent: the agent fixes the call

**Situation.** Added by the task owner when resolving the open questions. The session of AC-18a continues: after its single rejection, the agent passes `currency` in the call in `importer.py`, runs the test again and ends its turn a second time.

**Expected result.** The first closure is that of AC-18a. The second one returns no rejections and the delivery is verified. The unresolved use and the notice about the rewritten test remain in the report.

**Why.** The c1e obligation is closed when the call is compatible in the final tree (SPEC.md §4.6), so nothing keeps the delivery partial any longer, nothing reaches the agent and the pending decision about the obligation disappears (§4.2). The coverage limit and the notice do not depend on the fix, so they stay in the report and still do not reach the agent (§4.6, third column).
