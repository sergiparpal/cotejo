# AC-14 · Unstable result

**Situation.** Only R0 applies. The agent adds a currency to `fetch_rate` and runs the test twice without changing anything in between. The first run fails because the rate service is not answering, which the case represents with an environment variable; the second run passes.

**Expected result.** The evidence is inconclusive, R0 is unsupported and the delivery is partial. The report shows both runs, and the agent receives one rejection.

**Why.** No fingerprint covers an external service, so both runs have the same fingerprints and are the same check (SPEC.md §4.1). The same check with different results is inconclusive until the difference is explained (§4.2; §4.6, "The same check gave different results"), and inconclusive evidence does not count, so R0 is unsupported and the delivery is partial (§4.2, state of a requirement and delivery state).
