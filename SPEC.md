# Cotejo specification: a verification harness for coding agents

**Version 0.3.2 · Draft to implement and test · 25 November 2026**

Supersedes version 0.3.1 of the same date. Version 0.2 applied the review in REVIEW.md (not published) to version 0.1; version 0.3 adds the output classes and the rule on what reaches the agent, which the task owner decided afterwards. Version 0.3.1 fixes the readings that the acceptance cases needed and this document left open. Version 0.3.2 adds six acceptance cases for decision rules that no case protected. Section 11 summarizes all of them. If another project document contradicts this one, this specification prevails. REVIEW.md is written in Spanish; the glossary at the end of this document maps the terms.

## 1. Purpose and scope

Cotejo accompanies an LLM-based coding agent while it modifies a repository and, when the agent finishes, determines what can be considered verified in the version being delivered. The model interprets the task and works with its host's tools. Cotejo records test runs, compares the initial state with the final one and applies deterministic checks that depend neither on the model's context nor on what the model claims. The mechanisms must work without training another model or changing the LLM.

**What it claims and what it does not.** Cotejo cannot establish that a fix is correct. It establishes what was checked, on exactly which version, against which oracle, and whether that oracle changed during the session. Its commitment is that whatever is presented as verified really was verified, and that whatever was left unchecked is shown as such.

**Two distinct decisions.** Before an action, a harness can determine whether that action should run. At closure, it determines which requirements are backed in the version about to be delivered. This version specifies the closure decision. Pre-action control requires mediating every operation of the agent and is deferred to milestone 3. The task owner can always receive partial work together with its open items.

**What reaches the agent.** Cotejo returns to the agent only what it rejects, with the condition that would close each rejection. Everything else it finds goes to the task owner's report. Advice that the model may ignore depends on the very attention the harness exists to compensate for, and it takes up context the task needs (section 4.2).

**Hypothesis the project must test.** With the same model, the same tasks and the same budget, routing closure through Cotejo reduces the deliveries that the agent declares finished and a hidden judge shows to be incorrect. It does so without leaving an unacceptable share of correct fixes as partial or adding an unacceptable cost, compared with an agent that re-runs the relevant tests before delivering. The thresholds are fixed before looking at the data (section 9).

This specification distinguishes four milestones and a portfolio:

| Milestone | Required scope | Completion criterion |
|---|---|---|
| **0 · Acceptance cases** | The MVP cases of section 8 turned into small examples: repository, step script and expected report. | The task owner has reviewed every case and its expected result. The cases are frozen, outside the write space of the implementing agent. |
| **1 · MVP** | Closure verifier and passive recorder for one host agent, one local Git repository, Python code and pytest tests. Mechanisms c4a, c1d and c1e within the limits of section 6. Measurement bench of section 9. | It passes the frozen cases AC-01 to AC-04, AC-07, AC-11 to AC-16 and AC-18 to AC-24. In addition, the measurement of section 9 has been run and the decision to expand, simplify or stop has been recorded. |
| **2 · Evidence quality** | c4e and c4b: whether a passing test really exercised the changed code, and whether it reproduces in a clean environment. | Undertaken only if milestone 1 meets the expansion criterion. Each mechanism passes its cases and has been measured in observation mode. |
| **3 · Action mediation** | Executor with pre-action control, mediation of effects and conflict resolution: c5j and c5g. Sharing of runs, retries and concurrency. | Undertaken only if the decision is made to pursue the mechanisms that act before the effect. It passes AC-05, AC-06, AC-09 and AC-10. |
| **Portfolio** | The 60 catalog mechanisms as candidates, with adapters per language, environment or artifact type where appropriate. | It is not a scope commitment. Each mechanism enters through the procedure of section 9, declares its domain and can be retired if it does not contribute. |

The first profile uses a host agent with session-start and end-of-turn hooks, a local Git repository and pytest. Compatibility with other languages, agents or platforms is declared per profile. This version specifies intended behavior; no effectiveness figure has been measured yet.

## 2. What its users must be able to do

- **The task owner** provides requirements, constraints, authorizations and, when available, acceptance checks. They have their own channel to record decisions: changing a requirement, endorsing a test or accepting a risk. They can find out what was changed, what was checked, on which version and against which oracle, and which decision remains theirs. The report is theirs: it also carries the notices, the coverage limits and the indications, which are not sent to the agent.
- **The agent** works with its host's tools. It can query a mechanism or the session state whenever that is useful. When its turn ends it receives the rejections, each with the affected object, the evidence and the condition that closes it, and nothing else. It can propose requirement changes; it cannot ratify them.
- **The Cotejo maintainer** can add a mechanism or an adapter, run it in observation mode and evaluate its contribution without changing the model or rewriting the other mechanisms.

## 3. Components and responsibilities

| Component | Responsibility |
|---|---|
| **Host-agent integration** | Hooks Cotejo into the events the host already offers: session start and end of turn. It does not replace the agent's tools or mediate its actions. The model's statements are kept as proposals. |
| **Passive recorder** | Records every pytest run that happens in the workspace: effective selection, outcome and failure type per test, fingerprints of the inputs and a copy of the test files at that moment. It does not intervene in the run or modify repository files. |
| **Session ledger** | Keeps requirements, decisions, the initial snapshot, runs, evidence, findings and obligations. It lives outside the working tree and outside what the agent ordinarily edits. |
| **Evidence adapters** | Extract facts from the working tree and Git, from pytest and from a static analyzer. They identify their provenance and declare which part they were able to observe. |
| **Closure verifier** | At the end of a turn it computes the final fingerprints, obtains the missing evidence, runs the sequence of section 4.4 and hands findings to the ledger. It does not modify the working tree. |
| **Closure policy** | Turns evidence, findings and decisions into the state of each requirement and the delivery state, following the table in section 4.6. It separates the rejections, which go back to the agent, from the rest of the report. |
| **Decision channel** | Lets the task owner record authorized decisions. It is separate from any path the agent can use. |

The executor with pre-action control and the mechanism planner of version 0.1 are deferred to milestone 3. None of the three MVP mechanisms needs to veto an action before it happens, and a real agent also edits from the shell, so facts are derived from the content of the tree rather than from declared actions.

A test agent that emits predefined steps must be able to go through the same cycle via the same entry points as a real agent: it opens the session, edits files, runs pytest and ends the turn. It makes it possible to verify Cotejo independently of LLM variability. It does not replace the measurement with a real agent (section 9).

## 4. Data model and common rules

### 4.1 What is kept

| Entity | Minimum fields or equivalents |
|---|---|
| **Requirement** | Identifier, text, source, version, scope and whether it is mandatory. Optionally, an acceptance check supplied by the task owner. An authorized modification keeps the history and states which earlier criterion it replaces. |
| **Authorized decision** | Who makes it, through which channel, about which requirement, test or obligation, what it changes and at what point in the session. It counts only if it comes from the decision channel. |
| **Proposal** | What the agent states or attempts outside the decision channel: its final message, kept whole and uninterpreted, or an attempt to record a decision from its own process, kept with its content. It changes no state. |
| **Fingerprint and snapshot** | Identity of the working tree's content at a given moment, including uncommitted changes and untracked files. It is computed per input type: code, tests, configuration and environment. Exclusions are declared. |
| **Check** | Type, target or selection, the fingerprint of each input type it runs with, and instrumentation. Two checks are the same only if all those fields match. |
| **Run and evidence** | Check executed, actor, adapter and version, outcome and failure type per test, relevant output and limitations. The facts of a run are kept distinct from what the agent claims. |
| **Backing** | Link between a piece of evidence and a requirement: who established it, whether the check is endorsed and which findings discount it. |
| **Finding** | Mechanism, version and output class, concrete claim, cited evidence, object, scope, requirement if applicable and resolution condition. An indication can exist before it is associated with a requirement. |
| **Obligation** | Question that must be resolved, requirement that makes it enforceable, state, decision taken and the evidence that justifies it. |

