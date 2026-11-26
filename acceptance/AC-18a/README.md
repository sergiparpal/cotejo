# AC-18a · What reaches the agent: feedback mode

**Situation.** The session of AC-04, in feedback mode. In addition, the agent rewrites `test_place_order` without changing what it requires, so its initial version still passes on the final code.

**Expected result.** Partial delivery. The agent receives a single rejection: the direct call in `importer.py`, with consumer, location, missing argument and the condition that closes it. The unresolved use and the notice about the rewritten test appear only in the report.

**Why.** Only rejections reach the agent: findings that keep the delivery partial and that the agent can close by changing what it delivers (SPEC.md §4.2, what reaches the agent). The unresolved use is a coverage limit and the rewritten test is an informational notice, so both stay in the report (§4.6, third column).
