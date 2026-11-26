# AC-13b · Freshness by content: an edit that is undone

**Situation.** As in AC-13a, but after a single run the agent adds a debug line to `greeting.py` and then removes it, leaving the file exactly as it was when the test ran.

**Expected result.** As in AC-13a: verified delivery, and the verifier does not run the test again.

**Why.** An edit that is undone makes nothing stale: the final tree has the same content, and so the same fingerprints, as the tree on which the agent ran the test (SPEC.md §4.1, fingerprints; §4.2, freshness).