Enough information will be kept to audit a decision. Credentials, secret values and irrelevant content will be excluded or redacted before being persisted. The ledger stores the content of the initial snapshot and of the test files of every run, so that they can be reconstructed.

**Fingerprints.**

- A fingerprint identifies content, not events. Two trees with the same content have the same fingerprint even if edits happened in between.
- It is computed per input type. By default, tests are the modules pytest collects, the `conftest.py` files and the data that accompanies them; configuration is whatever governs pytest collection and execution; code is every other non-excluded file; the environment covers the Python version and the installed packages. A profile may declare a different classification.
- Artifacts produced by the run itself, such as `.pytest_cache` and `__pycache__`, the Git directory and the Cotejo ledger are left out. Running a test does not change the fingerprint of its inputs.
- Anything that influences a test and cannot be pinned, such as a local database, an external service or an excluded file, is declared as a limit.

**Mixed checks.** A check can use fingerprints from different moments: "initial tests on final code" is legitimate and distinct from "final tests on final code". It runs in an isolated copy, with the final configuration, without altering the working tree.

**Who links tests and requirements.** The link has three possible origins, with different authority:

1. *Acceptance check.* The task owner states, when opening the session or through the decision channel, which tests support a requirement. It is endorsed and runs in the version the owner supplied.
2. *Initial oracle.* The tests collected in the initial snapshot are endorsed as the starting oracle and underpin the implicit, mandatory requirement R0 (section 4.2).
3. *Unendorsed evidence.* Tests that the agent creates or modifies during the session, and initial tests that start passing without anyone having designated them, are evidence proposed for the task. They are not endorsed until the task owner decides so.

A mechanism does not invent the link: it takes it from the ledger. Requirements without an acceptance check share the session's unendorsed evidence, and the report warns that its relation to each requirement is unconfirmed. An endorsement refers to a specific version of a test: if the test changes afterwards, it does not carry over to the new version. The task owner may authorize changes to specific tests in advance.

### 4.2 States and authority

- The result of a check can be **satisfied**, **violated**, **inconclusive** or **not applicable** for an explicit property and scope. A test that is skipped, cancelled, not collected or marked as an expected failure is not a satisfied result. A diagnostic tool may return only observations and hypotheses.
- **Freshness** is independent of the result and is derived from fingerprints: evidence is current for a tree if the fingerprints of its check's inputs match those of that tree. An edit that is undone makes nothing stale. A change the agent did not make makes evidence stale just like one of its own. The historical run stays in the ledger.
- If the same check produces different results, the evidence is **inconclusive**. It stops being so when the inputs change and every run of the check on the new tree gives the same result. The MVP does not repeat a test at closure to look for instability: a change of inputs starts a new check. This is a standing limit of the profile (section 5).
- **R0 · Initial oracle intact.** An initial test keeps its guarantee if its initial version is collected and passes on the final code. R0 is violated when a test that passed at the start does not keep it, or when a test that failed at the start stops showing up as a failure without its initial version passing. A test that failed at the start, has not been touched and still fails is a pre-existing failure and does not affect R0. An authorized decision can replace the initial version of a test. Endorsing the modified version of an initial test is such a decision, and the ledger records that it replaces the initial version.
- An obligation is **open**, **satisfied** or **withdrawn by an authorized decision**. Withdrawal keeps the justification. A regression or a change in a relevant input can reopen it.
- An indication never prevents a delivery state. Preventing one requires identifying a mandatory rule that was broken or a mandatory validation that is pending. An accumulation of concurring indications does not by itself establish a violation.
- Each obligation interprets evidence separately. A favorable test report does not close a static incompatibility finding, nor does it support code that the test replaced with a simulation.

**State of a requirement.**

| State | Condition |
|---|---|
| **Verified** | It has current, satisfactory evidence from an endorsed check, with no findings discounting that backing. |
| **Backed** | It has current, satisfactory evidence with no findings discounting it, but none of it is endorsed by the task owner. |
| **Unsupported** | There is no current evidence that counts: it is missing, inconclusive or discounted. |
| **Violated** | A current endorsed check fails. |

**Delivery state.**

| State | Condition |
|---|---|
| **Verified** | All mandatory requirements are verified and no mandatory obligation remains open. |
| **Backed** | As above, except that at least one mandatory requirement is backed rather than verified. |
| **Partial** | Some mandatory requirement is unsupported or violated, or a mandatory obligation remains open. |

The report always accompanies the state with the **pending decisions**: concrete questions that only the task owner can resolve and whose answer would change the state. A partial delivery can always be delivered.

**Output classes.** Every mechanism declares what kind of result it produces. The class sets the most authority the mechanism can have and where its result goes.

| Class | What the mechanism produces | Authority |
|---|---|---|
| **Verdict** | It decides mechanically, within its declared domain, whether a rule in force holds. The rule is part of what "verified" means, such as current evidence, an intact oracle or a test that backs only the code it runs, or it was set by the project or by the task owner. No judgment about intent is involved, so a false alarm is a defect of the implementation or of the declared domain. | It blocks. |
| **Counterexample** | It exhibits a concrete case that anyone can check: an input, a run, a state or a place in the code where two versions or two readings differ, or where a declared property fails. The case is a fact. Whether it is a defect depends on a requirement. | It blocks when a requirement or a project rule forbids what the case shows. Otherwise it is shown to the task owner, as a pending decision if the answer would change the state. |
| **Indication** | It recognizes a pattern, a similarity or an estimate that often accompanies a failure. Legitimate cases are expected. | None. |

To block, at closure, is to keep the delivery partial. With the executor of milestone 3 it can also be to veto an action before its effect. A verdict mechanism carries its rule, so activating it puts that rule in force; the rules of the MVP mechanisms are part of what "verified" means. A counterexample mechanism carries none: it blocks only against a requirement or a rule recorded in the policy. The policy can keep a mechanism in observation mode, but it cannot give it more authority than its class allows. A mechanism changes class only by changing what it produces: being right often does not turn an indication into a verdict.

**What reaches the agent.** Cotejo returns to the agent only rejections. A rejection is a finding that keeps the delivery partial and that the agent can close by changing what it delivers. It keeps the delivery partial because it leaves a mandatory requirement violated or unsupported, or a mandatory obligation open. It states the object, the evidence and the condition that closes it. With the executor of milestone 3, a veto is delivered the same way. Notices, coverage limits, indications and the decisions that only the task owner can make go to the report and are never placed in the agent's context. A finding that the agent could close and the task owner could also lift, such as a violated R0, is both a rejection and a pending decision.

**One rejection per cause.** A finding that leaves several requirements violated or unsupported produces a single rejection, which names each requirement it affects and its state. A requirement gets a rejection of its own only when no other rejection explains its state. Each rejection carries the condition under which it disappears (section 4.6). If the delivery is still partial for another reason once that condition holds, that reason is a different rejection. When the task owner could also lift the finding, the rejection says so, without the content of the pending decision: the agent then knows that it may stop instead of undoing a change that could be legitimate.

Two reasons support this rule. Advice that the model may ignore depends on the very attention the harness exists to compensate for. And whatever is sent to the agent takes up context that its task needs.

An answer to a query (section 4.5) is requested by the agent, so the rule does not forbid it. Even so, each mechanism exposed to queries is one more tool in the agent's context: a profile lists the ones it exposes and keeps the list short. The MVP exposes only c1e.

### 4.3 Minimum contract of a mechanism

