# Cotejo architecture

**Design v0.3 · Component view for implementing the MVP · 25 November 2026**

The agent works with its host's tools. Cotejo does not mediate its actions: it records test runs and, at the end of a turn, compares the initial tree with the final one and decides what can be supported about the delivered version. It returns to the agent only what it rejects; the report is for the task owner. The test agent follows the same path with predefined steps, without credentials for an LLM provider.

```mermaid
flowchart TD
    owner["Task owner"]
    agent["Host agent or test agent"]

    subgraph env["Working environment"]
        repo["Working copy · Git, Python and pytest"]
        recorder["Passive pytest recorder"]
    end

    subgraph core["Cotejo"]
        hooks["Hook integration"]
        decisions["Decision channel"]
        verifier["Closure verifier"]
        sensors["Evidence adapters · fingerprints, isolated test runs and analyzer"]
        ledger[("Session ledger")]
        policy["Closure policy"]
    end

    subgraph later["Later milestones"]
        exec["Executor with pre-action control"]
        plan["Planner and mechanism portfolio"]
    end

    agent -->|reads, edits and runs with its own tools| repo
    agent <-->|session start and end of turn · rejections| hooks
    owner -->|authorized decisions| decisions
    repo -->|every pytest run| recorder
    repo -->|content of the initial and final trees| sensors
    hooks -->|open session and request closure| verifier
    verifier -->|requests checks| sensors
    recorder -->|results, fingerprints and test versions| ledger
    sensors -->|facts with fingerprints and provenance| ledger
    decisions -->|requirements, endorsements and accepted risks| ledger
    ledger -->|evidence and findings| policy
    policy -->|delivery state and rejections| hooks
    policy -->|report and pending decisions| owner
    agent -.->|proposed action| exec
    exec -.->|authorized action| repo
    plan -.-> ledger
```

Solid lines correspond to the MVP. Dashed lines indicate later milestones: the executor will mediate the agent's actions and the mechanism portfolio will write to the ledger under the same result contract. The boxes represent logical responsibilities that can live in a single process. The ledger, the active policy and the decision channel are outside the agent's ordinary write space.

## Why the MVP does not mediate actions

None of the three MVP mechanisms needs to veto an action before it happens. A real agent also edits from the shell, so facts are derived from the content of the tree rather than from declared actions. Keeping the host's tools also makes it possible to compare against a baseline that uses exactly the same agent. The executor with pre-action control returns in milestone 3, with the mechanisms that act before the effect.

## What goes back to the agent

Cotejo has two outputs. The report is for the task owner and carries everything: states, evidence, findings, pending decisions, notices, coverage limits and indications. The feedback is for the agent and carries only rejections, each with its object, its evidence and the condition that closes it. Nothing else enters the agent's context: advice the model may ignore depends on the attention the harness exists to compensate for, and it takes up context the task needs.

Each mechanism declares whether it produces a verdict, a counterexample or an indication, and that class decides which output its result goes to (SPEC.md §4.2). The three MVP mechanisms are verdicts.

## Component interfaces

| Component | Observable responsibility |
|---|---|
| Hook integration | Opens the session at start and requests closure at the end of a turn. Returns the rejections to the agent while rounds remain, and nothing else. It does not intercept tools. |
| Passive recorder | For every pytest run it records the effective selection, outcome and failure type per test, fingerprints of the inputs and a copy of the test files. It does not modify the repository. If a test is launched another way, it does not see it and the report says so. |
| Session ledger | Keeps requirements, decisions, the initial snapshot, runs, evidence, findings and obligations. A stale result remains accessible as a historical fact. |
| Evidence adapters | Compute fingerprints per input type, run checks in isolated copies, including those that combine tests from one moment with code from another, and obtain the analyzer's diagnostics on the initial and the final tree. They declare their limits. |
| Closure verifier | Goes through the closure sequence. Obtains missing evidence without asking the agent for it. It does not modify the working tree. |
| Closure policy | Applies the default table and the recorded decisions. Reports the state of each requirement, the delivery state and the pending decisions. Separates the rejections, which go to the agent, from the rest of the report, which is for the task owner. |
| Decision channel | Records requirement changes, test endorsements and accepted risks. Only the task owner uses it; anything arriving another way is a proposal. |

## Sequence of a closure

1. The agent ends its turn and the integration requests closure.
2. The verifier computes the final fingerprints and compares them with the initial ones and with those of each recorded run.
3. **Freshness.** It reuses the evidence whose fingerprints match the final tree and obtains what is missing.
4. **Initial oracle.** If the tests or the configuration changed, it runs the initial tests on the final code in an isolated copy.
5. **Adjusted expectation.** It runs on the final code the recorded versions of tests that failed on an assertion and were modified afterwards.
6. **Signature impact.** It compares the analyzer's diagnostics between the initial and the final tree.
7. The policy computes the states. If the delivery is partial and rounds remain, the agent receives the rejections, each with the condition that closes it; otherwise the turn ends with the report.

## What the first walkthrough connects

| Mechanism | Decisive input | Result it delivers |
|---|---|---|
| **c4a · Test freshness** | Fingerprints of each recorded run and fingerprints of the final tree. | States which evidence is still current and has the verifier obtain what is missing on the final tree. |
| **c1d · Test weakening** | Initial result of each test, result of its initial version on the final code and recorded versions that failed on an assertion. | Shows which guarantee was lost, with the previous condition and the new one, or which authorized decision covers the change. |
| **c1e · Signature impact** | Initial and final signatures and the analyzer's diagnostics on both trees. | Lists incompatible direct consumers as obligations and records the unresolved uses. |

**Interaction example.** The agent ran an importer's test and then touched up a comment. c4a finds that this run does not correspond to the final tree and the verifier repeats it. c1e keeps open a call in the importer that lacks a required argument. The repeated test passes: it updates freshness and does not change c1e's finding. A static incompatibility is closed only by fixing the call, removing the use or by authorized decision. That the test passes only indicates that it never executed that call against the real function. In feedback mode the agent receives one rejection, that call, and nothing about the repeated run.

**Planned expansion.** Milestone 2 adds c4e and c4b, which need to know which code a test really executed and to have a recreatable environment. Milestone 3 adds the executor with pre-action control: c5j needs to intercept external effects, including those of child processes covered by the profile, and c5g can hand a decision about incompatible requirements back to the user. The sharing of runs between mechanisms with different instrumentation, retries and concurrency are specified then. The rest of the portfolio is added by class and by shared engines, according to the measurement data. Verdicts at closure come first, because they need no new infrastructure.

The requirements, the default policy and the acceptance cases are in [SPEC.md](./SPEC.md). The mechanism cards are in [CATALOG.md](./CATALOG.md). The origin of these changes is in REVIEW.md (in Spanish, not published).
