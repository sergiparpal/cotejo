# AC-13a · Freshness by content: two runs with no edits

**Situation.** Only R0 applies. The agent rewrites `greet` without changing its behavior, runs the test twice with no edits in between and ends its turn.

**Expected result.** Verified delivery. The agent's runs are current for the final tree, so the verifier does not run the test again.

**Why.** A fingerprint identifies content, not events, and running a test does not change the fingerprint of its inputs (SPEC.md §4.1, fingerprints). Evidence whose fingerprints match the final tree is current and is reused; the verifier only obtains what is missing (§4.2, freshness; §4.4, step 2).