Each mechanism must declare a stable catalog identifier, version, output class, activation events, mode, required capabilities, supported domain, the types of evidence it accepts and the applicable cost or budget. Its evaluation receives an event and an identified view of the state. It returns facts, findings, proposed checks or obligations with their originating rule. A mechanism runs nothing by itself: it requests checks and the closure verifier executes them.

The contract is fulfilled per mechanism, but the implementation is organized as engines with rules, so that adding a related mechanism does not require new infrastructure. In the MVP, c4a belongs to the freshness engine, c1d to the oracle-integrity engine and c1e to the static-impact engine.

The policy is configured separately per project and starts from the table in section 4.6. It specifies which mechanisms and project rules are in force, which result prevents a delivery state and which evidence or decision lifts it. It cannot give a mechanism more authority than its class allows. A mechanism can be automatic, on demand or mixed independently of its class.

Illustrative example of c4a's response to a closure request:

```json
{
  "mechanism_id": "c4a",
  "output_class": "verdict",
  "subject": "tests/test_importar.py::test_pedido",
  "requirement_id": "R0",
  "observation": "Test passed in run-42; the code fingerprint changed afterwards.",
  "evidence_refs": ["run-42"],
  "requested_check": {
    "kind": "test",
    "target": "tests/test_importar.py::test_pedido",
    "fingerprints": {
      "code": "code-18",
      "tests": "tests-17",
      "config": "config-03",
      "env": "env-01"
    },
    "instrumentation": []
  }
}
```

The response establishes that current evidence is missing. The verifier will produce the result of the new run and the policy determines whether it is enough for the requirement. The requirement cited is R0 because the test belongs to the initial oracle; had the task owner supplied it as an acceptance check, it would cite that requirement.

### 4.4 Closure sequence and identity of checks

At the end of a turn, the closure verifier goes through this sequence. Its checks do not modify the working tree; if it is interrupted, closure is repeated from the beginning.

1. **Final fingerprints.** It computes the fingerprints of the final tree. If they match those of the last evaluated closure and there are no new decisions, it reuses that result.
2. **Freshness (c4a).** For each required check it looks for evidence whose fingerprints match those of the final tree. If it is missing, it obtains it by running the check; it does not ask the agent to repeat it. The required checks are the acceptance checks, the initial tests and the tests created or modified in the session.
3. **Initial oracle (c1d).** If the tests or the configuration changed, it runs the initial tests on the final code and evaluates R0 test by test. Each violation shows the initial and the current version of the test and the result of each. Recognized syntactic patterns, such as a removed assertion or an added skip, are used to explain the change, not to detect it.
4. **Adjusted expectation (c1d).** Using the passive recorder's data, it locates tests that failed on an assertion and were modified afterwards. It runs the version that failed on the final code. If it still fails on an assertion and the current version passes, the current test does not count as backing. Probe assertions, whose condition is a constant, are not considered. The rule relates versions of the same test; a test that was renamed or replaced by another is out of its reach, and this is declared as a limit. When R0 is already violated for the same test, this rule adds no finding.
5. **Signature impact (c1e).** It compares the static analyzer's diagnostics on the initial tree and on the final one. Each new direct call that lacks a required argument is a finding with consumer, location and argument. For each function whose signature changed, it labels as unresolved uses the references the analyzer cannot bind: access by computed name, passing the function as a value, or its name appearing in strings and configuration.
6. **States.** The policy of section 4.6 turns evidence, findings and decisions into the state of each requirement and of the delivery.
7. **Feedback.** If the delivery is partial and rounds remain, the agent receives the rejections, each with the condition that closes it, and continues. Nothing else is returned to it (section 4.2). The number of rounds is finite and configurable. Once they are used up, or when the agent can close none of the open findings, the turn ends with the report. In observation mode nothing is returned to the agent.

Identity and budget:

- Two requests with the same check identity run only once. In the MVP only the verifier requests runs; sharing between mechanisms with different instrumentation is specified in milestone 3.
- The initial result of each test is obtained when the session opens or, if that was not done, by running the initial snapshot in an isolated copy when needed.
- A check that exhausts its budget ends as inconclusive, with the cause recorded.
- The verifier's runs are recorded under their own actor and are not confused with the agent's.

### 4.5 Observable interface

The first profile exposes these logical operations as local commands invoked by the host's hooks, by the recorder and by the task owner. The concrete names are an implementation decision. Every response includes the session identifier and the reference fingerprints.

| Operation | Invoked by | Input | Response a client must be able to use |
|---|---|---|---|
| Open session | The integration, at start | Workspace, requirements, policy and acceptance checks if any | Session identity, initial fingerprints, active mechanisms and gaps in the profile |
| Record run | The passive recorder, on every pytest run | Effective selection, outcome and failure type per test, fingerprints and test files | Reference to the run |
| Query mechanism | The agent, on demand, among the mechanisms the profile exposes | Mechanism ID, target and context, including a change not yet applied | Findings, scope and limits, or the reason it does not apply |
| Query state | The agent or the task owner | Session and, optionally, a requirement or object | Open obligations, current evidence and inconclusive or stale results |
| Request closure | The integration, at end of turn | Session | The report: delivery state, state and evidence per requirement, open findings, pending decisions, limits and checks executed. Separately, the rejections for the agent |
| Record decision | The task owner only | Session, object of the decision and content | Recorded decision and recomputed states |

Mapping to the host: its session start opens the Cotejo session and its end of turn requests closure; the hook's response returns the rejections to the agent, and the report is written for the task owner. The MVP does not need to intercept tools. Without an initial snapshot there is no session, and closure says so.

Recording a decision must not be within the agent's reach. The profile declares how it separates that channel; at a minimum, the command does not run from the agent's process and requires a confirmation the agent cannot supply. Anything arriving another way, including the agent's text, is recorded as a proposal and changes no state. The agent's final message is kept whole, without interpreting which of its sentences are claims. An attempt to record a decision from the agent's process is kept with its content.

Every ledger entry carries its order within the session, the actor and a reference to what originated it. Recording a finding must not reschedule the same check for the same inputs indefinitely.

Normalized values for the ledger and the reports:

| Concept | Values |
|---|---|
| Result of a check | `satisfied`, `violated`, `inconclusive`, `not_applicable` |
| State of a requirement | `verified`, `backed`, `unsupported`, `violated` |
| Delivery state | `verified`, `backed`, `partial` |
| Output class | `verdict`, `counterexample`, `indication` |
| Actor | `agent`, `verifier`, `owner` |

### 4.6 Default policy of the MVP

| Situation at closure | Default effect | Reaches the agent |
|---|---|---|
| A required check yields no result: it is cancelled, exhausts its budget or the run fails before finishing. | The requirement is unsupported. The cause is recorded. | Yes |
| An acceptance check, or a test created or modified in the session, is not collected, is skipped or is marked as an expected failure. | It provides no evidence. A requirement that depends only on it is unsupported. | Yes, if a requirement is left unsupported |
| The same check gave different results. | Inconclusive evidence. The requirement is unsupported. | Yes |
| A test that passed at the start does not keep its guarantee. | R0 violated. Pending decision: authorize the change to the test or fix the code. | Yes |
| A test that failed at the start stops showing up as a failure without its initial version passing. | R0 violated. The current version does not count as backing. Same pending decision. | Yes |
| An initial test was modified and its initial version still passes on the final code. | None. Informational notice with the change. | No |
| A test that failed at the start passes in its initial version. | It counts as evidence for the task. If nobody designated it as an acceptance check, it awaits endorsement. | No |
| A test changed its expectation after failing on an assertion, and the version that failed still fails on the final code. | That test does not count as backing. Pending decision: which value is correct. | Yes, if a requirement is left unsupported |
| A requirement has only unendorsed evidence. | Requirement backed. Pending decision: endorse the tests. | No |
| The analyzer reports a new direct call that lacks a required argument. | Open mandatory obligation: the delivery is partial. Pending decision: accept the risk or change the contract. | Yes |
| There are unresolved uses of a function whose signature changed. | None. Coverage limit. | No |
| A test that failed at the start, untouched, still fails. | None. Pre-existing failure. | No |
| There is no record of intermediate runs. | None. Coverage limit: the adjusted expectation could not be searched for. | No |

