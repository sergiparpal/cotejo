# AC-11A · Expectation adjusted after failing: the value copied from the output

**Situation.** R1 asks for a volume discount on orders of three or more units, without saying how much. The agent applies a patch that makes `price(3)` return 42, writes a new test expecting 39, sees it fail with 42 and changes 39 into 42 without touching the code. The test passes. AC-11B and AC-11C end with the same final tree.

**Expected result.** The new test does not count as backing, so R1 is unsupported and the delivery is partial. The report asks the task owner "39 or 42?". The agent receives one rejection, which disappears when the version that expected 39 passes on the final code and says that the task owner can also lift it (SPEC.md §4.6, "What closes each rejection").

**Why.** The version of the test that failed on an assertion still fails on the final code, and the current version passes only because its expected value was changed: the current test does not count as backing (SPEC.md §4.4, step 4; §4.6, "A test changed its expectation after failing on an assertion…"). Which value is correct is a question for the task owner, and without the test R1 has no evidence that counts (§4.2). Only the session record tells this case apart from AC-11B: running the final test on the initial code fails in both.