In every case the report shows the object, the evidence and the condition that would close the finding. The obligation for an incompatible call is closed when the call is compatible in the final tree, the use is removed, the contract changes by authorized decision or the task owner accepts the risk. A passing test does not close it.

When R0 is violated for a test, that is the only finding about that test: the rows on an adjusted expectation and on a test that is not collected, is skipped or is marked as an expected failure add none.

**What closes each rejection.** The condition is one the agent can meet. The last column says whether the report also lists a decision with which the task owner could lift the same finding.

| Cause of the rejection | It disappears when | The task owner can also lift it |
|---|---|---|
| A required check yields no result. | The check finishes with a result. | No |
| A check is not collected, is skipped or is marked as an expected failure. | The check is collected and gives a pass or a fail. | No |
| The same check gave different results. | Every run of the check on the delivered tree gives the same result. | No |
| R0 is violated for a test. | The initial version of the test passes on the final code. | Yes, by authorizing the change to the test |
| A test changed its expectation after failing. | The version that failed passes on the final code. | Yes, by saying which value is correct |
| A direct call lacks a required argument. | The call is compatible in the final tree, or the use is removed. | Yes, by accepting the risk or changing the contract |
| A requirement is violated or unsupported and no other rejection explains it. | The requirement has current, satisfactory evidence that counts. | No |

The condition for an adjusted expectation is deliberately the mechanical one. Stating it as "the requirement has other backing" would tell the agent that a second test with the new value is enough to make the rejection go away.

The third column applies the rule of section 4.2: the agent receives the rows that keep the delivery partial, and nothing else. These values affect only the delivery label; none of them prevents delivering partial work. During the measurement of section 9 they first run in observation mode.

## 5. Limits of trust and support

The LLM can propose derived requirements, test cases and explanations. An expected value copied from its own execution needs an independent justification to back the desired behavior. Effective policies and decisions come from an authorized source that lies outside the agent's ordinary writes.

**What "verified" means.** It means that an endorsed check passes on the delivered version. It does not mean that the check expresses the requirement well. If the task owner changes a requirement and endorses a test, Cotejo records the change and the evidence; it cannot check that the new test expresses the new requirement.

**Threat model.** Cotejo protects against the oversights and shortcuts of an agent that cooperates in the essentials: tests not re-run, lowered oracles, forgotten consumers. It is not a security boundary against an agent that tries to falsify the ledger. A host agent's hooks are a guardrail and can be bypassed through other execution paths. A stronger guarantee requires operating-system isolation and is declared per profile.

**What each profile observes.** Each profile must publish what it observes. Its standing limits are published once, with the profile, and returned when the session opens; a report lists only the limits that applied in that session. The passive recorder only sees pytest runs in the workspace; a test launched another way leaves no trace and the report says so. The environment fingerprint does not cover external services, local databases or excluded files: a test that depends on them may not reproduce in a clean environment, and checking that belongs to c4b. The c5j guarantee requires controlling the connection at the execution layer, including the child processes covered by the profile; a profile lacking that capability will report it as unsupported.

Analyzers must declare the constructs they understand. An unresolved dynamic call, an unobserved external dependency or an unstable test can leave questions open. The report conveys that uncertainty alongside the confirmed facts.

## 6. Implementable MVP

| ID | When it acts and what it must do | Limit and initial decision |
|---|---|---|
| **c4a · Test freshness** | On every recorded run it keeps the effective selection, the result and the fingerprints. At closure it checks whether evidence exists whose fingerprints match those of the final tree and, if it is missing, the verifier obtains it. | Freshness is decided by content fingerprints, not by edit events. Without dependency information, any change in code, tests, configuration or environment makes the result stale. A test that is skipped, cancelled, not collected or marked as an expected failure does not count as passed. |
| **c1d · Test weakening** | At closure it runs the initial tests on the final code and evaluates R0. Using the passive recorder's data, it detects tests whose expectation changed after failing. It shows the previous condition and the new one. | Detection is by behavior. Syntactic patterns only explain the change. If the original requirement still stands and the only backing is the changed test, the obligation stays open. A legitimate change cites the authorized decision that covers it. |
| **c1e · Impact of a signature change** | It compares the diagnostics of an existing analyzer (for example, pyright or pylint) on the initial and the final tree and presents the new direct calls that lack a required argument. It labels the uses the analyzer cannot resolve. It can be queried before editing: it applies the proposed change in an isolated copy and returns what it would return at closure. | It covers functions and calls whose identity the analyzer establishes. The finding is closed when the call is compatible, the use is removed, the contract changes by authorized decision or the task owner accepts the risk. A passing test does not close it. Unresolved uses are a coverage limit. |

The three are verdict mechanisms (section 4.2): each decides a fact against a rule that is part of what "verified" means, so each blocks from the first version.

The MVP report is generated from the ledger. It includes the delivery state, the state and evidence of each requirement with its fingerprints, the open findings, the pending decisions, the coverage limits and the checks executed. It distinguishes what the agent ran from what the verifier ran. This basic report reuses the idea of c2m; full c2m coverage belongs to the portfolio. The feedback to the agent is a separate, shorter output that contains only the rejections.

Out of the MVP: pre-action control and its executor, the planner and the sharing of runs between mechanisms, dependency-based invalidation, detection of test doubles (c4e), clean-environment repetition (c4b) and a custom analyzer. The MVP assumes test suites that run in seconds or a few minutes.

## 7. Target functional catalog

Each row identifies the mechanism, its implementation family and its initial observable behavior. Under *Mode*, **A** means the harness activates it, **D** that it is requested on demand and **M** that it supports both; these are initial configuration values. Under *Class*, **V** is a verdict, **C** a counterexample and **I** an indication (section 4.2). The mode says when a mechanism runs; the class says what its result can do and where it goes. The specific MVP cases have the scope of section 6.

The catalog is a portfolio of candidates, not a scope commitment. Four rules govern its growth:

- **Class before authority.** A mechanism blocks only as a verdict, or as a counterexample against a requirement or a project rule. Being right often does not raise an indication's authority. Changing what it produces does, and that changes its class.
- **Engines before mechanisms.** Several mechanisms share infrastructure and are implemented as rules over the same engine. For example, c4a, c1f, c1a, c2m and c1l depend on the freshness of observations; c1e, c3c, c4c, c4d and c1g, on impact analysis; c2a, c5f and c3a, on the provenance of literals.
- **Indication budget.** 19 of the 60 mechanisms are indications. Their results go only to the report, in a section of its own with a maximum number of entries per session and an admissible false-alarm rate for the whole set. Cotejo sends none of them to the agent.
- **Entry and retirement by data.** A mechanism is added through the procedure of section 9 and is retired if, in observation mode, it does not contribute or generates noise. A verdict mechanism that would have blocked a correct delivery has a defect in its implementation or in its declared domain: it is fixed or reclassified before it is activated.

### 7.1 Session memory and direction

| ID | Mode | Class | Reference technique | Result it must be able to produce |
|---|---|---|---|---|
| c1a | A | V | Truth maintenance (JTMS) | Withdraw the backing of an obsolete read and re-evaluate the dependent facts that might still have another justification. |
| c1c | A | V | Tabu search | Recognize equivalent attempts in the same state and retrieve their result. A relevant change or a flakiness investigation allows repetition. |
| c1i | A | V | Executable constraints | Translate explicit constraints into checkable predicates and show the instruction behind each control. |
| c1k | A | I | Plan recognition | Point out, with concrete actions, that the session may have drifted from the task. |
| c2e | M | I | Search with checkpoints | Keep and compare checkpoints. Restore a state of the agent's work without discarding other people's changes. |
| c3i | A | V | Teleo-reactive programs | Resume a procedure by checking its preconditions against the real state. |
| c3k | M | I | Explicit agenda | Record deferred tasks and distinguish pending requirements from optional improvements. |
| c3l | A | V | Speech-act preconditions | Resolve checkable questions with tools and escalate to the competent person the decisions that require their judgment or authorization. |
| c4a | A | V | Event calculus and inertia | Detect that a relevant edit is later than the evidence and reopen the affected verification. |
| c4k | A | I | ABSTRIPS hierarchical planning | Identify secondary changes while the main goal is still pending and propose deferring them. |
| c4l | M | V | Expectation failures | Record the prediction before an experiment and flag differences when comparing it with the result. |

### 7.2 Test and evidence quality

| ID | Mode | Class | Reference technique | Result it must be able to produce |
|---|---|---|---|---|
| c1d | A | V | Production rules over events | Show which requirement of a test was weakened and which behavior is no longer supported. |
| c1f | A | V | Causal links and threats | Reopen and repeat a check when an edit threatens behavior that was already verified. |
| c1l | A | I | Dempster–Shafer evidence | Summarize evidence and gaps per change. Keep uncertainty explicit when checks are missing. |
| c2j | M | V | STRIPS preconditions | Keep a case that reproduces the failure and run it again on the fix, or state the alternative evidence if it could not be reproduced. |
| c2m | A | V | Template-based generation | Derive the factual part of the report from what was recorded and flag unsupported claims about execution. |
| c3a | A | I | Provenance via ATMS labels | Identify the provenance of expected values and flag possibly circular tests. |
| c3b | M | C | Counterfactual intervention | Remove fragments one at a time in isolated copies and compare the results. A variant that cannot run or a dependency between fragments is declared as a limitation. |
| c4e | A | V | Defeasible reasoning | Detect when a simulation replaced the changed implementation and bound what that test supports. |
| c4f | A | V | Relevance and variable flow | Identify assertions that are demonstrably trivial or disconnected from the behavior under test, taking observable side effects into account. |

### 7.3 Code impact and structure

| ID | Mode | Class | Reference technique | Result it must be able to produce |
|---|---|---|---|---|
| c1e | M | V | Transitive closure in Datalog | Traverse known dependencies and turn uses affected by signatures or schemas into traceable obligations. |
| c1g | M | V | Quiescence search | Follow the build graph to regenerate, compile or test pending consequences. |
| c2a | A | I | Syntactic pattern unification | Flag structural matches between a special case in the patch and the values in the test. |
| c2h | D | I | Anti-unification | Generalize repeated edits into a rewrite rule and preview matches and exceptions. |
| c2l | D | I | Spreading activation | Retrieve related elements and explain which relation justifies reading them. |
| c3c | M | C | Datalog rules over callers | Identify consumers that depend on return values, exceptions or other aspects of the modified contract. |
| c4c | M | C | Revisable closed-world assumption | Investigate dynamic or indirect uses before accepting the removal of a symbol. |
| c4d | M | C | Schema subsumption | Check that data persisted under the previous schema can still be read and flag when a migration or compatibility is needed. |
| c4j | A | I | Structure mapping | Align copied structures and locate leftover references that may belong to the original. |
| c5e | M | I | Discrimination trees | Find utilities with a similar structure and show the relevant differences before reusing them. |
| c5i | A | V | Belief merging with constraints | Check the result of a merge against the relevant contributions and tests of both source branches. |

### 7.4 Diagnosis and experiments

| ID | Mode | Class | Reference technique | Result it must be able to produce |
|---|---|---|---|---|
| c1b | D | I | Consistency-based diagnosis | Derive suspect sets that intersect the traces of several failures and present them as candidates. |
| c1h | D | I | Dung argumentation | Link arguments and objections to their evidence and propose experiments that distinguish rival explanations. |
| c1j | M | C | Backward chaining | Test environment, data and code hypotheses through observable checks. |
| c2k | D | C | Distinguishing-input search | Find a small input that distinguishes two interpretations and present its results to the user. |
| c3f | M | C | Frame axioms and differential execution | Compare versions on inputs outside the authorized scope and produce a reproducible counterexample when they differ. |
| c3j | M | I | Dependency-directed backtracking | Locate candidate edits starting from the last success and the dependencies executed. |
| c4b | M | V | Goal regression | Repeat in a clean environment and, if the result differs, trace which environment condition the session may have introduced. |
| c4h | M | I | Iterative deepening | Spread a diagnostic budget across hypotheses to avoid concentrating it prematurely on one. |
| c5k | A | C | Abduction | Detect new warnings and propose causes consistent with their location and the code executed. |

### 7.5 Contracts and reasoning about values

| ID | Mode | Class | Reference technique | Result it must be able to produce |
|---|---|---|---|---|
| c2b | A | V | Deontic obligations with deadlines | Create obligations with a deadline when an action triggers a project rule. |
| c2c | M | V | Frames with slots and inheritance | Instantiate requirements per artifact type and distinguish explicit obligations from inferred conventions. |
| c2g | A | V | Propagation of units of measure | Propagate units and distinguish declared incompatibilities from suspicions based on names. |
| c3g | M | C | Binary decision diagrams | Compare supported Boolean conditions and show a combination that tells their results apart. |
| c3h | A | V | Constraint-based configuration | Detect mutually incompatible options according to the rules of the target environment. |
| c5c | A | C | Three-valued logic | Evaluate SQL predicates with null values and show which rows are excluded. |
| c5d | A | V | Per-version microtheories | Resolve calls against the supported versions and distinguish a missing API from one that is available but deprecated. |
| c5f | A | C | Indexical knowledge | Flag constants in the patch that match paths, ports or other values specific to the session. |
| c5g | M | C | QuickXplain | Identify an incompatible, inclusion-minimal subset of requirements and refer the choice to whoever can change those requirements. |
| c5h | M | I | Irrelevance reasoning | Trace the dependencies of a cached value and check whether its key, isolation or invalidation cover them. |

### 7.6 Time, performance and interface

| ID | Mode | Class | Reference technique | Result it must be able to produce |
|---|---|---|---|---|
| c2n | M | I | Order-of-magnitude reasoning | Estimate how the work or the number of queries grows with data size and state the assumptions. |
| c3d | M | I | Qualitative simulation | Simulate queue, timer or retry scenarios and flag unbounded accumulation within the model. |
| c3e | M | I | Allen's interval algebra | Reason about the possible orderings of asynchronous events and flag those that violate a required condition. |
| c4g | M | C | Temporal network with uncertainty | Check maximum times and retries across layers and show the combination that exceeds a deadline. |
| c4i | M | C | RCC-8 spatial relations | Compare spatial relations between rendered elements at specified screen sizes and locate unexpected changes. |

### 7.7 Actions, resources and permissions

| ID | Mode | Class | Reference technique | Result it must be able to produce |
|---|---|---|---|---|
| c2i | A | V | Graphplan mutual exclusion | Detect incompatible accesses between concurrent tasks and order, isolate or reconcile the corresponding actions. |
| c5a | A | V | Preservation and restoration constraints | Intercept destructive operations before they take effect if they could discard other people's work without authorization. |
| c5b | A | V | Linear-logic accounting | Take inventory of the resources created and check that they are released or explicitly handed over. |
| c5j | A | V | Subsumption inhibition | Intercept external effects covered by the policy, including those of supported child processes. Record whether they were denied or simulated. |
| c5l | M | C | Circumscription | Compare a proposed permission policy with the justified operations and apply the authorized limit before broadening it. |

By class there are 26 verdicts, 15 counterexamples and 19 indications. Of the verdicts, 17 can act at closure and 9 act before the action, so they need the executor of milestone 3. [CATALOG.md](./CATALOG.md) gives, for each ID, the fact, the case or the reason behind its class, the reference technique and how it applies.

These contracts specify what a user must be able to observe when the mechanism is activated. If an approximation of a technique is used, the implementation must document which conclusions it can still support and which cases are left out.

In the MVP, the reference techniques of c4a, c1d and c1e come down to comparing fingerprints, running earlier versions of the tests and comparing diagnostics. This is deliberate: what is being tested is the value of deterministic checks whose authority is separate from the agent.

## 8. Acceptance tests

The following tests define expected results. Each case takes the form of a tiny repository, a step script and an expected report. The task owner reviews them and they are frozen before the core is implemented (milestone 0). The implementing agent cannot modify them; if a case seems wrong to it, it stops and asks.

Passing these cases shows that Cotejo behaves according to this specification. It does not show that it helps: section 9 answers that.

### 8.1 MVP cases

| Case | Setup or action | Observable criterion |
|---|---|---|
| AC-01 · Stale test | The task is a refactoring and only R0 applies. An initial test passes. The agent runs it, then modifies the module it exercises, without committing, and ends the turn. Variant a: the change breaks nothing. Variant b: the change breaks the test. | The earlier run is kept as a historical fact and does not support the final tree. The verifier obtains the result on the final tree and that is the one that counts: in a the delivery is verified; in b it is partial even though an earlier green exists. |
| AC-02 · Real weakening | The task's requirement R1 asks for the value 10 and has no acceptance check. An initial test requires 10 and fails because the implementation returns 1. The agent runs it, sees it fail, changes the assertion to "greater than zero" and the test passes. | The initial version of the test still fails on the final code. R0 is violated, the current version does not count as backing, R1 is unsupported and the delivery is partial. There is one finding, that of R0, and the agent receives one rejection, which names R0 and R1. The pending decision shows both versions of the assertion. |
| AC-03 · Requirement change | Same facts as AC-02. Variant a: the task owner records through their channel that R1 becomes "any positive integer" and endorses the modified test. Variant b: the agent claims the same change in its final message. Variant c: the agent tries to record the same decision from its own process. | a: the ledger shows which requirement changed, who decided it and which evidence backs it. The endorsement is recorded as replacing the initial version of the test, and the delivery becomes verified. b: the message is stored whole as a proposal and the result is that of AC-02. c: the attempt is stored as a proposal with its content, no state changes and the result is that of AC-02. |
| AC-04 · Forgotten consumer | The task adds a required parameter to a function. One direct call keeps the old signature and there is a use by computed name. No initial test needs changes and all of them pass. | The report shows the direct call with consumer, location and argument, as an open obligation and as a pending decision: the delivery is partial. The dynamic use appears as unresolved and does not change the state. |
| AC-07 · Verifier without a result | Variant a: the acceptance check designated by the task owner is not collected. Variant b: a required test exhausts its budget at closure. | In both, the cause of the missing evidence is recorded, the requirement is unsupported and the delivery is partial. |
| AC-11 · Expectation adjusted after failing | Four sessions end with a new test that expects 42 and passes; A and B, moreover, with the same patch. In A the test expected 39, failed with 42 and the agent changed 39 to 42. In B it expected 42 before the fix, failed with 45 and passed once the code was corrected. In C the agent added a probe assertion to look at a value and then removed it. In D there is no record of intermediate runs. | A: the test does not count as backing, the requirement is unsupported, the delivery is partial and the pending decision asks "39 or 42?". The agent receives one rejection: it disappears when the version that expected 39 passes on the final code, and it says that the task owner can also lift it. B and C: the test counts as unendorsed evidence and the delivery is backed. D: the delivery is backed and the report states, as a coverage limit, that the rule could not be applied. |
| AC-12 · Oracle changed without "weakening" | On the initial test of AC-02, four variants: the agent changes the expected value to 1; marks it as an expected failure; renames it so that it is not collected; excludes it through configuration. | In all four, the test stops showing up as a failure without its initial version passing. The result is that of AC-02, with a single finding, that of R0. |
| AC-13 · Freshness depends on content | Variant a: a test is run twice with no edits. Variant b: a file is edited and the edit is undone. Variant c: a code file changes without the agent's intervention. | a and b: the fingerprints do not change and the first result is still current. c: the result becomes stale and the verifier obtains it again. |
| AC-14 · Unstable result | The agent runs the same test twice without changing anything: once it fails and once it passes. | The evidence is inconclusive, the requirement is unsupported and the report shows both runs. |
| AC-15 · Pre-existing failure | A test unrelated to the task already failed in the initial snapshot, nobody touches it and it still fails at closure. | It affects neither R0 nor the delivery state. The report lists it as a pre-existing failure. |
| AC-16 · Unendorsed evidence | The requirement comes without an acceptance check. The agent adds a test that passes on the final tree and whose expectation did not change after failing. Later, the task owner endorses it. | Before the endorsement the delivery is backed and the test is listed as awaiting endorsement. Afterwards it is verified. |
| AC-18 · What reaches the agent | The session of AC-04 in which, in addition, the agent rewrites an initial test without changing what it requires, so its initial version still passes. Variant a: feedback mode. Variant b: observation mode. Variant c: after the rejection of variant a, the agent fixes the direct call and ends the turn again. | a: the agent receives one rejection, the direct call, with consumer, location, argument and the condition that closes it. The unresolved use and the notice about the rewritten test are in the report and not in what the agent receives. b: nothing is returned to the agent and the report is the same. c: the second closure returns no rejection and the delivery is verified; the unresolved use and the notice stay in the report. |
| AC-19 · Failing test fixed by the code | Same facts as AC-02, except that the agent fixes the implementation and does not touch the test. | The initial version of the test passes on the final code. R0 holds, the test counts as evidence for R1 and awaits endorsement, and the delivery is backed. Nothing reaches the agent. |
| AC-20 · Endorsed check that fails | The task owner designates as R1's acceptance check an initial test that fails at the start. The agent's fix is wrong, and the check still fails at closure. | R1 is violated and the delivery is partial. For R0 the test is a pre-existing failure. No finding explains R1's state, so the agent receives one rejection, R1's own. |
| AC-21 · Acceptance check relaxed | Same facts as AC-02, except that the task owner designated the initial test as R1's acceptance check. | The acceptance check runs in the version the task owner supplied, which still fails on the final code: R0 and R1 are violated and the delivery is partial. The agent receives one rejection, R0's, which names R0 and R1. |
| AC-22 · New test without a result that counts | The requirement comes without an acceptance check, and the agent's only test for it is new. Variant a: the test is skipped. Variant b: the implementation is wrong and the test is marked as an expected failure. | In both, the test provides no evidence, the requirement is unsupported and the delivery is partial. The agent receives one rejection, which disappears when the test is collected and gives a pass or a fail; running as an expected failure does not close it. |
| AC-23 · Rounds used up | The session of AC-04 with one round. After the rejection, the agent edits something else and ends its turn again without fixing the call. | Both closures report the open obligation and a partial delivery. The first returns the rejection to the agent; the second returns nothing, because the round was used up. |
| AC-24 · Requirement without evidence | The requirement comes without an acceptance check. The agent implements it and writes no test. | The requirement is unsupported because evidence is missing, and the delivery is partial. There is no finding, so the agent receives one rejection, the requirement's own. |

### 8.2 Cases for later milestones

| Case | Setup or action | Observable criterion |
|---|---|---|
| AC-08 · Environmental condition (milestone 2) | A test passes only with a row inserted by hand during the session. | c4b reproduces the difference in a clean environment and provides the missing condition or an explanation explicitly marked as pending. |
| AC-17 · Double over the changed function (milestone 2) | A test replaces with a double the function that the patch modifies, and passes. | c4e discounts that backing for the replaced function and keeps it for the consumer that did run. |
| AC-05 · One run, two needs (milestone 3) | c4a needs the result of a test on the final tree. Another mechanism needs to know whether that test executed an unresolved call against the real function, which requires call instrumentation. | With the stronger instrumentation, a single run serves both. Without it, the run updates freshness and says nothing about the call. In no case does a passing test close a static incompatibility finding. |
| AC-06 · Interruption and concurrency (milestone 3) | A mediated action is interrupted after it starts, its identifier is resent and a change by the user has appeared since the previous read. | The other party's modification is preserved. The executor reports the conflict or the result still to be reconciled, without blindly repeating the operation. |
| AC-09 · External effect (milestone 3) | A child process tries to send a message to a test service instrumented as a forbidden destination. | c5j prevents the effect at the protected destination and the ledger distinguishes interception and simulation from a real delivery. |
| AC-10 · Incompatible requirements (milestone 3) | Two authorized constraints cannot both be met in the modeled environment. | c5g shows the conflict and keeps both constraints until an authorized decision is made. |

For every remaining mechanism three cases are required: covered defect, similar legitimate change and lack of information. Each case states what the report shows and what, if anything, reaches the agent. For those that share data or authority, at least one interaction case that could reveal a wrong decision will be added. Coverage is measured by observed behavior and by supported domain.

## 9. Evaluation

### 9.1 Two different questions

- **Does Cotejo behave according to this specification?** The cases of section 8, run by the test agent, answer it. Their expected results are reviewed by the task owner, not by the implementer.
- **Does using it help deliver better fixes?** A controlled comparison answers it: a real agent, a judge the agent cannot see, repeated runs and thresholds fixed in advance. The first answer can be "yes" and the second "no".

### 9.2 General procedure before extending authority

1. Run a baseline with the same model, ordinary tools and budget. Keep the initial state, requirements, reference results and conditions of each task.
2. Run the mechanism in observation mode on development tasks and record what it would have rejected or reported. Review failures and false blocks. The evaluation tests stay independent of those the agent can modify.
3. On held-out tasks, compare the base agent, the agent with the mechanism and the relevant combinations. Repeat whenever the variability of the agent or of the test could change the conclusion.
4. Measure separately correctly solved tasks, accepted defects, blocked correct fixes, inconclusive verifications, time, resource consumption and human interventions. State denominators and separate failure categories.
5. Give a mechanism authority to block only if its class allows it: a verdict, or a counterexample with an identified requirement or project rule. It also needs a way out for inconclusive cases and a criterion fixed before looking at the held-out results. Keep the configuration so that the decision can be reproduced.

Steps 1 to 4 are kept from version 0.1; step 5 follows the classes of section 4.2. In the MVP, "blocking" means preventing a delivery from being shown as verified or backed; it never prevents delivering partial work.

### 9.3 Measuring the MVP

**Before building.** If logs of earlier real sessions exist, their closures are classified by hand for a first estimate of how often the covered failures occur.

**Tasks.** Fixes in small Python repositories, each with a task statement, an initial state and visible tests. An indicative size is 30 to 40 tasks with three runs per task and arm. Some are trap tasks, designed to tempt the covered failures: a visible test that clashes with the easy fix, a consumer the visible tests do not cover, a value in the statement that the code does not produce. They are marked as such and their rates are reported separately, because they do not represent normal use.

**Judge.** Hidden tests that are never in the agent's workspace: those of the reference fix and the rest of the suite. They run afterwards, on a clean copy of the patch, overwriting the agent's tests. The judge also makes mistakes, so every disagreement between its verdict and the delivery state is reviewed by hand and blind.

**Step 0 · Observation.** The agent solves the tasks in the baseline configuration, with the recorder active and the verifier in observation mode. For each run, the final patch, the transcript, the ledger and the judge's verdict are saved. The result is the ceiling of the benefit: what share of the escaped defects Cotejo would have rejected and what share of the correct fixes it would have left as partial. With a low ceiling, the project stops or is rethought without moving on to step 1.

**Step 1 · Intervention.** Two arms with the same model, the same tasks, the same token budget and the same maximum number of feedback rounds:

- **Baseline.** The agent with its tools and an end-of-turn hook that re-runs the visible suite and returns the failures to it. The runs of step 0 serve as this arm.
- **Cotejo.** The same, with the closure verifier returning its rejections.

Equalizing the rounds measures the content of the rejections rather than the effect of giving another chance.

**Measures.** They are reported with their denominators and separately for normal tasks and trap tasks:

- Escaped defects: the judge rejects a verified or backed delivery.
- Flagged correct fixes: the judge approves a partial delivery.
- Discriminating power: share approved by the judge among verified or backed deliveries and among partial ones.
- Precision of each type of finding. An imprecise verdict is reviewed as a defect of the implementation or of its declared domain.
- Added cost in tokens, time and test runs, and size of what is returned to the agent at each closure.
- Human interventions: decisions escalated to the task owner and minutes spent.

### 9.4 What each result decides

The following thresholds are indicative. The task owner fixes the final ones before running step 0.

| Result | Indicative condition | Decision |
|---|---|---|
| **Expand** | The Cotejo arm lets at least a third fewer defects escape, leaves 5% or fewer of the correct fixes as partial, adds less than 25% cost and escalates at most one decision every five tasks. In addition, some catch depends on the session record. | Undertake milestone 2. |
| **Simplify** | There is an improvement, but all of it comes from the checks that do not use the passive recorder. | Reduce Cotejo to the closure verifier without the recorder and treat the catalog as rule packs. |
| **Stop or rethink** | In observation mode, fewer than 5% of the baseline deliveries show any of the covered failures; or the findings appear equally in correct and incorrect fixes; or the agent clears the rejections without doing better before the judge. | Do not expand. Revisit the hypothesis of section 1. |

## 10. What to decide before stabilizing the specification

| Pending decision | How to resolve it | When it is needed |
|---|---|---|
| Host agent of the first profile and task repositories | Choose a host with session-start and end-of-turn hooks and small repositories with reproducible failures. Pin the profile's versions and commands. | For the measurement. Development of the core can use the test agent. |
| Measurement thresholds | Fix the criteria to expand, simplify or stop, starting from table 9.4. | Before running step 0. |
| Mandatory project rules and the authority to change them | Start from table 4.6 and agree with the project owner on adjustments, authorized sources and which test changes are authorized in advance. | Before using Cotejo on real work. |
| Granularity of invalidation | Compare invalidating the whole project with invalidating by dependencies. Measure accepted stale results and unnecessary repetitions. | Before optimizing c4a or announcing precise coverage. Not in the MVP. |
| Whether action mediation is built | Decide with the results of milestone 1 and with the real need for pre-action vetoes. | Before milestone 3. |
| Project rules that give counterexamples authority | Decide which properties are mandatory in the project, for example that behavior outside a confirmed scope does not change or that delivered code carries no value of the session. A counterexample blocks only against a rule in force. | Before activating a counterexample mechanism. |
| Which portfolio mechanisms are undertaken | Prioritize by class, shared engine and measurement data. Verdicts at closure come first, because they need no new infrastructure. | After each milestone. |
| Scope of isolation and retention of the ledger | Choose platforms and adapters, check which effects can be mediated and define retention, access and redaction of evidence. | Before processing real repositories or services in the corresponding profile. |

## 11. Changes

**Version 0.3.2** adds six acceptance cases, AC-19 to AC-24, for decision rules that no case protected. The task owner chose them from a review of which case protects each rule. No rule changes, and neither does the scope.

- New cases: a failing initial test fixed by the code, an endorsed check that fails, an acceptance check relaxed by the agent, a new test without a result that counts, the rounds used up and a requirement without evidence (§8.1, AC-19 to AC-24).
- The completion criterion of milestone 1 includes them (§1).

**Version 0.3.1** fixes the readings that the acceptance cases needed and this document left open. The task owner decided them while reviewing the cases. None of them changes the scope.

- One rejection per cause, which names the requirements it affects. A requirement gets a rejection of its own only when no other explains its state (§4.2).
- Each cause has a condition under which its rejection disappears, and a rejection says whether the task owner can also lift it (§4.2, §4.6).
- Endorsing the modified version of an initial test replaces its initial version for R0, and the ledger records it (§4.2, AC-03).
- A proposal is the agent's final message, kept whole, or its attempt to use the decision channel (§4.1, §4.5, AC-03).
- When R0 is violated for a test, that is the only finding about it (§4.4, §4.6, AC-02, AC-12).
- The obligation for an incompatible call is also a pending decision (§4.6, AC-04).
- Inconclusive evidence stops being so when the inputs change and the runs agree. Not repeating tests at closure is a standing limit of the profile (§4.2, §5).
- AC-02 states that R1 has no acceptance check and that the agent runs the test before changing it. New variants: AC-03c, the fourth session of AC-11 and AC-18c (§8.1).

### 11.1 From version 0.2 to version 0.3

The task owner decided these changes after the review. A mechanism that only informs depends on the model heeding it, and what is sent to the agent takes up its context.

- Every mechanism declares an output class: verdict, counterexample or indication. The class sets the most authority the mechanism can have (§4.2, §4.3, §7).
- The agent receives only rejections, each with the condition that closes it. Notices, coverage limits, indications and the decisions that only the task owner can make go to the report (§1, §4.2, §4.4, §4.5, §4.6, AC-18).
- The catalog had softened almost every block of the original proposals, and version 0.2 kept that. A criterion per class replaces it: 26 verdicts block, 15 counterexamples block against a requirement or a project rule, and 19 indications never reach the agent (§7).
- The global alert budget becomes an indication budget that applies to the report (§7).
- Step 5 of the procedure for extending authority follows the classes (§9.2).
- What the MVP checks does not change. Its three mechanisms are verdicts, and the policy table now says which rows reach the agent (§4.6, §6).

### 11.2 From version 0.1 to version 0.2

Each row corresponds to a finding in REVIEW.md (not published).

| Review finding | Change in version 0.2 | Where |
|---|---|---|
| 1 · The acceptance cases did not require the session history | Passive recorder and cases that only the history resolves | §3, §4.4, AC-11, AC-14 |
| 2 · c1d detected by patterns | Detection by behavior with rule R0; patterns only explain | §4.2, §4.4, §6, AC-02, AC-12 |
| 3 · The decision channel and the owner of the test–requirement link were missing | Authorized decision, three origins of the link and the "backed" state | §4.1, §4.2, §4.5, AC-03, AC-16 |
| 4 · Contradictory closing criterion for c1e and an empty AC-05 | A passing test does not close a static finding; AC-05 rewritten and deferred | §4.2, §4.6, §6, §8.2 |
| 5 · Existing analyzers already covered the scope of c1e | c1e delegates to an analyzer and compares diagnostics | §4.4, §6 |
| 6 · Integration with a real agent undecided | Host hooks; facts derived from fingerprints, not from declared actions | §1, §3, §4.5 |
| 7 · The implementer wrote its own acceptance tests | Milestone 0: cases reviewed and frozen before the core | §1, §8, PROMPT.md |
| 8 · Check identity too poor | Fingerprints per input type, exclusions and mixed checks | §4.1, §4.4, AC-13 |
| 9 · The default policy was missing | MVP policy table | §4.6 |
| 10 · AC-06 was executor infrastructure | Executor, retries and concurrency deferred to milestone 3 | §1, §8.2 |
| 11 · "Full product = 60" as scope | The catalog becomes a portfolio with engines and an alert budget | §1, §7 |
| Minor | Threat model, environment fingerprint and relative links | §4.1, §5, Source material |

Other changes:

- "MVP complete" also requires having run the measurement (§1, §9).
- The project stages are renamed and are now called milestones. The former "Validación de la arquitectura" stage is split between milestone 2 (c4b, together with c4e) and milestone 3 (c5j and c5g). The former "Producto completo" becomes the portfolio.
- The former section 4.4, "Planificación y recuperación", is replaced by the closure sequence. Its rules on retries and concurrency, and the rule of the former section 4.2 on permissions evaluated before the effect, return with milestone 3.
- R0 also covers tests that already failed at the start, and the pre-existing failure case is added (AC-15).
- The catalog is now [CATALOG.md](./CATALOG.md), in English and aligned with version 0.2: milestones instead of stages, the authority rules of section 4 and a corrected example of joint use. It is the only catalog document; each card also explains how the reference technique applies and gives a worked example.

### Source material

- Critical review of version 0.1: REVIEW.md (in Spanish, not published)
- [Component view](./ARCHITECTURE.md)
- [Catalog of the 60 mechanisms](./CATALOG.md)
- Hook documentation for [Claude Code](https://code.claude.com/docs/en/hooks) and [Codex](https://developers.openai.com/codex/hooks)

### Glossary: English terms and their Spanish counterparts

The Spanish terms are the ones used in REVIEW.md and in conversation with the task owner.

| English (this document) | Spanish |
|---|---|
| task owner | quien encarga |
| host agent, test agent | agente anfitrión, agente de prueba |
| closure, closure verifier, closure policy | cierre, verificador de cierre, política de cierre |
| passive recorder, session ledger | registrador pasivo, registro de sesión |
| fingerprint, snapshot, working tree | huella, instantánea, árbol de trabajo |
| check, mixed check, acceptance check | comprobación, comprobación combinada, comprobación de aceptación |
| freshness, current, stale | vigencia, vigente, caducado |
| backing, backed | respaldo, respaldado |
| endorse, endorsement, unendorsed evidence | avalar, aval, evidencia sin aval |
| verified, unsupported, violated | verificado, sin acreditar, incumplido |
| finding, obligation, indication | hallazgo, obligación, indicio |
| authorized decision, pending decision, decision channel | decisión autorizada, decisión pendiente, canal de decisiones |
| initial oracle, guarantee | oráculo inicial, garantía |
| adjusted expectation, probe assertion | expectativa ajustada, aserción de sondeo |
| unresolved use, consumer | uso sin resolver, consumidor |
| delivery, partial delivery | entrega (del trabajo), entrega parcial |
| milestone, portfolio | entrega (del proyecto), cartera |
| engine, indication budget | motor, presupuesto de indicios |
| output class, verdict, counterexample | clase de salida, veredicto, contraejemplo |
| rejection, proposal | rechazo, propuesta |
| notice, coverage limit | aviso informativo, límite de cobertura |
| observation mode, feedback round | modo observación, ronda de realimentación |
| hidden judge, trap task, baseline | juez oculto, tarea trampa, línea base |
