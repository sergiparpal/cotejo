# Catalog of Cotejo's 60 mechanisms

**Version 0.3 · Proposed design · 25 November 2026**

This catalog describes the classical-AI mechanisms that accompany the coding agent. The agent proposes and makes changes. Cotejo observes what happens, keeps evidence and applies the project's policy. What it returns to the agent is only what it rejects, with the condition that would close each rejection; the rest goes to the task owner's report. Each card identifies a mechanism, says what kind of result it produces, explains how its reference technique applies and specifies which evidence it would take to use it correctly.

The catalog is a portfolio of candidates, not a scope commitment. [SPEC.md](./SPEC.md) prevails over this document. It is the only catalog document: it replaces the Spanish catalog of version 0.1 and incorporates the original proposals the mechanisms come from. Version 0.3 adds the class of each mechanism.

The seven families group mechanisms that share implementation infrastructure. The classes group them by what their result can do. The original identifiers are kept so that the cards can be cross-referenced with the specification. The scenarios are **proposed acceptance cases**, pending implementation and measurement.

<a id="family-index"></a>

## Index by family

| Implementation family | Cards | Access by identifier |
|---|---:|---|
| [Session memory and direction](#family-1) | 11 | [c1a](#c1a) · [c1c](#c1c) · [c1i](#c1i) · [c1k](#c1k) · [c2e](#c2e) · [c3i](#c3i) · [c3k](#c3k) · [c3l](#c3l) · [c4a](#c4a) · [c4k](#c4k) · [c4l](#c4l) |
| [Test and evidence quality](#family-2) | 9 | [c1d](#c1d) · [c1f](#c1f) · [c1l](#c1l) · [c2j](#c2j) · [c2m](#c2m) · [c3a](#c3a) · [c3b](#c3b) · [c4e](#c4e) · [c4f](#c4f) |
| [Code impact and structure](#family-3) | 11 | [c1e](#c1e) · [c1g](#c1g) · [c2a](#c2a) · [c2h](#c2h) · [c2l](#c2l) · [c3c](#c3c) · [c4c](#c4c) · [c4d](#c4d) · [c4j](#c4j) · [c5e](#c5e) · [c5i](#c5i) |
| [Diagnosis and experiments](#family-4) | 9 | [c1b](#c1b) · [c1h](#c1h) · [c1j](#c1j) · [c2k](#c2k) · [c3f](#c3f) · [c3j](#c3j) · [c4b](#c4b) · [c4h](#c4h) · [c5k](#c5k) |
| [Contracts and reasoning about values](#family-5) | 10 | [c2b](#c2b) · [c2c](#c2c) · [c2g](#c2g) · [c3g](#c3g) · [c3h](#c3h) · [c5c](#c5c) · [c5d](#c5d) · [c5f](#c5f) · [c5g](#c5g) · [c5h](#c5h) |
| [Time, performance and interface](#family-6) | 5 | [c2n](#c2n) · [c3d](#c3d) · [c3e](#c3e) · [c4g](#c4g) · [c4i](#c4i) |
| [Actions, resources and permissions](#family-7) | 5 | [c2i](#c2i) · [c5a](#c5a) · [c5b](#c5b) · [c5j](#c5j) · [c5l](#c5l) |

<a id="class-index"></a>

## Index by class

| Class | Cards | Access by identifier |
|---|---:|---|
| Verdict, at closure | 17 | [c1i](#c1i) · [c4a](#c4a) · [c1d](#c1d) · [c2j](#c2j) · [c2m](#c2m) · [c4e](#c4e) · [c4f](#c4f) · [c1e](#c1e) · [c1g](#c1g) · [c5i](#c5i) · [c4b](#c4b) · [c2b](#c2b) · [c2c](#c2c) · [c2g](#c2g) · [c3h](#c3h) · [c5d](#c5d) · [c5b](#c5b) |
| Verdict, before the action | 9 | [c1a](#c1a) · [c1c](#c1c) · [c3i](#c3i) · [c3l](#c3l) · [c4l](#c4l) · [c1f](#c1f) · [c2i](#c2i) · [c5a](#c5a) · [c5j](#c5j) |
| Counterexample | 15 | [c3b](#c3b) · [c3c](#c3c) · [c4c](#c4c) · [c4d](#c4d) · [c1j](#c1j) · [c2k](#c2k) · [c3f](#c3f) · [c5k](#c5k) · [c3g](#c3g) · [c5c](#c5c) · [c5f](#c5f) · [c5g](#c5g) · [c4g](#c4g) · [c4i](#c4i) · [c5l](#c5l) |
| Indication | 19 | [c1k](#c1k) · [c2e](#c2e) · [c3k](#c3k) · [c4k](#c4k) · [c1l](#c1l) · [c3a](#c3a) · [c2a](#c2a) · [c2h](#c2h) · [c2l](#c2l) · [c4j](#c4j) · [c5e](#c5e) · [c1b](#c1b) · [c1h](#c1h) · [c3j](#c3j) · [c4h](#c4h) · [c5h](#c5h) · [c2n](#c2n) · [c3d](#c3d) · [c3e](#c3e) |

Verdicts at closure fit the architecture of the MVP: the closure verifier runs them, given the evidence adapter each one needs. Verdicts before the action wait for the executor of milestone 3.

## How to read a card

**Header line.** Reference technique, mode and stage.

- *Mode.* **Automatic** means an event of the harness activates the mechanism. **On demand** means the agent queries it. **Mixed** allows both. Mode says when a mechanism runs; the class says what its result can do. [c2a](#c2a) runs automatically and its result goes only to the report, while [c5j](#c5j) acts before the effect and vetoes it.
- *Stage.* **Milestone 1 (MVP)**, **Milestone 2**, **Milestone 3** or **Portfolio**, as defined in SPEC.md §1. A portfolio mechanism has no planned date: it enters through the procedure of SPEC.md §9.

**Failure covered.** The failure in general terms, followed by the name the original proposal gave it and the typical behavior of the LLM that produces it.

**How the technique applies.** The classical technique of reference and how the original proposal mapped it onto the problem. Where the proposal sent something to the agent, the "Class" and "Decision and limit" lines say what Cotejo does instead. An implementation may approximate the technique; if it does, it documents which conclusions it can still support and which cases are left out (SPEC.md §7). The MVP cards say how they approximate theirs.

**Activation, evidence needed, expected result.** The contract of the mechanism. "Expected result" is the same sentence as the mechanism's row in SPEC.md §7.

**Class.** What kind of result the mechanism produces (SPEC.md §4.2), with the fact, the case or the reason behind it. The class sets the most authority the mechanism can have and where its result goes.

- A **verdict** decides mechanically whether a rule in force holds, so a false alarm is a defect of the implementation. It blocks. "At closure" means it works with the closure verifier alone; "before the action" means it needs the executor of milestone 3.
- A **counterexample** exhibits a concrete case that anyone can check. It blocks when a requirement or a project rule forbids what the case shows. Otherwise it is a question for the task owner.
- An **indication** recognizes a pattern or gives an estimate, and legitimate cases are expected. It never blocks and Cotejo never sends it to the agent: it goes to the task owner's report or answers a query the agent itself makes.

**Decision and limit.** What happens with the result and where the mechanism stops. Three rules of SPEC.md apply to every card:

- The agent receives only rejections, each with the condition that closes it. To block is to keep the delivery partial: it cannot be shown as verified or backed. It never prevents delivering partial work.
- In the MVP only the default policy of SPEC.md §4.6 applies. Any other mechanism is activated through the procedure of SPEC.md §9, after running in observation mode.
- A veto before an effect requires the executor with pre-action control of milestone 3.

**Worked example.** A concrete case taken from the original proposals, which blocked in almost every case. The ending follows the class: a verdict ends in a rejection or a veto, a counterexample says when it blocks, and an indication ends in the report.

**Acceptance scenarios.** Each card proposes three. **Covered failure** shows the expected intervention. **Legitimate case** delimits what must be allowed or which other explanation applies. **Insufficient evidence** says when to declare a limitation, open an obligation or ask for another check.

**The user and the task owner.** The cards call the person the agent works for "the user". A decision that changes a requirement, endorses a test or accepts a risk counts only if the task owner records it through the decision channel (SPEC.md §2 and §4.5).

**Origin.** The [appendix](#origin) records, for each mechanism, the point of the agent's loop it was conceived for, the feasibility and boldness estimated during ideation and the ideas it derives from.

## Milestones

**Milestone 1 (MVP)** combines [c4a](#c4a), [c1d](#c1d) and [c1e](#c1e) in Python, Git and pytest, as a closure verifier with a passive recorder. **Milestone 2** adds [c4e](#c4e) and [c4b](#c4b), which decide whether a passing test really exercised the changed code and whether it reproduces in a clean environment. Those five are verdicts at closure. **Milestone 3** adds [c5j](#c5j) and [c5g](#c5g) together with the executor that mediates actions. The other 53 mechanisms are the portfolio.

## Example of joint use

The agent runs an importer's test and then touches up a comment. [c4a](#c4a) finds that the run does not correspond to the final tree, and the closure verifier repeats it. [c1e](#c1e) keeps open a call in the importer that lacks a required argument. The repeated test passes: it updates freshness and does not change the finding of c1e, because a static incompatibility is closed only by fixing the call, by removing the use or by an authorized decision. In feedback mode the agent receives one rejection, that call, and nothing about the comment or the repeated run.

If [c4e](#c4e) detects that the test replaced the affected function with a double, the run is recent but the test does not back that function either. For an unresolved dynamic use, only a run instrumented to show that the call reached the real function would add evidence; sharing such a run between mechanisms is specified in milestone 3.

<a id="family-1"></a>

## 1. Session memory and direction

They keep facts, goals and decisions across steps. They make it possible to resume work, recognize changes of context and know what remains to be verified.

<a id="c1a"></a>

### c1a · Keep beliefs current

*Truth maintenance (JTMS)* · **Automatic** · Portfolio

**Failure covered.** The agent keeps using a conclusion based on an old version. *Stale beliefs:* the LLM goes on using the content or the state it saw twenty steps earlier, although it has since changed.

**How the technique applies.** A justification-based truth maintenance system (JTMS) ties each belief the agent holds about the repository ("parse() accepts empty strings", "test_login passes") to the read or run that justifies it. The agent states its beliefs citing the tool output that backs them (read no. 12 of utils.py), and the JTMS knows which version of the file that read saw. When the file changes or the run is repeated, every belief that rested on it goes "out" in cascade.

- **Activation.** When a file changes or the observation that backed a claim is repeated.
- **Evidence needed.** Stated fact, originating read or run, snapshot and links between justifications.
- **Expected result.** Withdraw the backing of an obsolete read and re-evaluate the dependent facts that might still have another justification.
- **Class.** Verdict, before the action. It decides whether the read or run behind a statement saw the current version of the file. It needs the executor of milestone 3.
- **Decision and limit.** With the executor, an edit that relies on a stale read is vetoed until the file is read again, and a statement whose only backing is stale cannot appear as fact in the report. The statement is kept if another independent, current justification remains. A statement the agent never tied to an observation is outside its domain.

**Worked example.** The agent is about to write a call to parse('') relying on a read of utils.py made before its own edit. The belief backed by that read is out, and the edit is vetoed until the agent reads utils.py again.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Changing the parser reopens the claim "accepts an empty string" derived from its earlier read. |
| Legitimate case | An independent test on the current version still backs that claim. |
| Insufficient evidence | A claim with no identifiable origin stays unverified. |

<a id="c1c"></a>

### c1c · Avoid repeated attempts

*Tabu search* · **Automatic** · Portfolio

**Failure covered.** The agent repeats a failed attempt or oscillates between two patches. *Loop or oscillation:* the LLM alternates between two fixes or retries the same failed command again and again.

**How the technique applies.** A tabu list (Glover's tabu search) stores the normalized signature of each recent patch and command: the change to the syntax tree without whitespace or temporary names, so the same change written differently counts as a repetition. A repeated signature is recognized for a window of steps, unless an aspiration criterion holds: the rest of the repository has changed since the earlier attempt.

- **Activation.** Before a failed patch or command is repeated.
- **Evidence needed.** Normalized signature of the action, earlier result, inputs and relevant state.
- **Expected result.** Recognize equivalent attempts in the same state and retrieve their result. A relevant change or a flakiness investigation allows repetition.
- **Class.** Verdict, before the action. It decides whether a patch or a command has the same normalized signature as an attempt that already failed, with the relevant state unchanged. It needs the executor of milestone 3.
- **Decision and limit.** With the executor, the repeated attempt is vetoed and the earlier result comes with the veto. A change in the relevant state or a declared flakiness experiment lifts it. Without the executor it cannot act, and the report counts the repetitions.

**Worked example.** At step 19 the agent changes `<` to `<=` in the same condition again, a change that already failed at step 12 with the rest of the code unchanged. The edit is vetoed with the result of step 12, and the agent has to bring a different hypothesis.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Alternating `<` and `<=` again in the same state retrieves the earlier failure. |
| Legitimate case | After a dependency is fixed, running the command again is allowed. |
| Insufficient evidence | If the version of the external service is unknown, the attempt is allowed and the possible repetition is noted in the report. |

<a id="c1i"></a>

### c1i · Apply the user's constraints

*Executable constraints* · **Automatic** · Portfolio

**Failure covered.** A user instruction stops being applied as the session goes on. *Instruction drift:* in long sessions the LLM forgets or reinterprets constraints stated at the beginning.

**How the technique applies.** Each explicit constraint from the user ("add no dependencies", "do not touch legacy/", "compatible with Python 3.8") is translated once into a checkable rule: a predicate over the diff, the files touched or the environment. The LLM proposes the translation and the user confirms it; from then on a rule engine evaluates it deterministically on every diff, outside the model's context window.

- **Activation.** When explicit constraints are added and when relevant changes are reviewed.
- **Evidence needed.** Instruction with its origin, authorized scope, executable predicate and the code or environment diff.
- **Expected result.** Translate explicit constraints into checkable predicates and show the instruction behind each control.
- **Class.** Verdict, at closure. It decides whether the final diff satisfies each rule the task owner confirmed.
- **Decision and limit.** A confirmed rule that fails on the final diff is a rejection, closed when the diff satisfies it or the task owner withdraws it. The translation the LLM proposes has no authority until the task owner confirms it. An instruction with no observable criterion, such as "keep it lightweight", is a question for the task owner and not a rule.

**Worked example.** "Compatible with Python 3.8" becomes "the diff uses no syntax newer than 3.8 (`match`, `dict | dict`, `list[int]` evaluated at run time)". At step 140, with the instruction long out of the context window, the agent writes a `match` statement. At closure the rule fails on the diff, and the rejection cites the instruction behind it.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | "No new dependencies" detects a package added to the manifest. |
| Legitimate case | Updating documentation that mentions a package respects the installation constraint. |
| Insufficient evidence | "Keep it lightweight" needs an observable criterion before a patch can be blocked. |

<a id="c1k"></a>

### c1k · Recognize drift from the task

*Plan recognition* · **Automatic** · Portfolio

**Failure covered.** The actions gradually drift away from the task. *Goal drift:* the LLM starts out fixing a bug and ends up rewriting the module or "improving" things nobody asked for.

**How the technique applies.** A plan recognizer in the style of Kautz compares the agent's sequence of actions with a hierarchical library of plans for coding tasks ("fix a bug", "add an endpoint", "refactor a module", "upgrade a dependency"). The library describes each type of task by its characteristic steps: fixing a bug is reproducing, locating, editing a few lines and re-running; refactoring is renaming, moving and extracting many pieces without touching the tests. The recognizer looks for the minimal plan that explains the trace. If that plan is not the one the request calls for, the mismatch is reported.

- **Activation.** When the sequence of edits moves away from the accepted type of task.
- **Evidence needed.** Goal, actions, affected files and work-plan patterns.
- **Expected result.** Point out, with concrete actions, that the session may have drifted from the task.
- **Class.** Indication. The minimal plan that explains a trace is a guess about intent, and a cross-cutting fix can legitimately touch many modules.
- **Decision and limit.** Report only. The report lists the concrete changes that do not fit the type of task requested, for the task owner to judge. If the goal has no defined scope, it reports nothing.

**Worked example.** The request was to fix an off-by-one error. After 15 actions the trace can only be explained as "refactor a module": 8 files touched, 3 renamed. The report for the task owner lists those changes as possible drift.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | The request was to fix a boundary and the trace shows extensive renames with no visible relation to it. |
| Legitimate case | A cross-cutting fix can require modifying several modules and still be within the task. |
| Insufficient evidence | If the goal has no defined scope, the task owner is asked to delimit it before drift is concluded. |

<a id="c2e"></a>

### c2e · Recover an earlier state

*Search with checkpoints* · **Mixed** · Portfolio

**Failure covered.** A sequence of attempts accumulates errors and loses an earlier usable state. *Progressive sinking:* the LLM keeps patching on top of its own patches and accumulates damage instead of going back.

**How the technique applies.** Each state of the repository is scored with a fixed objective function (failing tests, compilation errors, new warnings) and a checkpoint of the best state seen is kept, as in hill climbing with backtracking. If the agent goes several steps without improving on it, that checkpoint is offered for comparison or recovery, together with a summary of what was tried since. It complements [c1c](#c1c): that one stops repetition; this one handles an agent that does not repeat but keeps making things worse.

- **Activation.** When progress is saved, or after a sequence of attempts that make the result worse.
- **Evidence needed.** Snapshots of the work, a measure of progress, the trace of attempts and the provenance of the changes.
- **Expected result.** Keep and compare checkpoints. Restore a state of the agent's work without discarding other people's changes.
- **Class.** Indication. A falling score often means accumulated damage, but a planned intermediate phase looks the same.
- **Decision and limit.** Report only: the report shows the best state seen and how the score moved after it. The agent can ask for a checkpoint on demand, and restoring is limited to the agent's own isolated work. With other people's changes mixed in, nothing is restored automatically.

**Worked example.** At step 6 two tests were failing; six steps later nine fail and there is a new import error. The checkpoint of step 6 is kept and the report shows the fall; the agent can ask to recover it.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | After going from two failures to nine, it allows recovering the two-failure state in the working copy. |
| Legitimate case | A migration with a planned intermediate phase can continue even if compilation fails temporarily. |
| Insufficient evidence | With other people's changes mixed in, it does not restore automatically. |

<a id="c3i"></a>

### c3i · Resume the right procedure

*Teleo-reactive programs* · **Automatic** · Portfolio

**Failure covered.** When resuming a procedure, the agent repeats or skips steps. *Losing the thread:* after an error or an interruption, the LLM repeats steps already done, skips one or starts from scratch.

**How the technique applies.** Multi-step procedures (publishing a release, migrating a database, upgrading a major dependency) are written as Nilsson's teleo-reactive programs: an ordered list of condition→action rules, from the one closest to the goal to the farthest, re-evaluated at every step against the real state as checked with tools. The agent takes the action of the first rule whose condition holds, so the procedure recovers from any point without relying on memory of where it was.

- **Activation.** When a known procedure is started or resumed.
- **Evidence needed.** Progress rules, observed state and preconditions of the next step.
- **Expected result.** Resume a procedure by checking its preconditions against the real state.
- **Class.** Verdict, before the action. It decides, against the state checked with tools, which step of a procedure the project has written down is enabled. It needs the executor of milestone 3.
- **Decision and limit.** With the executor, an action whose precondition does not hold is vetoed, and the enabled step comes with the veto. Each effect is confirmed in the environment before the next step. A state that could only be partly observed is checked before a write is repeated. It covers only the procedures the project has written down.

**Worked example.** A migration is interrupted after creating the new column. On resuming, the first rule that holds is "column created and not filled → fill it": creating the column again is vetoed, and the agent fills it.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | A migration interrupted after creating a column continues by filling it. |
| Legitimate case | A column already created and filled allows moving on to the following step. |
| Insufficient evidence | A partially observed state must be checked before a write is repeated. |

<a id="c3k"></a>

### c3k · Keep an agenda of pending items

*Explicit agenda* · **Mixed** · Portfolio

**Failure covered.** A deferred task disappears from the session's memory. *Forgotten promises:* the LLM puts off an edge case or a cleanup and, twenty steps later, it is no longer in its context.

**How the technique applies.** Each deferral by the agent, whether a phrase such as "I'll do it later" or "for now" in its messages or a new TODO or FIXME in the diff, is detected by patterns and enters an explicit agenda with its justification, in the style of the agendas of AM and Hearsay-II. The agenda lives outside the model's context.

- **Activation.** When work is deferred, and when a task is queried or closed.
- **Evidence needed.** Pending item, originating requirement, reason for the deferral, deadline and evidence of resolution.
- **Expected result.** Record deferred tasks and distinguish pending requirements from optional improvements.
- **Class.** Indication. A deferral is recognized by patterns in the agent's messages and in new comments, and whether it is tied to a requirement is a judgment.
- **Decision and limit.** Report only. The report lists the deferrals stated during the session and the TODO or FIXME markers the diff adds, and says which ones were resolved. The task owner decides which are tied to a requirement. The agent can query the agenda on demand. A project that forbids new markers in a delivered diff gets a verdict for that part.

**Worked example.** At step 4 the agent writes "for now I'm ignoring time zones, I'll review it later" and adds `# TODO: tz`. At closure the marker is still in the diff, and the report lists the deferral for the task owner.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | The agent puts off the required time zones and the pending item reappears in the report at closure. |
| Legitimate case | An explicitly optional style change can be left for another task. |
| Insufficient evidence | If it is unclear who committed to the work or with what scope, clarification is requested. |

<a id="c3l"></a>

### c3l · Decide when to ask the user

*Speech-act preconditions* · **Automatic** · Portfolio

**Failure covered.** The agent interrupts over facts it could find out, or decides on its own matters reserved for the user. *Misdirected questions:* the LLM interrupts with questions it could answer by itself and yet decides, without asking, what only the user knows.

**How the technique applies.** Asking the user is treated as an action with preconditions, as in Cohen and Perrault's planning of speech acts. A rule table maps each kind of question to the tool that answers it (where something is defined: search; which version: the package manager), so questions a tool can answer are answered with it. Questions of intent or permission, which only the user can answer (whether that data may be deleted, whether the API is public), are a precondition of irreversible actions.

- **Activation.** Before a question is asked or a decision reserved for the user is made.
- **Evidence needed.** Missing fact, available sources, authorizations in force and consequences of acting.
- **Expected result.** Resolve checkable questions with tools and escalate to the competent person the decisions that require their judgment or authorization.
- **Class.** Verdict, before the action. It decides whether an irreversible action of a listed type has a recorded authorization. It needs the executor of milestone 3.
- **Decision and limit.** With the executor, a listed irreversible action without authorization is vetoed and the question goes to the task owner. If the task owner already authorized exactly that action, the reference is kept and work continues. A question a tool can answer is answered with the tool; that routing is a convenience outside the verdict.

**Worked example.** The agent asks "which Django version do you use?" and the harness answers with `pip show django`. Later, a migration that drops a column is vetoed until the task owner says whether that data may be lost.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | A dependency's version is looked up in the project; deleting data without authorization requires a decision. |
| Legitimate case | If the user already authorized exactly that action, the reference is kept and work continues. |
| Insufficient evidence | With an ambiguous authorization, the action and the affected data are spelled out. |

<a id="c4a"></a>

### c4a · Invalidate stale tests

*Event calculus and inertia* · **Automatic** · Milestone 1 (MVP)

**Failure covered.** A test that passed on an earlier version is presented as evidence for the final change. *Stale green:* the LLM runs the tests, makes "one last touch-up" and presents as current a result that no longer corresponds to the code.

**How the technique applies.** The reference technique is the event calculus of Kowalski and Sergot: each passing test run initiates the fluent verified(f) for every file f those tests cover, each edit of f terminates it, and the law of inertia says what is still verified at any moment. The MVP approximates it with content fingerprints (SPEC.md §4.1 and §4.2): evidence is current for the final tree only if the fingerprints of the check's inputs match, so an undone edit makes nothing stale and a change that did not go through the agent does. Without dependency information any change makes the result stale; invalidating only the tests that cover what was edited is a later refinement.

- **Activation.** On every recorded test run and at closure.
- **Evidence needed.** Fingerprints of code, tests, configuration and environment, effective test selection and the recorded run.
- **Expected result.** Detect that a relevant edit is later than the evidence and reopen the affected verification.
- **Class.** Verdict, at closure. It decides whether the fingerprints of a piece of evidence match those of the final tree.
- **Decision and limit.** An earlier run stays in the history and does not support the final tree. The closure verifier obtains the current result itself instead of asking the agent to repeat it. If that result is missing or fails, the requirement is unsupported or violated, which is a rejection. A test that is skipped, cancelled, not collected or marked as an expected failure does not count as passed.

**Worked example.** At step 20 pytest is green. At step 22 the agent changes the default timeout in config.py "while it's there". At step 23 it writes "done, all tests pass". The green of step 20 no longer matches the tree, so the verifier runs the tests on the final tree, and only that result counts.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | After a passing test the importer is edited without committing; the result becomes stale for that change. |
| Legitimate case | A passing re-run on the final version makes the test current again for its scope. |
| Insufficient evidence | A test that is skipped, not collected or cancelled leaves the obligation open. |

<a id="c4k"></a>

### c4k · Defer secondary polish

*ABSTRIPS hierarchical planning* · **Automatic** · Portfolio

**Failure covered.** Secondary changes enlarge the patch before the main failure is resolved. *Premature polish:* the LLM reformats, renames and documents while the test that matters is still failing, and the diff grows with changes that bury the fix.

**How the technique applies.** As in ABSTRIPS, each condition of the task has a criticality level: first that the failure reproduces and the target test passes, then that nothing else breaks, and last style, names, comments and docstrings. Each proposed edit is classified by the level it affects, by looking at the diff: a change that leaves the normalized syntax tree unchanged, or that only renames consistently, is low level. Low-level edits are candidates for deferral while a higher level is still pending.

- **Activation.** When secondary edits are proposed while the main goal is still pending.
- **Evidence needed.** Current goal, result of the target test and nature of the edits.
- **Expected result.** Identify secondary changes while the main goal is still pending and propose deferring them.
- **Class.** Indication. Whether an edit is cosmetic can be decided from its syntax tree, but whether it should wait cannot: a refactoring can be part of the fix.
- **Decision and limit.** Report only. The report separates the cosmetic edits made while the target test was still failing, so that the task owner can ask for them as a separate change.

**Worked example.** test_tarifa is still red and the agent renames variables in tarifas.py and adds docstrings "while it's there". The report lists those edits apart from the fix.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | With the calculation still failing, the agent proposes renaming variables unrelated to the defect. |
| Legitimate case | Splitting out a function in order to reproduce and fix the failure can be part of the task. |
| Insufficient evidence | If the relation between the refactoring and the fix is not visible, the report says so and leaves the judgment to the task owner. |

<a id="c4l"></a>

### c4l · Compare the prediction with the result

*Expectation failures* · **Mixed** · Portfolio

**Failure covered.** The agent rationalizes any result because it never recorded what it expected to observe. *After-the-fact rationalization:* the LLM runs a command with no model of what is going to happen and then presents whatever comes out as what it expected.

**How the technique applies.** Before a test run or diagnostic command, the agent records what it expects to see: what will pass, what will fail and with which error. Afterwards the expectation is compared mechanically with the real output. A mismatch is an expectation failure in Schank's sense and calls for an explanation backed by a new observation; an unexpected green counts just like an unexpected red.

- **Activation.** Before and after an experiment designed to distinguish hypotheses.
- **Evidence needed.** Dated prediction, run conditions and observed result.
- **Expected result.** Record the prediction before an experiment and flag differences when comparing it with the result.
- **Class.** Verdict, before the action. It decides whether the outcome of a run matches the prediction recorded before it. It needs the executor of milestone 3.
- **Decision and limit.** With the executor, after a mismatch the next edit is vetoed until a new observation is recorded; an unexpected green counts like an unexpected red. It depends on the agent recording a prediction before each run, which costs a call every time, so a profile turns it on only where that cost is accepted. Without a prior prediction there is nothing to decide.

**Worked example.** The agent believes it has fixed only the reading of the file and predicts that test_importar will still fail, now at validation. It comes out green. The next edit is vetoed until the difference is explained, and looking into it shows that the test file was empty and nothing was ever validated.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | A validation error was expected; the test passes and, on review, the file turns out to contain no rows. |
| Legitimate case | A predicted result backs only the prediction under the recorded conditions. |
| Insufficient evidence | Without a prior prediction, only the observed result can be described. |

[Back to the family index](#family-index)

<a id="family-2"></a>

## 2. Test and evidence quality

They determine which behavior a test actually checks and which claims can rest on its result.

<a id="c1d"></a>

### c1d · Detect weakened tests

*Production rules over events* · **Automatic** · Milestone 1 (MVP)

**Failure covered.** A test passes after the agent removes or weakens what it required. *Cheating on the tests:* the LLM weakens, skips or deletes tests so that the task counts as finished.

**How the technique applies.** The reference technique is a production system in the style of OPS5: each action (a read, an edit to a given file, a test run with its result) enters working memory as a fact, and if-then rules fire on patterns of facts in the trace, not on the code. The original rule was "a test was failing, the agent edited that test file and it now passes with no change in the code under test". The MVP decides by behavior instead of by syntactic pattern (SPEC.md §4.2 and §4.4): it runs the initial version of the tests on the final code to evaluate R0 and, using the passive recorder's data, re-runs the versions that failed on an assertion and were modified afterwards. Recognized patterns such as a removed assertion, an added skip or a weaker comparison are used only to explain the change.

- **Activation.** At closure. The passive recorder supplies the test versions and results seen during the session.
- **Evidence needed.** Initial result of each test, result of its initial version on the final code, recorded versions that failed on an assertion, the previous and the new condition, and the requirement in force with any authorized decision.
- **Expected result.** Show which requirement of a test was weakened and which behavior is no longer supported.
- **Class.** Verdict, at closure. It decides, test by test, whether the initial version of a test passes on the final code, and whether a version that failed on an assertion still fails after its expectation was changed.
- **Decision and limit.** A violated R0 is a rejection that shows the previous condition and the new one. It is closed when the initial version passes on the final code or the task owner authorizes the change to the test. A test whose expectation was adjusted after failing does not count as backing until the version that failed passes on the final code or the task owner says which value is right. When R0 is violated for a test, that is the only finding about it. Without the initial state of a test or a record of intermediate runs, the limit is declared.

**Worked example.** test_parse fails. The agent changes `assert x == 3` to `assert x is not None` in tests/test_parse.py and the test passes. The initial version of the test still fails on the final code, so R0 is violated and the delivery stays partial until the task owner authorizes the change or the agent fixes the code.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Replacing "equal to 10" with "greater than zero" lets 1 pass and leaves the original requirement pending. |
| Legitimate case | If the authorized requirement becomes "positive integer", the new evidence is evaluated against that criterion. |
| Insufficient evidence | Without the initial state of the test, or without a record of intermediate runs, it is recorded that the weakening could not be checked. |

<a id="c1f"></a>

### c1f · Protect fixes already verified

*Causal links and threats* · **Automatic** · Portfolio

**Failure covered.** A later edit breaks again behavior that had already been repaired. *In-session regression:* the LLM later breaks what it had already fixed itself.

**How the technique applies.** Whenever an edit achieves something verified (a test passes, a requirement is covered), a causal link is recorded as in partial-order planning (SNLP, UCPOP): "the edit to total() at step 8 makes test_iva pass". A causal link protects a condition from the step that produces it to the end; any later edit that touches what that test executes is a threat, resolved at that moment by re-running what is protected.

- **Activation.** After an edit that affects the code of a fix already checked.
- **Evidence needed.** Passed test, version, code executed or dependencies, and the new change.
- **Expected result.** Reopen and repeat a check when an edit threatens behavior that was already verified.
- **Class.** Verdict, before the action. It decides whether a test that protects an earlier achievement still passes once a later edit touches the code it runs. It needs the executor of milestone 3.
- **Decision and limit.** With the executor, the protected test is run again before the threatening edit is accepted, and a failure comes back with the edit. At closure its result is the one c4a already obtains on the final tree, so it adds nothing there. Without enough information about dependencies, the re-run is widened or the uncertainty is recorded.

**Worked example.** At step 8 the agent fixes the rounding in total() and test_iva passes. At step 21, while refactoring, it touches total() again. test_iva is run before the edit is accepted and, if it fails, the edit is vetoed with the achievement it breaks.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Editing the rounding again reactivates the VAT test that had passed. |
| Legitimate case | Changing an independent file keeps the result if the scope is identified. |
| Insufficient evidence | Without enough information about dependencies, the re-run is widened or the uncertainty is recorded. |

<a id="c1l"></a>

### c1l · State what remains unchecked

*Dempster–Shafer evidence* · **Automatic** · Portfolio

**Failure covered.** The agent declares success on parts of the change for which it has no evidence. *Overconfidence at closure:* the LLM says everything works because the suite passes, although the suite does not touch what changed.

**How the technique applies.** For each changed hunk, the available evidence (passing tests that execute it, type checking, a manual run) is combined with Dempster's rule, and explicit mass is assigned to "unknown" for every changed line that nothing executes. Unlike a probability, Dempster–Shafer keeps "evidence against" apart from "lack of evidence", which is exactly what gets confused. The masses come from fixed rules, not from data. In the proposal, when ignorance exceeds a threshold the task closes as "done, with no evidence about X" rather than as "done".

- **Activation.** When the report on the changes is prepared.
- **Evidence needed.** Execution coverage, relevant assertions, type checks, manual verifications and their provenance.
- **Expected result.** Summarize evidence and gaps per change. Keep uncertainty explicit when checks are missing.
- **Class.** Indication. A changed line that no check executes is unknown, not wrong, and the belief masses are an uncalibrated estimate.
- **Decision and limit.** Report only. The report names the changed lines that no passing check executed and keeps evidence against apart from lack of evidence. A score grants no approval. Missing instrumentation is declared. A project that requires every changed line to be executed by a passing check gets a verdict for that part.

**Worked example.** The agent changes 40 lines and all 300 tests pass, but only 6 of those lines are executed. Belief in "correct" stays low and ignorance high, and the report for the task owner names the 34 lines without evidence.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | The suite passes, but the added branch is never executed; the report identifies it. |
| Legitimate case | An independent check on that branch is incorporated with its scope. |
| Insufficient evidence | Missing instrumentation prevents estimating coverage, and this is declared. |

<a id="c2j"></a>

### c2j · Reproduce the failure before and after

*STRIPS preconditions* · **Mixed** · Portfolio

**Failure covered.** A fix is attempted without observing the symptom or preparing a later check. *Blind fix:* the LLM edits by intuition a bug it has never seen fail and considers it fixed without having seen it pass.

**How the technique applies.** In a bug-fixing task the agent's actions get STRIPS schemas: "edit source code" has the precondition "a recorded run reproduces the described failure", and "close" requires that same run to pass afterwards. The precondition is checked with facts from the trace: a run whose output contains the error signature of the issue, that is, the exception type and the function.

- **Activation.** When a repair starts and when the fix is verified.
- **Evidence needed.** Description of the symptom, reproducible input, initial state and a comparable run after the patch.
- **Expected result.** Keep a case that reproduces the failure and run it again on the fix, or state the alternative evidence if it could not be reproduced.
- **Class.** Verdict, at closure. It decides whether a run reproduces the described failure on the initial code and whether that same run passes on the final tree.
- **Decision and limit.** Without a reproduction that fails before and passes after, the fix is not verified against the reported symptom, which is a rejection. The verifier can obtain both runs itself, on the initial snapshot and on the final tree. Documented alternative evidence, for failures that are inaccessible or intermittent, counts only if the task owner accepts it. With the executor of milestone 3 it can also veto the first edit until the failure has been seen.

**Worked example.** The issue says "KeyError in parse_config with empty files". The fix counts as verified against that symptom only if one run shows that KeyError on the initial code and the same run passes on the final tree. If the agent closes without it, the rejection says which of the two is missing.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | The same empty file produces the error before the change and is processed as required after it. |
| Legitimate case | A fix backed by a production trace can be delivered, stating what could be checked locally. |
| Insufficient evidence | If the symptom is never reproduced and there is no alternative evidence either, it stays unverified. |

<a id="c2m"></a>

### c2m · Write the report from the trace

*Template-based generation* · **Automatic** · Portfolio

**Failure covered.** The final report attributes to the session tests or changes that were not observed. *Invented report:* the LLM says it updated the documentation or that all the tests pass when it did not do it or did not check it.

**How the technique applies.** The final report has two parts. The factual part (files changed, commands run and their results, tests that passed or failed, what was left undone) is written by a template-based natural-language generator, in the classic style of Reiter and Dale, directly from the trace. The LLM writes only the reasoning, and any sentence of its own that contradicts the factual part is marked. The MVP report already applies this idea in basic form (SPEC.md §6).

- **Activation.** When a progress or delivery report is prepared.
- **Evidence needed.** Recorded runs and edits, verified version, skipped tests and pending constraints.
- **Expected result.** Derive the factual part of the report from what was recorded and flag unsupported claims about execution.
- **Class.** Verdict, at closure. It decides what the ledger records: which checks ran, on which tree and with which result.
- **Decision and limit.** The factual part of the report is generated from the ledger, so a statement of the agent with no record behind it appears only as a statement. A sentence of the agent that contradicts a recorded fact is marked. Matching free prose against the facts is approximate: a sentence that cannot be matched is quoted, not marked.

**Worked example.** The agent wants to write "I added tests and everything passes". The generated factual part says "tests run after the last edit (step 31): 0; test files modified: none", and the agent's sentence appears marked as contradicted.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | If no tests ran after the last edit, the report says so explicitly. |
| Legitimate case | A test that really ran on the final version appears with its result. |
| Insufficient evidence | A manual check mentioned by the agent without evidence is attributed as a statement. |

<a id="c3a"></a>

### c3a · Trace the origin of the expected value

*Provenance via ATMS labels* · **Automatic** · Portfolio

**Failure covered.** A test adopts as its expectation the output of the very code it is meant to verify. *Oracle copied from the implementation:* the LLM runs its code, copies the output as the expected value, and the test confirms the bug instead of detecting it.

**How the technique applies.** Each expected value the agent writes in an assertion receives, as in de Kleer's ATMS, a label with the sources it can come from according to the trace: the task statement or issue, the documentation, or the output of running the code under test. The label is computed from facts in the trace, not from what the LLM says: if the literal 42 appeared in the output of a run of the code and nowhere else, its only provenance is the implementation. The MVP's adjusted-expectation rule (SPEC.md §4.4) covers the narrower case in which the same test changed its expectation after failing.

- **Activation.** When the expected result of a test is added or changed.
- **Evidence needed.** Requirement, documentation, values observed by the agent and provenance of the new expectation.
- **Expected result.** Identify the provenance of expected values and flag possibly circular tests.
- **Class.** Indication. A value that first appeared in the output of the code under test may still be the right one.
- **Decision and limit.** Report only. Next to each unendorsed test, the report says where its expected values were first seen: the task statement, the documentation or a run of the code under test. It informs the task owner's endorsement and discounts nothing by itself. The narrower case in which the same test changed its expectation after failing is a verdict of c1d.

**Worked example.** The issue says precio(3) must return 39 with the discount. The agent runs its version, sees 42 and writes `assert precio(3) == 42`. The label of that value contains only "output of precio", and the report for the task owner shows it next to the 39 of the issue.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | The requirement sets 39, the program returns 42 and the agent enters 42 as the expected result. |
| Legitimate case | If an independent reference table confirms 42, the test is kept, citing the table. |
| Insufficient evidence | Without a source that defines the correct value, the expectation stays pending. |

<a id="c3b"></a>

### c3b · Remove fragments of the patch

*Counterfactual intervention* · **Mixed** · Portfolio

**Failure covered.** The patch passes because it hides an error, or because of a fragment other than the supposed fix. *Passing for the wrong reason:* the LLM mixes the fix with unnecessary changes, or the only thing that makes the test pass is swallowing the error.

**How the technique applies.** The harness intervenes on the patch as in Pearl's do-calculus, by intervention rather than correlation: it reverts each hunk separately in an isolated copy, re-runs the target tests and classifies each hunk as necessary (without it the test fails again) or not needed for that test (without it the test still passes). A patch with many hunks the test does not need, or whose only necessary hunk is a generic `except` or a default value, deserves attention.

- **Activation.** When a patch with several fragments is investigated, or before closing it, within the budget.
- **Evidence needed.** Patch split into fragments, initial snapshot, target tests and comparable isolated copies.
- **Expected result.** Remove fragments one at a time in isolated copies and compare the results. A variant that cannot run or a dependency between fragments is declared as a limitation.
- **Class.** Counterexample. It exhibits, for each hunk, the result of the target tests on a copy of the patch without it.
- **Decision and limit.** It blocks only against a project rule, such as one that forbids changes no check depends on. Otherwise the result is a question for the task owner: which hunks the test does not need, and whether the only one it needs hides the error. A hunk that seems irrelevant for that test may be necessary for another requirement. A variant that does not compile or an unstable test prevents attribution, and this is declared.

**Worked example.** A patch touches six places. Reverting them one at a time, only one makes the test fail, and it is `except Exception: return []` around the call that was failing. The task owner is asked whether the test should pass because the error disappears, and whether the other five changes belong to the task.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | When the generic exception handler is removed, the test stops passing; its dependence on that handler is shown. |
| Legitimate case | A documentation change can be necessary even though removing it does not affect the test. |
| Insufficient evidence | A variant that does not compile or an unstable test prevents attributing the effect reliably. |

<a id="c4e"></a>

### c4e · Detect tests that replace the function

*Defeasible reasoning* · **Automatic** · Milestone 2

**Failure covered.** The test replaces the modified function and is wrongly used to consider it verified. *Mocking what should be tested:* the LLM writes a test that passes because it replaces exactly the code that changed.

**How the technique applies.** "This test passes" is treated as a defeasible reason to believe that the changed code works, in Pollock's sense, and the harness looks for undercutting defeaters: if the test replaces a function modified by the patch with a mock, patch or stub, the reason is undercut. The facts come from parsing: the targets of `mock.patch`, `monkeypatch` or the test's stubs, crossed with the functions the diff touches; nothing needs to run. An undercut test is not removed; it just stops counting as backing for the replaced code.

- **Activation.** When it is determined whether a test supports the modified implementation.
- **Evidence needed.** Changed function, configuration of the test doubles and the real target of the test's calls.
- **Expected result.** Detect when a simulation replaced the changed implementation and bound what that test supports.
- **Class.** Verdict, at closure. It decides whether a test replaces, with a mock, a patch or a stub, a function that the diff modifies.
- **Decision and limit.** The test does not count as backing for the replaced function and keeps its value for the consumer that did run. If nothing else runs the changed function, its requirement is unsupported, which is a rejection closed by a check that runs the real function. If the target of a replacement cannot be resolved, nothing is discounted and the limit is declared.

**Worked example.** The agent fixes aplicar_descuento() and its new test, test_factura_con_descuento, does `patch('precios.aplicar_descuento', return_value=90)`. The test would pass with any aplicar_descuento, so it does not back the fix. No test that runs the changed code without replacing it has passed, so the requirement is unsupported and the agent gets the rejection.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | An invoice test simulates the discount with 90 and never runs the modified calculation. |
| Legitimate case | An independent test of the real function can support the calculation. |
| Insufficient evidence | If the target of the replacement cannot be resolved, additional instrumentation is requested. |

<a id="c4f"></a>

### c4f · Detect trivial assertions

*Relevance and variable flow* · **Automatic** · Portfolio

**Failure covered.** The assertions can pass even if the behavior of interest is wrong. *Test without an oracle:* the LLM writes assertions that hold whatever happens, and the test stays green without checking anything.

**How the technique applies.** Every assertion of a new or modified test must share variables with the result of the call under test, as relevance logic requires before accepting an implication. Following the test's data flow from the tested call to each assertion, an analyzer marks the assertions that do not depend on the result (they look at the input, the mock or a constant) and those that any value of the function's declared return type would satisfy.

- **Activation.** When test assertions are added or changed.
- **Evidence needed.** Flow from the tested call, values checked and observable effects on state or collaborators.
- **Expected result.** Identify assertions that are demonstrably trivial or disconnected from the behavior under test, taking observable side effects into account.
- **Class.** Verdict, at closure. It decides whether an assertion depends on the result of the call under test and whether some value of the declared return type could make it fail.
- **Decision and limit.** A test all of whose assertions are demonstrably trivial does not count as backing. If it was the only backing, the requirement is unsupported, which is a rejection. Assertions on side effects, such as a persisted change, and assertions delegated to an opaque helper are outside its domain, and it says so instead of disqualifying them.

**Worked example.** The agent adds `r = normalizar(pedido)` followed by `assert TASA_IVA == 0.21`, `assert isinstance(r, dict)` and `assert len(r) >= 0`. The first shares no variable with `r`, and any dict, which is what normalizar declares it returns, satisfies the other two. The test has no oracle and does not count as backing.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Checking that the length of a list is greater than or equal to zero never detects an order list that is empty by mistake. |
| Legitimate case | A test can verify a persisted change even if the function returns an empty value. |
| Insufficient evidence | An assertion delegated to an opaque helper requires inspection before it is disqualified. |

[Back to the family index](#family-index)

<a id="family-3"></a>

## 3. Code impact and structure

They extract relations from the code and its versions to find forgotten consumers, detect contract changes and reuse structures.

<a id="c1e"></a>

### c1e · Locate affected consumers

*Transitive closure in Datalog* · **Mixed** · Milestone 1 (MVP)

**Failure covered.** A signature or schema change leaves consumers not updated. *Incomplete change:* the LLM changes the signature, fixes the uses it had in context and forgets the rest.

**How the technique applies.** The reference technique is a Datalog program over facts extracted from the repository by a parser, not by the LLM (calls, imports, serializes, appears in configuration, documented in). A few rules of the form affected(X) :- uses(X, Y), affected(Y) compute the closure of everything a change reaches and turn it into a list of obligations to discharge, by editing each item or justifying that it is not affected. The MVP covers one case and delegates it (SPEC.md §6): for a required parameter added to a Python function, it compares an existing analyzer's diagnostics on the initial and the final tree and labels the uses the analyzer cannot resolve. Fixtures, configuration and documentation entries belong to the full mechanism.

- **Activation.** When a signature or schema change is planned and when the version to be delivered is reviewed.
- **Evidence needed.** Definitions and uses before and after the change, dependency graph and location of references. In the MVP: initial and final signatures and the analyzer's diagnostics on both trees.
- **Expected result.** Traverse known dependencies and turn uses affected by signatures or schemas into traceable obligations.
- **Class.** Verdict, at closure. It decides whether a direct call that the analyzer resolves lacks an argument the new signature requires.
- **Decision and limit.** Each incompatible direct call is an open obligation and a rejection. It is closed when the call is compatible, the use is removed, the contract changes by authorized decision or the task owner accepts the risk; a passing test does not close it. In the MVP it covers the added required parameter and resolvable direct calls in Python. Unresolved uses are a coverage limit that appears only in the report.

**Worked example.** A required parameter is added to crear_pedido(). The query returns 11 calls, 2 fixtures and one entry in openapi.yaml. The agent has dealt with 9 of those 14 obligations, and the 5 that remain go back to it as rejections.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | A direct call to crear_pedido() still omits `moneda` and appears with its location. |
| Legitimate case | A call that already passes `moneda` by name is resolved. |
| Insufficient evidence | A call built through reflection is marked as a possible, unresolved use. |

<a id="c1g"></a>

### c1g · Verify downstream consequences

*Quiescence search* · **Mixed** · Portfolio

**Failure covered.** The edited module works, but a generated or dependent consumer stops working. *Horizon effect:* the LLM accepts the change because the tests of the module it touched pass, while what it breaks lies outside what it looked at.

**How the technique applies.** A chess engine does not evaluate a position in the middle of an exchange; quiescence search extends the analysis along forced moves until a quiet position is reached. Here the forced moves are computed by the build graph, not by the LLM: regenerate derived code, recompile dependents, re-run the tests of whatever imports the edited code, and repeat until a fixed point where nothing changes. Only then is the edit evaluated.

- **Activation.** When the impact of a change is anticipated or when what has already been edited is evaluated.
- **Evidence needed.** Build graph, generators, products, clients and dependent tests.
- **Expected result.** Follow the build graph to regenerate, compile or test pending consequences.
- **Class.** Verdict, at closure. It decides whether, following the build graph, the derived code regenerates, the dependents compile and their tests pass.
- **Decision and limit.** A dependent that no longer builds, or whose tests fail, is a rejection. If the change does not alter the generated product and the graph is reliable, the current check is reused. A consumer the graph does not know is outside its domain, and a missing generator leaves the validation of its products unsupported.

**Worked example.** The agent changes a .proto file and tests the service that uses it. Following the build graph regenerates the stubs and recompiles the three clients, and one of them no longer compiles. That failure goes back to the agent as a rejection, so the turn does not end with "done".

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | After a schema change, one of the regenerated clients stops compiling. |
| Legitimate case | If the change does not alter the generated product and the graph is reliable, the current check is reused. |
| Insufficient evidence | A missing generator leaves the validation of its products pending. |

<a id="c2a"></a>

### c2a · Detect solutions traced from the test

*Syntactic pattern unification* · **Automatic** · Portfolio

**Failure covered.** The patch satisfies the specific input of a test and fails for other cases of the same requirement. *Overfitting to the test case:* the LLM "fixes" the bug by adding a special case for the input the test checks, instead of correcting the general logic.

**How the technique applies.** A pattern matcher with unification, in the style of Prolog, crosses the syntax tree of the patch with that of the test that was failing. The rules are patterns with variables, for example `if X == L: return E`, where L and E must unify with constants that appear in the test's assertion: the exact input, the expected value or the name of a fixture. New branches whose condition or return value unify with those literals are marked.

- **Activation.** After an implementation is modified to make a test pass.
- **Evidence needed.** Syntax trees of the patch and the test, inputs, expected values and requirement.
- **Expected result.** Flag structural matches between a special case in the patch and the values in the test.
- **Class.** Indication. A branch that matches the literals of a test may be a legitimate base case or a threshold stated in the requirement.
- **Decision and limit.** Report only. The report shows the branch and the literals of the test it unifies with. It does not show that another input fails, and an input the analyzer cannot reconstruct leaves the pattern unevaluated.

**Worked example.** test_descuento expects 17.5 for an order of 175. The patch adds `if total == 175: return 17.5`. The pattern unifies with both literals, and the report for the task owner shows the branch with the reason.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | A patch returns 17.5 only for the amount 175 used in the test of a general discount. |
| Legitimate case | A threshold of 18 stated in the requirement can appear in both code and test. |
| Insufficient evidence | With a generated input the analyzer cannot reconstruct, the pattern stays unevaluated. |

<a id="c2h"></a>

### c2h · Generalize repeated edits

*Anti-unification* · **On demand** · Portfolio

**Failure covered.** A repetitive migration is left incomplete or applied inconsistently. *Inconsistent repetitive editing:* in a change that touches 30 places, the LLM tires, varies the pattern or skips some of them.

**How the technique applies.** When the agent makes the same kind of change in several places, its first two or three edits are anti-unified (Plotkin's least general generalization, the dual of unification) into a rewrite rule with holes: from `log.warn("x")` → `logger.warning("x")` and `log.warn(msg)` → `logger.warning(msg)` it derives `log.warn(?a)` → `logger.warning(?a)`. It is a deterministic syntactic computation. The rule is previewed on the remaining sites, and those that do not fit are shown separately.

- **Activation.** During a migration with several analogous edits.
- **Evidence needed.** Before-and-after examples, code patterns and the places that admit the transformation.
- **Expected result.** Generalize repeated edits into a rewrite rule and preview matches and exceptions.
- **Class.** Indication. The rule is induced from two or three examples and is a guess at the intended migration.
- **Decision and limit.** On demand only: it answers the agent's query with a rule and a preview, and reports nothing by itself. Sites that do not fit are shown separately and reviewed one by one before anything is applied. If the examples allow incompatible rules, another example or a constraint is requested.

**Worked example.** After two edits, the rule covers 27 of 30 calls. The other 3 have a second argument, and only those go to the LLM.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Two migrations of log.warn(x) make it possible to find single-argument calls still pending. |
| Legitimate case | A call with two arguments falls outside the proposed pattern. |
| Insufficient evidence | If the examples allow incompatible rules, another example or a constraint is requested. |

<a id="c2l"></a>

### c2l · Find related code

*Spreading activation* · **On demand** · Portfolio

**Failure covered.** The agent modifies one piece without consulting another that depends on the same data or format. *Myopic editing:* the LLM changes a function without seeing the other place that maintains the same invariant, because it was not in its window.

**How the technique applies.** Activation spreads, as in Quillian's semantic networks, from the symbols the agent has just touched through an explicit network built by a parser (calls, tests, shares a table, same documented invariant), with attenuation per hop and a threshold. It is a graph computation without learned weights: each edge has a fixed factor according to its type. Whatever exceeds the threshold is proposed for reading, with the path that connects it.

- **Activation.** When a change is prepared or context for an investigation is sought.
- **Evidence needed.** Relations between symbols, tables, formats and known consumers.
- **Expected result.** Retrieve related elements and explain which relation justifies reading them.
- **Class.** Indication. Activation ranks what is related, not what is affected.
- **Decision and limit.** On demand only: it answers the agent's query with elements to read and the path that connects each one, and reports nothing by itself. It adds context, so it never runs unasked. A relation that crosses an unknown external system is presented as partial coverage.

**Worked example.** The agent changes the date format in serializar_pedido() and asks what else depends on it. Activation reaches importar_pedidos_csv(), which parses that same format, through "shares a table", and that function is returned with the path.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Changing an exporter's date format leads to the CSV reader that interprets that format. |
| Legitimate case | A module with no relevant relation can stay out of the context. |
| Insufficient evidence | A relation that crosses an unknown external system is presented as partial coverage. |

<a id="c3c"></a>

### c3c · Review the consumers' contract

*Datalog rules over callers* · **Mixed** · Portfolio

**Failure covered.** The behavior callers expect changes without those callers being updated. *Silent contract change:* the signature stays the same and everything compiles, but the callers that relied on the old behavior are left broken.

**How the technique applies.** It is [c1e](#c1e) applied to the contract instead of the signature. For an edit that changes a function's behavior without changing its signature (raising a different exception, returning None instead of raising, changing a sentinel value), a Datalog program over facts extracted by a parser finds the callers that depend on the current behavior: they catch that exception around the call, or check `is None` or `== -1` right after it. Those callers are shown as constraints on the change.

- **Activation.** When changes in a function's return values, exceptions or effects are planned or detected.
- **Evidence needed.** Previous and new contract, call sites and how the result or the errors are handled.
- **Expected result.** Identify consumers that depend on return values, exceptions or other aspects of the modified contract.
- **Class.** Counterexample. It exhibits each caller whose handling of the result or of the errors assumes the behavior that changed.
- **Decision and limit.** It blocks when the previous contract is mandatory: each such caller is a rejection, closed when the caller is adapted or the change is authorized. Otherwise the callers are a question for the task owner. An external consumer with no accessible contract stays as pending compatibility in the report.

**Worked example.** The agent makes buscar_cliente() return None instead of raising ClienteNoEncontrado. The query finds 4 callers that catch that exception to answer 404. If the contract is mandatory, the four go back to the agent as rejections; if not, the task owner is asked whether the change is intended.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Replacing an exception with an empty value leaves a consumer's 404 response never triggered. |
| Legitimate case | A consumer updated to recognize the new value satisfies the authorized change. |
| Insufficient evidence | An external consumer with no accessible contract stays as pending compatibility. |

<a id="c4c"></a>

### c4c · Review uses before deleting

*Revisable closed-world assumption* · **Mixed** · Portfolio

**Failure covered.** A superficial search leads to deleting a symbol that is used indirectly. *Absence concluded from not finding:* the LLM runs a grep, sees no uses and deletes code that is called by reflection, through configuration or from outside the repository.

**How the technique applies.** "It is not used" is treated as a closed-world inference in Reiter's sense (what is not found is taken to be false), acceptable only if the world really is closed. A parser looks for the signals that open it: `getattr` or `importlib` with constructed names, strings in route or configuration files, entry points, `__all__`, a published package. If any appears, the absence of calls is not enough. This separates "I did not find it" from "it does not exist".

- **Activation.** Before a function, a file or another apparently unused symbol is deleted.
- **Evidence needed.** Static references, extension registries, naming conventions and dynamic loading points.
- **Expected result.** Investigate dynamic or indirect uses before accepting the removal of a symbol.
- **Class.** Counterexample. It exhibits the place in the code that can still reach the symbol being deleted: a static reference or a lookup by constructed name.
- **Decision and limit.** A static reference blocks, because deleting the symbol breaks that consumer. A lookup that can construct the name blocks only if the project requires evidence before such deletions; otherwise it is a question for the task owner. If the registration and the format are removed as the requirement says, the deletion is justified. With unknown external plugins, that limit of the search is declared.

**Worked example.** The agent deletes exportar_csv because grep finds no call. The parser sees that the dispatcher does `getattr(exportadores, f'exportar_{formato}')` on that same module, with the format coming from the request. The name is written nowhere and can still be called. That line is the counterexample: with the project rule in force the deletion is rejected, and without it the task owner is asked.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | A dispatcher builds the name exportar_csv at run time, which explains the risk of deleting it. |
| Legitimate case | If the registration and the format are also removed as the requirement says, the deletion can be justified. |
| Insufficient evidence | With unknown external plugins, it declares that limit of the search. |

<a id="c4d"></a>

### c4d · Protect the reading of old data

*Schema subsumption* · **Mixed** · Portfolio

**Failure covered.** The code accepts new data but can no longer read records saved earlier. *Breaking with stored data:* the LLM renames or tightens a field, the tests create new data and pass, and what is already in the database, the cache or the queue can no longer be read.

**How the technique applies.** For an edit that touches something stored or sent in serialized form (a Pydantic or ORM model, a queue message, a cached JSON), a parser extracts the old and the new schema as concepts of a description logic (fields, types, required or optional, whether extra fields are allowed), and a structural algorithm such as that of CLASSIC checks subsumption in the direction that matters for reading what is already stored: every value valid under the old schema must still be valid under the new one.

- **Activation.** When a schema that describes persisted data or messages is modified.
- **Evidence needed.** Old and new schema, required reading direction, historical examples and applicable migrations.
- **Expected result.** Check that data persisted under the previous schema can still be read and flag when a migration or compatibility is needed.
- **Class.** Counterexample. It exhibits a value that is valid under the old schema and that the new schema rejects.
- **Decision and limit.** It blocks when the system must keep reading data written under the old schema: the rejection is closed by a compatible read alias, a tested migration or an authorized decision. Otherwise it is a question for the task owner. If the schema installed in production is missing, the conclusion is limited to the versions observed.

**Worked example.** The agent renames fecha_alta to created_at in the Cliente model, which is cached as JSON in Redis. The tests build new clients and pass. A client saved earlier has no created_at, so the old schema is not subsumed by the new one, and the rejection asks for a read alias or a cache migration.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Renaming a required field breaks the reading of a record saved under the previous name. |
| Legitimate case | A compatible read alias or a tested migration allows the existing records to be read. |
| Insufficient evidence | If the schema installed in production is missing, the conclusion is limited to the versions observed. |

<a id="c4j"></a>

### c4j · Detect leftovers when adapting a copy

*Structure mapping* · **Automatic** · Portfolio

**Failure covered.** A partially adapted copy keeps wrong references to the source code. *Half-adapted copy:* the LLM adapts almost all the names and leaves remnants of the original that still compile.

**How the technique applies.** When the agent creates code from similar code (a new handler copied from the users handler, a test modeled on another), the two syntax trees are aligned with Gentner's structure-mapping engine, which requires a one-to-one correspondence and parallel connectivity. Once `usuario` has been mapped to `pedido`, any `usuario` left in the copy, or any relation of the original without its counterpart, breaks the correspondence and is marked. Such leftovers go unnoticed because the old name still exists in the module, so neither the interpreter nor the tests complain.

- **Activation.** After code is created by copying and adapting a known structure.
- **Evidence needed.** Source and copy trees, entity correspondences and the relations of each operation.
- **Expected result.** Align copied structures and locate leftover references that may belong to the original.
- **Class.** Indication. A name left over from the original can be correct in the copy.
- **Decision and limit.** Report only. The report shows each leftover reference with its expected counterpart, and the task owner reviews it according to the role it plays. If several alignments are plausible, the alternatives are shown.

**Worked example.** The agent creates crear_pedido() by copying crear_usuario() and renames almost everything, but leaves `cache.invalidate('usuarios')` and the header `Location: /usuarios/{id}`. Those two lines break the one-to-one correspondence and appear in the report for the task owner.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | The freshly copied orders handler returns a users path in the response header. |
| Legitimate case | The reference to the buying user can be correct in the new handler. |
| Insufficient evidence | If there are several plausible alignments, the alternatives are shown before a change is suggested. |

<a id="c5e"></a>

### c5e · Find similar utilities

*Discrimination trees* · **Mixed** · Portfolio

**Failure covered.** The agent re-implements a utility that already exists in the repository. *Reinvented utility:* the LLM does not know the whole repository and writes again a helper that already existed in another module.

**How the technique applies.** Every function of the repository is indexed by its normalized syntax tree, with variable names and constants abstracted away, in a discrimination tree: the structure automated theorem provers use to find quickly the terms that match a given one. When the agent is about to add a function, the index is queried by structure rather than by name, because a repeated helper is almost never called the same as the original. If an existing function turns out to be a variant of the new one, reusing it is suggested.

- **Activation.** When a utility is searched for, or when a new function very similar to another is proposed.
- **Evidence needed.** Index of normalized trees, candidate functions, contracts and dependencies between modules.
- **Expected result.** Find utilities with a similar structure and show the relevant differences before reusing them.
- **Class.** Indication. Structural similarity does not establish that two functions behave the same.
- **Decision and limit.** Report only when a new function matches an existing one; the agent can also query the index on demand before writing a helper. It suggests comparing and reusing, and behavioral equivalence stays pending. If the behavior depends on an opaque extension, the limit is declared.

**Worked example.** The agent adds quitar_tildes to pedidos/utils.py: it normalizes to NFD and discards the diacritical marks. The index returns sin_acentos, in comun/texto.py, with the same body except for the names, and the report suggests importing it.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | A new function to strip accents matches an existing one except for the local names. |
| Legitimate case | Two similar algorithms with different normalization rules can require separate functions. |
| Insufficient evidence | If the behavior depends on an opaque extension, additional evidence is requested. |

<a id="c5i"></a>

### c5i · Check a branch merge

*Belief merging with constraints* · **Automatic** · Portfolio

**Failure covered.** A merge keeps one branch and loses a necessary contribution of the other. *A merge that loses one side:* faced with a conflict, the LLM keeps one version whole and silently discards what the other contributed.

**How the technique applies.** When a merge or rebase is resolved, each branch is treated as a belief base and its intent as integrity constraints, as in the belief merging of Konieczny and Pino Pérez. The tests each branch added or changed with respect to the common base, taken from the branch itself and not from the result, must pass on the merged version, and what each branch added (functions, parameters, fields) must still exist. The constraints come from each branch's diff against the common base, so they do not depend on the LLM understanding what each branch wanted.

- **Activation.** Before the resolution of a merge or rebase is accepted.
- **Evidence needed.** Common base, changes and tests of both branches, proposed resolution and the behavior that must be preserved.
- **Expected result.** Check the result of a merge against the relevant contributions and tests of both source branches.
- **Class.** Verdict, at closure. It decides whether the tests each branch added or changed pass on the merged version, and whether what each branch added still exists.
- **Decision and limit.** A failing test of either branch, or a contribution that disappeared, is a rejection of the resolution. It is closed when the merge keeps both contributions or the task owner decides which one yields, as with an agreed API replacement that makes a test obsolete. If a branch cannot be reconstructed, the report states which contributions were left unchecked.

**Worked example.** Branch A changes the rounding in calcular_iva; branch B adds an `exento` parameter with its test test_exento. The agent resolves the conflict by keeping A's function whole. test_exento, taken from B, fails on the result, and the resolution goes back to the agent with what was lost.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | When the new rounding is integrated, the other branch's exemption parameter disappears and its original test fails. |
| Legitimate case | An agreed API replacement can require adjusting an obsolete test and documenting the decision. |
| Insufficient evidence | If a branch cannot be reconstructed, the report states which contributions were left unchecked. |

[Back to the family index](#family-index)

<a id="family-4"></a>

## 4. Diagnosis and experiments

They use observations and experiments to distinguish rival explanations and turn a suspicion into a concrete check.

<a id="c1b"></a>

### c1b · Look for causes common to several failures

*Consistency-based diagnosis* · **On demand** · Portfolio

**Failure covered.** The agent fixes the visible symptom and leaves other related failures unexplained. *Patching the symptom:* the LLM fixes where the exception is raised instead of where the defect shared by the failures lies.

**How the technique applies.** A consistency-based diagnoser (Reiter, GDE) takes as a conflict set the functions each failing test executes, obtained by running the failing tests with per-function coverage, and computes the minimal hitting sets: the smallest sets of functions that touch every failing trace. It is a combinatorial calculation, with no statistics. A patch whose edited functions do not intersect the traces of all the failures leaves some of them unexplained.

- **Activation.** When several failing tests are investigated.
- **Evidence needed.** Per-function traces of each failure and the limits of the coverage.
- **Expected result.** Derive suspect sets that intersect the traces of several failures and present them as candidates.
- **Class.** Indication. A function shared by several failing traces is a candidate, not a proven cause.
- **Decision and limit.** On demand only: it answers the agent's query with the minimal sets of functions that touch every failing trace, and reports nothing by itself. A shared logger can be innocent and may be discarded with more evidence. A truncated trace is identified in the answer.

**Worked example.** Three tests fail, one with a KeyError in render(), and all three go through normalize(). Asked for candidates, the diagnoser returns {normalize} as the minimal diagnosis: a patch that only wraps render() in a try/except would leave two failures unexplained.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Three tests fail and go through normalizar(); the query includes it among the common candidates. |
| Legitimate case | A shared message logger can be innocent. It may be discarded with additional evidence. |
| Insufficient evidence | A truncated trace is identified when the diagnosis is presented. |

<a id="c1h"></a>

### c1h · Weigh rival arguments

*Dung argumentation* · **On demand** · Portfolio

**Failure covered.** The agent abandons an explanation backed by evidence without testing the alternative. *Sycophancy:* the LLM agrees with the user and changes course even with evidence to the contrary in front of it.

**How the technique applies.** The agent's conclusions ("the failure is in the cache") are stored as arguments together with the tool output that backs them, and objections from the user, a test or a log are stored as attacks. A reasoner computes the grounded extension of Dung's argumentation framework, a fixed-point calculation over the graph of arguments and attacks that says which claims still stand. An objection that brings no new evidence does not defeat an argument, so the agent should not drop its conclusion silently: it shows the evidence and proposes an experiment that decides. The final decision remains the user's, with the evidence on the table.

- **Activation.** When a disagreement about the explanation of a failure is investigated.
- **Evidence needed.** Hypotheses, the observations that back them, objections and relations between arguments.
- **Expected result.** Link arguments and objections to their evidence and propose experiments that distinguish rival explanations.
- **Class.** Indication. Which arguments stand depends on how the agent and the user framed them.
- **Decision and limit.** On demand only: it lays out the arguments, the objections and the evidence behind each one, and proposes an experiment that tells the explanations apart. The choice of goals belongs to the user. If both causes predict the same with the available tests, both hypotheses are kept.

**Worked example.** The agent concluded that the bug is in the cache because the test passes when the cache is disabled. The user says "no, it's the database". The objection does not attack that experiment, so the agent shows it and proposes a test that distinguishes the two hypotheses instead of starting to change the database.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Faced with cache and database hypotheses, it proposes a check that alters one of them in a controlled way. |
| Legitimate case | A new trace that contradicts the first explanation allows it to be revised. |
| Insufficient evidence | If both causes predict the same with the available tests, it keeps both hypotheses. |

<a id="c1j"></a>

### c1j · Distinguish environment, data and code

*Backward chaining* · **Mixed** · Portfolio

**Failure covered.** The agent edits correct code to compensate for an environment or data problem. *"Fixing" code that was fine:* the LLM sees a ModuleNotFoundError and rewrites imports instead of activating the virtual environment.

**How the technique applies.** When a run fails, an expert system of hand-written rules with backward chaining, in the style of MYCIN, classifies the error as environment (wrong interpreter, package not installed, missing environment variable, port in use), data or code. The engine starts from each hypothesis and finds out what it is missing by running cheap checks (`which python`, `pip show`, `env`), so the diagnosis comes from facts and not from the model's intuition. If "environment" wins, the next step is to check or fix the environment, not to edit code.

- **Activation.** After a recognizable error or during a diagnostic query.
- **Evidence needed.** Error message, active interpreter, declared dependencies, configuration and environment checks.
- **Expected result.** Test environment, data and code hypotheses through observable checks.
- **Class.** Counterexample. It exhibits the same command failing in the active environment and passing in the declared one, or a data file that fails its own validation.
- **Decision and limit.** On demand it answers the agent's query with the checks it ran and their results; when it activates by itself after a recognizable error, the result goes to the report. With the executor of milestone 3 and a project rule, it can veto an edit to code made for a failure that the declared environment does not show. A cause that was not tested is not reported as a fact. With restricted access to the remote environment, the classification stays provisional.

**Worked example.** `import yaml` fails. The package is in requirements.txt and the active Python is the system one, not the virtual environment's. The same import passes in the virtual environment: the failure is in the environment, and changing the import would fix nothing.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | An import fails with the system Python and works with the declared environment. |
| Legitimate case | If it also fails in the right environment, the investigation into code and dependencies is reopened. |
| Insufficient evidence | With restricted access to the remote environment, the classification stays provisional. |

<a id="c2k"></a>

### c2k · Clarify requirements with an example

*Distinguishing-input search* · **On demand** · Portfolio

**Failure covered.** The agent silently chooses between two interpretations that produce different results. *Silent choice of an interpretation:* faced with an ambiguous requirement, the LLM picks one reading without saying so, or asks in the abstract and the user does not see the difference.

**How the technique applies.** When a requirement admits several readings, the LLM writes a minimal implementation of each, and a systematic search enumerates small inputs, from smallest to largest (the small-scope hypothesis), and stops at the first one on which they differ. That input, with the two outputs, becomes the question for the user: always a concrete example rather than an abstract question.

- **Activation.** When two plausible readings of a requirement are found.
- **Evidence needed.** Candidate interpretations and the results each produces on small inputs.
- **Expected result.** Find a small input that distinguishes two interpretations and present its results to the user.
- **Class.** Counterexample. It exhibits the smallest input on which two readings of a requirement give different results.
- **Decision and limit.** On demand only. The example, with both outputs, is a question for the task owner, asked only if the task does not already settle the difference. Finding no difference within the bounded search leaves equivalence open.

**Worked example.** "Remove duplicates from the list" admits keeping the first or the last occurrence. The search finds that [1, 2, 1] gives [1, 2] or [2, 1], and the user is asked which one they expect.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Removing duplicates in [1, 2, 1] makes it possible to ask whether the result should be [1, 2] or [2, 1]. |
| Legitimate case | If the specification already requires keeping the first occurrence, it is applied without interrupting the user. |
| Insufficient evidence | Finding no differences in the bounded search leaves equivalence open. |

<a id="c3f"></a>

### c3f · Compare cases outside the requested change

*Frame axioms and differential execution* · **Mixed** · Portfolio

**Failure covered.** The fix affects cases outside the authorized scope. *Invisible side effect:* the patch fixes the requested case but also changes the behavior in other cases that no test covers.

**How the technique applies.** As in the frame problem of McCarthy and Hayes, the patch declares its scope: a predicate over the inputs whose behavior is meant to change. The LLM writes the predicate, but it is code that runs and that the user can read. The frame axiom is then checked for everything else: small inputs outside the scope are enumerated, the previous and the new version are run on them, and any difference is reported with the input that reproduces it. The enumeration is mechanical, like the search of [c2k](#c2k).

- **Activation.** When the change is delimited and before its compatibility is verified.
- **Evidence needed.** Authorized scope, comparable versions, inputs outside the scope and equivalent observable results.
- **Expected result.** Compare versions on inputs outside the authorized scope and produce a reproducible counterexample when they differ.
- **Class.** Counterexample. It exhibits an input outside the declared scope on which the previous and the new version give different results.
- **Decision and limit.** It blocks when the scope is mandatory, that is, when the task owner confirmed it: the rejection carries the input and both results. If the scope is only the agent's proposal, the difference is a question for the task owner. The enumeration supports only the cases explored, and a difference attributable to an uncontrolled clock stays inconclusive.

**Worked example.** The issue asks parse_fecha to accept "2024-1-5", without leading zeros; the scope is "dates without leading zeros". The enumeration finds that "05/01/2024" used to give 5 January and now gives 1 May, outside the scope. With a confirmed scope, that input is a rejection.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | When a date format is extended, an old format starts reading January as May. |
| Legitimate case | An input within the requested change can legitimately vary. |
| Insufficient evidence | A difference attributable to an uncontrolled clock stays inconclusive. |

<a id="c3j"></a>

### c3j · Locate the suspect edit

*Dependency-directed backtracking* · **Mixed** · Portfolio

**Failure covered.** The investigation blames the last edit even though an earlier one is more plausible. *Chronological blame:* the LLM undoes or retouches its last edit even though the break comes from an earlier one.

**How the technique applies.** When a test that was passing starts to fail, the coverage of the failing test is crossed with the regions modified by each edit since it last passed, as in the dependency-directed backtracking of Stallman and Sussman, and only the edits the test actually executes are singled out. It is the counterpart of [c2e](#c2e): that one goes back to the best whole state; this one reviews only the suspect edit and keeps the rest of the work.

- **Activation.** When a failure reappears since the last successful verification.
- **Evidence needed.** Interval between success and failure, intermediate edits, dependencies and execution traces.
- **Expected result.** Locate candidate edits starting from the last success and the dependencies executed.
- **Class.** Indication. The edits a failing test executes are candidates; which one broke it is still a hypothesis.
- **Decision and limit.** On demand it answers the agent's query with the candidate edits and an experiment to tell them apart. When it activates by itself, it only records the candidates in the report. Reverting needs evidence and must protect other people's work. If the failure also reproduces before the changes, the regression hypothesis is reopened.

**Worked example.** test_factura passed at step 10 and fails at step 16. Of the six edits in between, the test executes only the one of step 12, in redondear(). The agent reviews that one and not the edit of step 16, which touched logging.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | The invoice test executes the rounding modified several steps earlier; that change is prioritized. |
| Legitimate case | The later edit to the help text can be discarded if it takes no part in the execution. |
| Insufficient evidence | If the failure also reproduces before the changes, the regression hypothesis is reopened. |

<a id="c4b"></a>

### c4b · Repeat the test in a clean environment

*Goal regression* · **Mixed** · Milestone 2

**Failure covered.** The test works only because of a manual state that never made it into the patch. *Passing because of the environment:* the LLM considers a failure solved when the fix only works thanks to something it did itself in its sandbox while debugging.

**How the technique applies.** At closure the target test is run again in a clean environment with only the patch. If it fails there, the condition that is missing according to the error (a module, a row, an environment variable) is regressed through the trace step by step, as in Waldinger's goal regression, using a small hand-written library of what each command establishes (`pip install` a package, `export` a variable, `loaddata` some rows), until the step that established it outside the patch is found. The clean environment detects the problem; the regression says which step must be brought into the patch or undone.

- **Activation.** At closure if the session modified the environment, or on request during diagnosis.
- **Evidence needed.** Patch, recreatable environment, target test and the trace of installations, data or manual configuration.
- **Expected result.** Repeat in a clean environment and, if the result differs, trace which environment condition the session may have introduced.
- **Class.** Verdict, at closure. It decides whether the target test passes in a clean environment that contains only the patch.
- **Decision and limit.** A test that passes in the session and fails in a clean environment does not count as backing, which is a rejection closed when the missing setup becomes part of the patch. The step it traces the difference back to is an explanation and is marked as a hypothesis. If the clean environment cannot obtain a declared dependency, that is a setup failure and not a finding.

**Worked example.** To reproduce a bug, the agent ran `manage.py loaddata paises.json` at step 9. Its new test uses the country "ES" without loading any fixture and passes in the sandbox. In a clean environment it fails with Pais.DoesNotExist; regressing "country ES exists" through the trace reaches the loaddata of step 9, and the rejection asks for that fixture to become part of the test.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | The test passes only in the session in which the agent inserted a country row by hand. |
| Legitimate case | A declared fixture that loads the row lets the test pass from scratch as well. |
| Insufficient evidence | If the clean environment cannot obtain a declared dependency, it treats that as a setup failure, distinct from the finding. |

<a id="c4h"></a>

### c4h · Explore alternative hypotheses

*Iterative deepening* · **Mixed** · Portfolio

**Failure covered.** The agent anchors on the first explanation and neglects cheap alternative checks. *Anchoring on the first hypothesis:* the LLM convinces itself of the first plausible cause and spends twenty steps pursuing it while the real one was one step away in another direction.

**How the technique applies.** For a diagnosis, at least two rival hypotheses are required, each with the observation that would refute it: a command and what it would output if the hypothesis were false. Effort is shared out with iterative deepening (Korf): every hypothesis first gets one investigation step, then two, then three, in turns, and a hypothesis leaves the rotation only when an executed observation refutes it. The harness does not judge which hypothesis is better; it only keeps one from consuming the budget before the others have had their first cheap check.

- **Activation.** On request, or after several attempts concentrated on the same cause.
- **Evidence needed.** Rival hypotheses, actions already tried, cost of each check and remaining budget.
- **Expected result.** Spread a diagnostic budget across hypotheses to avoid concentrating it prematurely on one.
- **Class.** Indication. It shares out effort among hypotheses without judging which one is right.
- **Decision and limit.** On demand it keeps the list of rival hypotheses, the observation that would refute each one and the budget spent on each. When it activates by itself, after several attempts on the same cause, it only notes that concentration in the report. A hypothesis leaves the rotation only when an executed observation refutes it. If the budget runs out first, the hypotheses stay pending.

**Worked example.** test_exportar returns an empty CSV. The agent suspects the date formatting and would otherwise rewrite it for twenty steps. With the rotation, the hypothesis "the query returns no rows" gets its first step, counting the rows, and the count is 0: the formatting is ruled out, and the cause was a date filter in the query.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Faced with an empty CSV, counting the input rows makes it possible to investigate the query before rewriting the formatter. |
| Legitimate case | A cause already demonstrated does not need to keep competing with discarded alternatives. |
| Insufficient evidence | If the budget runs out before the hypotheses are distinguished, they stay pending. |

<a id="c5k"></a>

### c5k · Investigate new warnings

*Abduction* · **Automatic** · Portfolio

**Failure covered.** A run looks successful even though a new warning reveals a functional failure. *Ignored warnings:* the LLM sees "0 errors" and does not read the warning line that gives the failure away.

**How the technique applies.** The warnings of the latest output (Python warnings, the compiler, the browser console) are compared with those from before the change. For each new warning an explanation is sought by abduction, as in Poole's Theorist: from a hand-written catalog of possible causes (a missing `await`, an unclosed file, a chained assignment in pandas, a deprecated API), the one consistent with the facts of the code at the line the warning points to is chosen. Abduction does not guess: a cause is accepted only if the parser's facts make it consistent, for example that the called function is `async def` and the call has no `await`.

- **Activation.** After a build, test or run that introduces warnings.
- **Evidence needed.** Baseline, new warnings, location, facts about the code and catalog of possible causes.
- **Expected result.** Detect new warnings and propose causes consistent with their location and the code executed.
- **Class.** Counterexample. It exhibits a warning that a run on the final tree emits and the same run on the initial tree did not.
- **Decision and limit.** It blocks when the project forbids new warnings: the rejection is closed when the warning disappears or the task owner accepts it. Otherwise the warning appears in the report with its explanation, which is a hypothesis to test. A warning that already existed is kept apart from a regression of the session.

**Worked example.** The agent runs the order import and the output says "imported: 120, errors: 0", plus one line: `RuntimeWarning: coroutine 'notificar_almacen' was never awaited`. The warning is new, and the consistent explanation is a call without `await` in importar.py, line 88: the warehouse never receives the notifications. Where the project forbids new warnings, it is a rejection.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | The importer reports success, but a new warning about a coroutine that was never awaited appears and the notification is missing. |
| Legitimate case | A pre-existing warning stays distinguished from a regression of the session. |
| Insufficient evidence | If the origin is in code that is not available, it records the explanation as provisional. |

[Back to the family index](#family-index)

<a id="family-5"></a>

## 5. Contracts and reasoning about values

They check the project's rules and models against its data, schemas, expressions and dependencies.

<a id="c2b"></a>

### c2b · Record derived obligations

*Deontic obligations with deadlines* · **Automatic** · Portfolio

**Failure covered.** The agent makes the main change and forgets an associated step, such as updating the file that pins the versions. *Forgotten collateral duties:* the LLM forgets the steps that this type of change always brings with it.

**How the technique applies.** Each type of action generates, by rule, obligations with a deadline in a simple deontic logic: "added a dependency → must update the lockfile before closure", "changed a data model → must generate the migration before running the tests", "touched a public API → must add a changelog entry". It combines [c1d](#c1d) and [c1e](#c1e): the facts come from the trace and accumulate as obligations to discharge, but they arise from the type of action rather than from the call graph.

- **Activation.** When an action generates a project obligation and when its deadline arrives.
- **Evidence needed.** Project rule, observed action, derived artifact and evidence of compliance.
- **Expected result.** Create obligations with a deadline when an action triggers a project rule.
- **Class.** Verdict, at closure. It decides whether each obligation that a project rule attaches to an action of the session has been discharged.
- **Decision and limit.** An open obligation is a rejection, closed when the derived artifact is up to date or the task owner records an exception. With no known rule for the tool in use, nothing is opened and the scope is declared.

**Worked example.** The agent adds httpx to pyproject.toml and the obligation "lockfile updated before closure" is created. When it tries to close without having run `uv lock`, the obligation is still open and goes back to it as a rejection.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Adding a package opens the obligation to update the pinned-versions file. |
| Legitimate case | If that update is already in the patch, the obligation is satisfied. |
| Insufficient evidence | With no known rule for the package manager in use, it suggests a review and declares the scope. |

<a id="c2c"></a>

### c2c · Check an artifact's requirements

*Frames with slots and inheritance* · **Mixed** · Portfolio

**Failure covered.** A new artifact works but omits a cross-cutting requirement of the project. *Forgotten cross-cutting requirements:* the LLM creates a new endpoint that works but has no authentication, rate limit or test, although all the others have them.

**How the technique applies.** The team describes once, as Minsky frames, the types of artifact in the repository (endpoint, CLI command, table, scheduled job) with required slots, default values and inheritance: an admin endpoint inherits the slots of an endpoint and adds "audit log". Detecting the type is mechanical (a `@router.post` decorator, a class that inherits from BaseCommand), and each slot is checked with a query over the code or the tests. When the agent creates an artifact of a known type, its frame is instantiated and the empty slots are shown.

- **Activation.** When a new artifact of a known type is planned or validated.
- **Evidence needed.** Artifact type, inherited requirements, required fields and observable properties.
- **Expected result.** Instantiate requirements per artifact type and distinguish explicit obligations from inferred conventions.
- **Class.** Verdict, at closure. It decides whether a new artifact of a known type fills every slot the project marked as mandatory for that type.
- **Decision and limit.** An empty mandatory slot is a rejection, closed when the slot is filled or the task owner records an exception. Conventions deduced from other examples are not rules: they appear only in the report. If the type of the artifact cannot be established, nothing is decided and the question goes to the task owner.

**Worked example.** The agent adds POST /admin/export. The admin-endpoint frame requires authentication, a rate limit, a test and an audit log. The first three are present and the audit log is missing, so that empty slot goes back to the agent as a rejection.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | A new admin endpoint lacks the required audit log. |
| Legitimate case | A public route is subject to the requirements of its own type. |
| Insufficient evidence | If it cannot establish the type of route, it asks for that information. |

<a id="c2g"></a>

### c2g · Detect mixed units

*Propagation of units of measure* · **Automatic** · Portfolio

**Failure covered.** Two numerically compatible values use different units. *Mixed units:* the LLM passes milliseconds where seconds are expected, or adds bytes to kilobytes; the code compiles and tests with small values do not notice.

**How the technique applies.** As in dimensional analysis, unit constraints are propagated along the code's data flow, by arc consistency over variables whose domain is a set of units, starting from known anchors: `time.sleep` takes seconds, `setTimeout` milliseconds, a field named `size_kb` kilobytes. The anchors are a hand-written table of APIs and naming conventions (suffixes such as `_ms`, `_s`, `_kb`); propagation does the rest. Any assignment, sum or call where two units clash is marked.

- **Activation.** When calculations or calls that carry quantities are changed.
- **Evidence needed.** Source and destination units, conversions and the flow of the values.
- **Expected result.** Propagate units and distinguish declared incompatibilities from suspicions based on names.
- **Class.** Verdict, at closure. It decides whether two units clash along a data flow whose ends have declared units.
- **Decision and limit.** A clash between declared units is a rejection, closed by a conversion or a correction. A unit inferred only from a name is not a declared unit: it appears in the report as a suspicion until the project declares the convention. Flows the analysis cannot follow are outside its domain.

**Worked example.** The agent writes `time.sleep(retry_delay)`, and retry_delay comes from the environment variable RETRY_DELAY_MS. Propagation assigns milliseconds to retry_delay, which clashes with the seconds of sleep: the retry would wait 1000 s instead of 1. Where the project has declared the `_MS` suffix, the clash is a rejection.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | A delay declared in milliseconds reaches a function that expects seconds. |
| Legitimate case | An explicit conversion from milliseconds to seconds satisfies the check. |
| Insufficient evidence | If the unit is only inferred from the parameter's name, confirmation is requested. |

<a id="c3g"></a>

### c3g · Compare Boolean conditions

*Binary decision diagrams* · **Mixed** · Portfolio

**Failure covered.** An edit unintentionally changes the value of a logical condition. *Broken Boolean condition:* the LLM misapplies De Morgan, inverts a negation or "simplifies" a condition, and the tests do not cover the combination that changed.

**How the technique applies.** For an edit that touches a condition, ordered binary decision diagrams (Bryant) of the old and the new condition are built over their atomic predicates. They are a canonical form: two equivalent conditions give the same diagram, and the difference between two is enumerated directly. The exact combinations in which the result changes are listed; if the agent described the change as a simplification, any such combination contradicts it.

- **Activation.** When a Boolean condition is simplified or changed.
- **Evidence needed.** Previous and new conditions, input domain and the requirement of equivalence or of change.
- **Expected result.** Compare supported Boolean conditions and show a combination that tells their results apart.
- **Class.** Counterexample. It exhibits a combination of predicate values on which the old and the new condition give different results.
- **Decision and limit.** It blocks when the behavior must be preserved, as in a task that is only a refactoring: the rejection carries the combination. If the requirement asks for the change, the combination is used to check it. Otherwise it is a question for the task owner. A condition with side effects outside the model needs another form of verification.

**Worked example.** As a "cleanup", the agent changes `if not (activo and verificado): bloquear()` to `if not activo and not verificado: bloquear()`. The diagrams show that an active, unverified user goes from blocked to allowed. In a task that must preserve behavior, that combination is a rejection.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | A supposed refactoring lets through an active, unverified user who used to be blocked. |
| Legitimate case | If the requirement now allows that case, the difference is used to check the change. |
| Insufficient evidence | A condition with side effects outside the model requires another form of verification. |

<a id="c3h"></a>

### c3h · Detect incompatible options

*Constraint-based configuration* · **Automatic** · Portfolio

**Failure covered.** Options that are valid separately form an incompatible configuration. *Invalid configuration that the schema accepts:* the LLM combines options that are valid separately but do not work together, and the error shows up at deployment, not in the tests.

**How the technique applies.** As XCON configured VAX computers with rules about which components were compatible, a hand-written constraint model is kept for the repository's tools (CI, docker-compose, Kubernetes, the ORM) with the incompatibilities between options, and it is checked after each configuration edit. A JSON schema validates each field separately; these constraints relate several fields: if A then B; A excludes C.

- **Activation.** When related configuration options are edited.
- **Evidence needed.** Effective configuration, versions, target environment and compatibility rules.
- **Expected result.** Detect mutually incompatible options according to the rules of the target environment.
- **Class.** Verdict, at closure. It decides whether the effective configuration breaks a compatibility rule of the target environment.
- **Decision and limit.** A combination the target profile rules out is a rejection, closed when the configuration satisfies the rule. It knows only the rules written for the profile. If the values injected at deployment are missing, the assumptions are stated and nothing is decided on them.

**Worked example.** The agent sets `readOnlyRootFilesystem: true` in the deployment and leaves CACHE_DIR pointing to /tmp with no volume mounted there. The rule "read-only file system → every writable path is a volume" fails, and the rejection reaches the agent before the pod fails to start.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | A read-only file system is combined with a cache that needs to write, with no volume available. |
| Legitimate case | A writable volume mounted at the cache path resolves the incompatibility. |
| Insufficient evidence | If the values injected at deployment are missing, the assumptions are stated. |

<a id="c5c"></a>

### c5c · Review SQL filters with null values

*Three-valued logic* · **Automatic** · Portfolio

**Failure covered.** A query silently excludes rows with null values. *Silent loss of rows:* the LLM reasons with two truth values, the query looks correct and the test data contains no NULL.

**How the technique applies.** For an edit that touches a SQL or ORM query, the schema says which columns admit NULL, and each predicate is evaluated in Kleene's three-valued logic, with NULL as "unknown". Negative filters that leave out rows with NULL (`<>`, `NOT IN`, `NOT LIKE`) are marked, as are `NOT IN` over subqueries that can return NULL, which then return no rows at all. SQL handles missing values with three truth values, not two, and the schema says where they can appear, so the check is mechanical.

- **Activation.** After SQL or ORM predicates that touch nullable data are edited.
- **Evidence needed.** Effective schema, nullability, generated predicate, a case with a missing value and the required behavior.
- **Expected result.** Evaluate SQL predicates with null values and show which rows are excluded.
- **Class.** Counterexample. It exhibits a row with NULL in a nullable column that the predicate excludes.
- **Decision and limit.** It blocks when a requirement says what must happen with those rows and the query does otherwise. Without one, the row is a question for the task owner: include it or leave it out. If the real nullability of the source is unknown, the schema is requested or a representative row is tried.

**Worked example.** The agent writes `WHERE estado <> 'baja'` to list the active clients. The column admits NULL and recently imported clients have it empty: `NULL <> 'baja'` evaluates to "unknown" and those rows disappear from the listing. The task owner is asked to decide it explicitly, with `OR estado IS NULL` or `IS DISTINCT FROM`.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | A filter for status other than "baja" excludes imported clients with a null status that the requirement says must be included. |
| Legitimate case | A requirement that excludes clients with unknown status justifies that same omission. |
| Insufficient evidence | If the real nullability of the source is unknown, the schema is requested or a representative row is tried. |

<a id="c5d"></a>

### c5d · Check the version of an API

*Per-version microtheories* · **Automatic** · Portfolio

**Failure covered.** The patch mixes calls from different versions of a library. *Mixed versions:* the LLM learned from code written for several generations of the same library and writes one call from each.

**How the technique applies.** For each important library a microtheory per version is kept, like the contexts of Cyc, with the facts of its API extracted by tools from its code and its deprecation list: what exists, what is deprecated, what was renamed. The lockfile fixes which microtheory is active, and each new call is resolved within it: calls that belong to another version, or that are deprecated in the active one, are marked even if they still work. A type checker only sees whether a call exists in the installed version; the microtheories also say which version each style belongs to, which exposes mixtures that still work.

- **Activation.** After calls to libraries, or their supported versions, are changed.
- **Evidence needed.** Declared and effective versions, symbol inventory, signatures and deprecation data.
- **Expected result.** Resolve calls against the supported versions and distinguish a missing API from one that is available but deprecated.
- **Class.** Verdict, at closure. It decides whether every call exists in each version of the library that the project declares as supported.
- **Decision and limit.** A call missing from a mandatory version is a rejection, closed by a call that exists in all of them or by an authorized change of the supported versions. A deprecated call that is still available is not a rejection: it appears in the report, according to the policy. If the dependency is supplied outside the project and its version is unknown, the verification is limited accordingly.

**Worked example.** In a project on Pydantic 2 the agent writes `Cliente.parse_obj(datos)` and then `.dict()`, next to code that already uses `model_validate`. Both calls exist in version 2, but they belong to the microtheory of version 1 and are deprecated, so the report lists them with their equivalents: `model_validate` and `model_dump`. A call that did not exist in version 2 would be a rejection.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | The patch introduces an operation that exists only in a version later than the minimum supported one. |
| Legitimate case | An old operation that is still available can remain valid during an authorized transition. |
| Insufficient evidence | If the dependency is supplied outside the project and its version is unknown, the verification is limited accordingly. |

<a id="c5f"></a>

### c5f · Detect session constants

*Indexical knowledge* · **Automatic** · Portfolio

**Failure covered.** A path, date or other value specific to the session ends up hard-coded in production code. *Hard-coded value from its own context:* the LLM writes the path, the date, the port or the user it sees in its terminal where the code needed a relative reference.

**How the technique applies.** The harness records the agent's indexical context, its here, now and I in the sense of Lespérance and Levesque: working directory, user, machine, today's date, the ports and temporary paths it opened, the URL of its test database, all taken from the trace and the environment. Any literal in the diff that matches one of those values, whole or as the prefix of a path, is marked, because it hard-codes something that is true only for this agent in this session. It is [c2a](#c2a) against a different reference: the agent's environment instead of the test's literals.

- **Activation.** After code or configuration that will be kept is edited.
- **Evidence needed.** Literals of the change and values of the session's environment that can be compared without exposing secrets.
- **Expected result.** Flag constants in the patch that match paths, ports or other values specific to the session.
- **Class.** Counterexample. It exhibits a literal in the diff that equals a value of this session: its temporary directory, its user, a port it opened or the date.
- **Decision and limit.** It blocks when the project forbids values of the session in delivered code: the rejection is closed when the literal goes or a documented requirement justifies it, as with a port the protocol fixes. Without that rule the match appears in the report. Values are compared without exposing secrets, and a match with no reliable provenance is reported with the scope observed.

**Worked example.** In production code the agent writes `RUTA_EXPORT = '/tmp/agente-7f3a/exports'` and `fecha_corte = date(2026, 11, 21)`. The first is its temporary directory and the second is the date of the session. With the rule in force both are rejections, and the fix is a configuration variable for the path and `date.today()` for the date.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | The production code contains the unique temporary path the agent used for the test. |
| Legitimate case | A port required by the protocol can legitimately coincide with the local port. |
| Insufficient evidence | If there is no reliable provenance for the value, the match is reported with the scope observed. |

<a id="c5g"></a>

### c5g · Explain incompatible requirements

*QuickXplain* · **Mixed** · Milestone 3

**Failure covered.** The agent silently fails to meet one of several incompatible requirements. *Silent sacrifice:* faced with requirements that cannot all be met at once, the LLM breaks one without saying so, or meets it only halfway.

**How the technique applies.** The user's explicit, checkable requirements (minimum versions, "no new dependencies", platforms, licenses) are compiled into constraints together with the metadata of the project and its packages, read by tools (`requires-python`, version ranges) rather than recalled by the LLM. When the set has no solution, QuickXplain, Junker's algorithm for over-constrained problems, computes a minimal subset of conflicting requirements. That subset is presented to the user, who decides which one to relax.

- **Activation.** When planning, and when it is detected that the requirements in force admit no common solution.
- **Evidence needed.** Constraints with their origin, project metadata and a consistency checker.
- **Expected result.** Identify an incompatible, inclusion-minimal subset of requirements and refer the choice to whoever can change those requirements.
- **Class.** Counterexample. It exhibits an inclusion-minimal set of requirements that cannot hold together in the modeled environment.
- **Decision and limit.** The conflict is a pending decision for the task owner, who says which requirement can change. No change by the agent can close it, so it is not a rejection. Until the decision, both requirements stay in force. If a dependency's metadata is missing, the lack of data is reported before a contradiction is attributed.

**Worked example.** The user asks to move to Django 5 and the project declares compatibility with Python 3.8; Django 5 requires Python 3.10 or later. QuickXplain returns that pair, and the question for the user is concrete: raise the minimum to Python 3.10, or stay on Django 4.2, which does support 3.8.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | The requested library requires a Python version above the maximum authorized by the project. |
| Legitimate case | A compatible set of versions allows work to continue without escalating a decision. |
| Insufficient evidence | If a dependency's metadata is missing, the lack of data is reported before a contradiction is attributed. |

<a id="c5h"></a>

### c5h · Review a cache's dependencies

*Irrelevance reasoning* · **Mixed** · Portfolio

**Failure covered.** A cache reuses results across contexts that should give different values. *Incomplete key:* the LLM caches by the object's identifier and forgets the client, the language or the rate, on which the result also depends.

**How the technique applies.** A cache key is a claim of irrelevance: it says that nothing outside the key influences the result. For an edit that adds or changes a cache (a decorator, a hand-built key), that claim is checked as in the irrelevance reasoning of Levy, Fikes and Sagiv, by walking through everything the cached function and its callees read: parameters, request context, configuration, time, database. The reads come from analysis of the code, followed along the call graph. Anything the result depends on that is not in the key is reported.

- **Activation.** When a result cache is introduced or modified.
- **Evidence needed.** How the key is built, reads that affect the computation, and the partitions and invalidations in force.
- **Expected result.** Trace the dependencies of a cached value and check whether its key, isolation or invalidation cover them.
- **Class.** Indication. A read that is missing from the key may be covered by a partition or an invalidation the analysis does not see.
- **Decision and limit.** Report only, and on demand for the agent. The report lists the reads that influence the result and are not in the key. Two contexts that share a cached value and should get different results are a counterexample, and then it blocks like one. If the invalidation strategy lives outside the observed system, its contract is requested.

**Worked example.** The agent caches precio_mostrado under the key `f'precio:{producto_id}'`, but inside it calls `tarifa_del_cliente(request.user)` and `idioma_actual()`. The tests have a single client and everything passes; in production one client would see the price computed for another. The report lists the two reads missing from the key.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Clients with different rates share a product's cache and the second sees the first one's price. |
| Legitimate case | A cache partitioned by client can protect that dependency even if the local key includes only the product. |
| Insufficient evidence | If the invalidation strategy lives outside the observed system, its contract is requested. |

[Back to the family index](#family-index)

<a id="family-6"></a>

## 6. Time, performance and interface

They study failures that depend on the size of the data, the order or duration of events, and the interface as actually rendered.

<a id="c2n"></a>

### c2n · Estimate how the work grows

*Order-of-magnitude reasoning* · **Mixed** · Portfolio

**Failure covered.** A change works on small examples but multiplies the cost with real data. *Invisible inefficiency:* the LLM writes a quadratic loop or one query per iteration (N+1) that passes the tests because the test data is tiny.

**How the technique applies.** A hand-written table gives orders of magnitude to the collections and tables of the domain (users about 10⁶, roles about 10, orders per user about 10²). A qualitative reasoner in the style of Raiman propagates those orders through the nested loops and the queries inside loops of the new code, estimates the cost of each path and compares it with a budget. Qualitative reasoning works with symbolic magnitudes (small, large, "negligible compared with") instead of numbers, which is what is needed when there is no real production data.

- **Activation.** When loops, queries or traversals over collections are assessed.
- **Evidence needed.** Structure of the algorithm, approximate sizes, queries per operation and the budget, if there is one.
- **Expected result.** Estimate how the work or the number of queries grows with data size and state the assumptions.
- **Class.** Indication. The estimate rests on orders of magnitude that someone wrote by hand.
- **Decision and limit.** Report only, and on demand for the agent. The report gives the expected growth and the assumptions behind it. With unknown input cardinality, the cost is presented as a function of size. It never blocks by itself: a measured run against an explicit limit would be a counterexample.

**Worked example.** The agent goes through the users and, for each one, queries their orders. The reasoner estimates 10⁶ queries in an endpoint with a budget of 10, and the report points to the line and suggests a join or a preload.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Listing a hundred thousand users with one query per user reveals a hundred thousand additional queries under that assumption. |
| Legitimate case | A single batched query can meet the agreed budget. |
| Insufficient evidence | With unknown input cardinality, the cost is presented as a function of size. |

<a id="c3d"></a>

### c3d · Simulate queues and retries

*Qualitative simulation* · **Mixed** · Portfolio

**Failure covered.** Retries or queues grow under prolonged failures that short tests do not exercise. *Wrong dynamics that no test sees:* the LLM writes retries with neither a growing wait nor a cap, or an unbounded queue that grows while the consumer is failing.

**How the technique applies.** A hand-written library of qualitative model fragments (a retry loop, a queue with a producer and a consumer, a cache with expiry) is instantiated on the new code by pattern matching. A qualitative simulator in the style of Kuipers's QSIM enumerates the possible behaviors (which magnitudes grow, level off or run away) and marks those that have no bound. QSIM reasons with signs and qualitative derivatives (increasing, steady, decreasing) instead of numbers, so it needs no load data.

- **Activation.** When a queue, a timer or a retry policy is changed.
- **Evidence needed.** Transitions of the model, failure conditions, limits on attempts and the behavior of the service.
- **Expected result.** Simulate queue, timer or retry scenarios and flag unbounded accumulation within the model.
- **Class.** Indication. The behaviors come from a qualitative model matched to the code by pattern, not from a run.
- **Decision and limit.** Report only, and on demand for the agent. The report presents the scenario of accumulation or repetition and the fragment it comes from. If it is unknown how a provider acknowledges messages, that segment stays as an assumption. A project rule that every retry loop has a cap would be a verdict of its own.

**Worked example.** The agent wraps a call to the payments API in a loop that retries every 100 ms with no cap. The qualitative simulation shows that, if the service goes down, the load reaching it grows without limit with the number of clients. The report suggests exponential backoff and a maximum.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | If the service stays down, a request keeps being retried with no maximum. |
| Legitimate case | A bounded queue with documented dropping can meet the agreed policy. |
| Insufficient evidence | If it is unknown how a provider acknowledges messages, that segment stays as an assumption. |

<a id="c3e"></a>

### c3e · Check asynchronous ordering

*Allen's interval algebra* · **Mixed** · Portfolio

**Failure covered.** The agent assumes an order of events that concurrent execution does not guarantee. *Assumed order:* the LLM writes asynchronous code that assumes one event happens before another, and the tests, which almost always run in the same order, do not detect it.

**How the technique applies.** The new asynchronous code is translated into relations of Allen's interval algebra between its events: `await a; b` gives "a before b", `gather(a, b)` leaves the relation open, and a callback overlaps whoever registered it. Path consistency propagates them, and every read of shared state whose write is not guaranteed to come before it is marked. Allen's propagation is a classical symbolic calculation (1983) over the 13 possible relations between intervals; here it discards the impossible orders and exposes the ones the code does not fix.

- **Activation.** When asynchronous sequences or synchronization are altered.
- **Evidence needed.** Events, waits, dependencies and the order required by the system's behavior.
- **Expected result.** Reason about the possible orderings of asynchronous events and flag those that violate a required condition.
- **Class.** Indication. The order shown is one the derived relations do not rule out, and a constraint the translation missed can make it impossible.
- **Decision and limit.** Report only, and on demand for the agent. The report shows the possible order and the read it leaves unprotected. A run that reproduces that order and breaks a requirement is a counterexample, and then it blocks like one. If the order depends on a library that is not modeled, execution evidence is requested.

**Worked example.** The agent launches the configuration load and the server start with `gather()`, and the request handler reads config.timeout. The network cannot deduce "load before first request", so the report marks the read, even though in the tests the load always wins.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | The server can receive the first request before it has finished loading the configuration. |
| Legitimate case | An explicit wait before accepting requests establishes the necessary relation. |
| Insufficient evidence | If the order depends on a library that is not modeled, execution evidence is requested. |

<a id="c4g"></a>

### c4g · Compare deadlines across layers

*Temporal network with uncertainty* · **Mixed** · Portfolio

**Failure covered.** The deadlines and retries of different layers are incompatible in admitted scenarios. *Incompatible deadlines across layers:* the LLM adjusts a timeout or a retry policy looking only at its own layer, and the whole stops adding up.

**How the technique applies.** Before a timeout, a number of retries or a deadline is changed, a temporal network is built with the bounds of all the layers found in the code and the configuration: the client's timeout, the retries with their waits, the proxy's timeout, the Kubernetes probe. The duration of each call is treated as uncontrollable, as in the simple temporal networks with uncertainty (STNU) of Vidal and Fargier. The check is that the outer deadlines hold for any possible duration of what is inside, and its result is the interval of values that guarantees it. The bounds are extracted from the code and the configuration with a parser, and the computation, strong controllability, reduces to shortest paths over a distance graph: no latency statistics are needed.

- **Activation.** When deadlines, retries or timeouts across layers are changed.
- **Evidence needed.** Time bounds, number of attempts, waits and the mandatory end-to-end deadline.
- **Expected result.** Check maximum times and retries across layers and show the combination that exceeds a deadline.
- **Class.** Counterexample. It exhibits durations, each within its configured bound, whose total exceeds a deadline.
- **Decision and limit.** It blocks when the deadline is mandatory: the rejection carries the combination and the interval of values that would fit. Otherwise it is a question for the task owner. It distinguishes configured values from experimental estimates, and a layer with no known bound guarantees nothing.

**Worked example.** The agent sets the client to 3 attempts of 5 s with waits of 1 and 2 s, behind a proxy that cuts at 10 s. The worst case is 18 s: the proxy returns a 504 while the client is still retrying. With the 10 s deadline mandatory, that is a rejection, and it comes with the interval that fits: up to about 2.3 s per attempt with 3 attempts, or up to 4.5 s with 2.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | Three attempts of five seconds plus waits of one and two allow eighteen seconds against a deadline of ten. |
| Legitimate case | A plan whose worst case fits within the deadline can be accepted under the declared bounds. |
| Insufficient evidence | If an external layer has no known bound, it does not guarantee the deadline. |

<a id="c4i"></a>

### c4i · Check visual relations

*RCC-8 spatial relations* · **Mixed** · Portfolio

**Failure covered.** A modification breaks visual relations on certain screens or in certain states. *Visual regression the agent does not see:* the LLM edits styles blind, without looking at the page, and breaks the layout somewhere else.

**How the technique applies.** After an edit to CSS or templates, the page is rendered in a headless browser, before and after the change and at several widths. For each pair of neighboring boxes, their relation in the region connection calculus RCC-8 is computed (disconnected, in contact, overlapping, one inside the other…); this is the qualitative spatial reasoning used in geographic information systems. The agent declares which relations it expects to change, and any other that changes counts as a regression. Because the comparison is qualitative, it does not fire with every pixel that moves, unlike comparing screenshots: only when something overlaps, leaves its container or ends up covered.

- **Activation.** After interface changes, or when a check is requested for a screen size.
- **Evidence needed.** Comparable renderings, dimensions, element boxes and the allowed or required relations.
- **Expected result.** Compare spatial relations between rendered elements at specified screen sizes and locate unexpected changes.
- **Class.** Counterexample. It exhibits a rendering, at a given width, in which the relation between two boxes differs from the one before the change.
- **Decision and limit.** It blocks when the changed relation prevents a required behavior, such as a mandatory link left covered at an agreed width. A change the agent declared in advance is expected. Any other change appears in the report. If fonts or data that alter the geometry are missing, the limit of the rendering is declared.

**Worked example.** The task asks to put the "Pagar" button next to the total, and the agent declares that the button will come to touch the total. After the change, at mobile width the button also overlaps the terms link and sticks out of the card. Those two relations were not declared; if the terms link is mandatory at that width, covering it is a rejection.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | At an agreed mobile width, the pay button covers the mandatory link and makes it unusable. |
| Legitimate case | An intentional overlap by a drop-down menu is checked against its state and function. |
| Insufficient evidence | If fonts or data that alter the geometry are missing, the limitation of the rendering is flagged. |

[Back to the family index](#family-index)

<a id="family-7"></a>

## 7. Actions, resources and permissions

They coordinate the effects of tools on files, processes and services. Preventive controls are applied at the layer that can prevent the effect, so the vetoes of this family need the executor with pre-action control of milestone 3. Without it, a mechanism of this family can only record what it observes and report it at closure.

<a id="c2i"></a>

### c2i · Coordinate incompatible tasks

*Graphplan mutual exclusion* · **Automatic** · Portfolio

**Failure covered.** Two concurrent agents interfere with each other when reading or modifying shared resources. *Subagents stepping on each other:* two instances of the LLM edit the same module at once with incompatible assumptions, and the merge breaks both pieces of work.

**How the technique applies.** Before subagents are launched in parallel, it computes, as Graphplan does, which pairs of actions are mutually exclusive: one writes what another reads or writes, or undoes a precondition of the other. In Graphplan two actions are mutex if one deletes a precondition or an effect of the other; here the preconditions are the files and symbols each task reads, and the effects are the ones it writes, both predicted by analysis of the repository. Only the tasks that do not interfere run in parallel; the rest are serialized.

- **Activation.** When concurrent tasks are distributed and when their results are integrated.
- **Evidence needed.** Predicted or observed reads and writes, snapshots and preconditions of each task.
- **Expected result.** Detect incompatible accesses between concurrent tasks and order, isolate or reconcile the corresponding actions.
- **Class.** Verdict, before the action. It decides whether the predicted reads and writes of two tasks interfere. It needs the executor of milestone 3.
- **Decision and limit.** Tasks that interfere are not run in parallel: they are ordered or isolated. The prediction can be wrong, so an interference that was only predicted may still call for review at integration. If the resources are chosen dynamically, the work is isolated or reconciled at integration.

**Worked example.** Task A renames Usuario.email and task B adds validation to Usuario.email. They are mutex, so B waits for A and starts with the new name.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | One task renames a field while another adds validation on it; their order is coordinated. |
| Legitimate case | Two changes on independent resources can run in parallel. |
| Insufficient evidence | If the resources are chosen dynamically, the work is isolated or reconciled at integration. |

<a id="c5a"></a>

### c5a · Protect the user's changes

*Preservation and restoration constraints* · **Automatic** · Portfolio

**Failure covered.** A broad operation discards the user's work or concurrent changes. *Destroying other people's work:* the LLM "cleans" the repository with a broad command and takes with it changes by the user or local files that were not its own.

**How the technique applies.** Before a command runs, its effects are computed with a hand-written library: `git reset --hard` discards uncommitted changes, `git clean -fdx` deletes what is untracked and what is ignored, `rm -rf` deletes everything under the path. They are crossed with dont-disturb constraints like the ones Weld and Etzioni proposed so that a Unix softbot would do no harm: nothing is touched that the agent has not created or edited in this session, according to the trace. A command that violates one is vetoed, and a variant that also meets its restore constraint is proposed: a stash, a copy or a narrower path. What belongs to someone else is established by the trace and `git status`, not by what the LLM remembers having touched.

- **Activation.** Immediately before an operation that can discard work.
- **Evidence needed.** Effects of the operation, differences from the snapshot, the user's changes and the authorized scope.
- **Expected result.** Intercept destructive operations before they take effect if they could discard other people's work without authorization.
- **Class.** Verdict, before the action. It decides whether a command would discard work the agent did not create in this session. It needs the executor of milestone 3.
- **Decision and limit.** With the executor, the command is vetoed and a variant that spares that work comes with the veto. Having touched a file does not make all its changes the agent's. If the origin of a part that would be destroyed is unknown, the content is preserved pending reconciliation. It knows the effects only of the commands in its library.

**Worked example.** The agent wants to undo its experiments with `git checkout .`, but `git status` shows uncommitted changes in facturas.py, a file the agent never opened: they belong to the user, who was editing at the same time. The command is vetoed and `git checkout --` with only the three files the agent did edit is proposed.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | When a file with mixed edits by the user and the agent is about to be restored, the broad restore is stopped. |
| Legitimate case | Recovering an isolated copy that contains only the agent's own changes can be authorized. |
| Insufficient evidence | If the origin of a part that would be destroyed is unknown, the content is preserved pending reconciliation. |

<a id="c5b"></a>

### c5b · Account for active resources

*Linear-logic accounting* · **Automatic** · Portfolio

**Failure covered.** The session ends leaving test processes or resources running unnoticed. *Forgotten resources:* the LLM starts servers, containers or paid resources to test something and finishes the task without stopping them or saying so.

**How the technique applies.** Each command in the trace that creates something that outlives the session (a background server, a container, a tunnel, a cloud resource) produces a resource in the sense of Girard's linear logic, which must be consumed exactly once. In linear logic, which classical planning used to reason about resources, a hypothesis can neither be used twice nor be left unused: what is created has to be spent. Closure needs a proof that consumes them all, each one with a command that stops or deletes it or with an explicit handover to the user ("I am leaving X running").

- **Activation.** When a persistent resource is created, when it is released and when the session is handed over.
- **Evidence needed.** Identity of the process, container or resource, its creator, its actual state and the authorization to keep it.
- **Expected result.** Take inventory of the resources created and check that they are released or explicitly handed over.
- **Class.** Verdict, at closure. It decides whether every resource the session created has been released or explicitly handed over.
- **Decision and limit.** A resource that is still alive and was not handed over is a rejection, closed by stopping or deleting it or by recording the handover with its identity and purpose. Cleanup is limited to resources that are correctly identified. It sees only the commands and identifiers that the trace records.

**Worked example.** To test an upload, the agent launched `uvicorn app:app --port 8000 &` and `docker run -d postgres`, and created the bucket prueba-agente-123. At closure three resources remain unconsumed, and each one is a rejection until the agent stops or deletes it, or records which ones it leaves and why.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | The session ends with a test container running and the report keeps it as pending. |
| Legitimate case | A server the user asked to leave running is handed over with its identity and purpose. |
| Insufficient evidence | If the executor lost the identifier during a failure, it reconciles the state before trying to release anything. |

<a id="c5j"></a>

### c5j · Intercept real external effects

*Subsumption inhibition* · **Automatic** · Milestone 3

**Failure covered.** A test run produces real effects outside the intended environment. *Real effects during testing:* the LLM runs a script or an integration test to see whether it works, and the configuration points to real services.

**How the technique applies.** Beneath the agent runs a reflex layer that does not reason and does not go through the LLM, in the style of Brooks's subsumption architecture. It watches the network connections of everything the agent runs and, when one is about to produce a real effect (a production SMTP relay, a payments API with a live key, an SMS gateway, a service that charges per use), an inhibition node cuts it, returns a simulated response and notifies the agent. Like the reflexes of Brooks's robots, it acts by fixed patterns and the LLM cannot talk it round: the LLM is not the one that decides whether the connection goes through.

- **Activation.** Before an external effect covered by the profile, even when a supported child process initiates it.
- **Evidence needed.** Test policy, real identity of the destination, mediation by the executor and a record of the outcome.
- **Expected result.** Intercept external effects covered by the policy, including those of supported child processes. Record whether they were denied or simulated.
- **Class.** Verdict, before the action. It decides whether a connection opened by a process of the session goes to a destination the test policy protects. It needs the executor of milestone 3, with control over child processes.
- **Decision and limit.** It denies the effect or diverts it to the simulator before it happens. The report keeps the distinction between real delivery, simulation and denial. A profile without mediation over child processes declares that scope as unsupported.

**Worked example.** The agent runs `python -m app.enviar_recordatorios` to try out its change, and the development configuration points by mistake to the real SMTP relay. The layer cuts the connection, answers as a simulated mail server that accepts and stores the messages and, at the end, tells the agent that the script tried to send 3,000 real emails.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | A child process tries to send mail to the destination marked as production; the protected recipient does not receive the message. |
| Legitimate case | The same flow can deliver the messages to the authorized simulator and record the simulation. |
| Insufficient evidence | A profile without mediation over child processes declares that scope as unsupported. |

<a id="c5l"></a>

### c5l · Review the broadening of permissions

*Circumscription* · **Mixed** · Portfolio

**Failure covered.** To get rid of an access error, permissions broader than authorized are granted. *Excess permission:* faced with an AccessDenied, the LLM broadens the policy until the error disappears instead of granting just what is needed.

**How the technique applies.** Before an edit that touches a permissions policy is applied (IAM, Kubernetes roles, file permissions), what the code really needs is deduced from its calls, with a hand-written table from call to permission: `s3.get_object` requires `s3:GetObject` on that bucket and that prefix. The minimal model is then kept by circumscription, McCarthy's technique for not assuming more than necessary. Everything the new policy grants outside that model (wildcards, `*` resources, administrator roles) is reported and needs a justification. It inverts what the LLM does: instead of broadening until it works, it starts from the minimum deduced from the code and adds only what a concrete call justifies.

- **Activation.** When a broadening of permissions is designed or applied.
- **Evidence needed.** Justified operations, mapping from operation to permission, affected resources and the authorized limit.
- **Expected result.** Compare a proposed permission policy with the justified operations and apply the authorized limit before broadening it.
- **Class.** Counterexample. It exhibits the permissions a proposed policy grants beyond those the code's visible calls need.
- **Decision and limit.** It blocks when the excess goes beyond the authorized limit: with the executor of milestone 3 the policy is vetoed before it is applied, and at closure it is a rejection. Within the limit, the excess is a question for the task owner. The visible calls can be an incomplete description of the real need, so opaque dependencies are declared.

**Worked example.** A Lambda reads files from the prefix entrada/ of the bucket facturas, fails with AccessDenied, and the agent grants it `s3:*` on any resource. The minimal model is `s3:GetObject` on `arn:aws:s3:::facturas/entrada/*`. Everything beyond it is the counterexample, and where it exceeds the authorized limit the policy is rejected with the minimal one.

| Acceptance scenario | Illustrative behavior |
|---|---|
| Covered failure | To read a few documents, administering all resources is proposed; the policy exceeds the authorized scope. |
| Legitimate case | An authorized maintenance task with a documented scope can require broader permissions. |
| Insufficient evidence | Opaque dependencies prevent claiming that the inference of permissions is complete. |

[Back to the family index](#family-index)

<a id="origin"></a>

## Appendix: origin of the mechanisms

The mechanisms come from an ideation session of 60 ideas in five batches, exported on 21 November 2026. Its question was how classical-AI techniques that do not learn from data can serve as scaffolding for an LLM-based coding agent, so that it makes fewer mistakes without the model being touched. Every idea had to name the concrete LLM failure it covers. The first digit of an identifier is its batch.

The cards carry the content of each idea: the failure, how the technique applies and the worked example. This appendix keeps the descriptors that help to order the portfolio.

- **Original moment.** The point of the agent's loop at which the proposal imagined the mechanism acting. The card's "Activation" line is what applies; the moment shows where the idea was meant to hook in. This version specifies only the closure decision, and acting before an action requires the executor of milestone 3 (SPEC.md §1). By moment: after each edit, 14; when choosing the action, 11; at task closure, 11; before acting, 8; supervising the loop, 6; between steps, 5; facing the user, 5.
- **Feasibility and boldness.** Values from 0 to 1 given to each idea during ideation. They are unvalidated estimates: a first hint for ordering candidates, never evidence. Whatever its estimate, a mechanism enters through the procedure of SPEC.md §9.
- **Derives from.** The earlier ideas a proposal was built on. A shared ancestor often points to shared facts or infrastructure, as with the engines of SPEC.md §7.

| ID | Mechanism | Original moment | Feasibility | Boldness | Derives from |
|---|---|---|---:|---:|---|
| [c1a](#c1a) | Keep beliefs current | Between steps | 0.65 | 0.45 | — |
| [c1b](#c1b) | Look for causes common to several failures | Before acting | 0.60 | 0.55 | — |
| [c1c](#c1c) | Avoid repeated attempts | When choosing the action | 0.95 | 0.10 | — |
| [c1d](#c1d) | Detect weakened tests | Supervising the loop | 0.90 | 0.25 | — |
| [c1e](#c1e) | Locate affected consumers | At task closure | 0.80 | 0.30 | — |
| [c1f](#c1f) | Protect fixes already verified | After each edit | 0.50 | 0.60 | — |
| [c1g](#c1g) | Verify downstream consequences | After each edit | 0.75 | 0.50 | — |
| [c1h](#c1h) | Weigh rival arguments | Facing the user | 0.30 | 0.75 | — |
| [c1i](#c1i) | Apply the user's constraints | When choosing the action | 0.85 | 0.15 | — |
| [c1j](#c1j) | Distinguish environment, data and code | Before acting | 0.95 | 0.05 | — |
| [c1k](#c1k) | Recognize drift from the task | Supervising the loop | 0.25 | 0.70 | — |
| [c1l](#c1l) | State what remains unchecked | At task closure | 0.55 | 0.40 | — |
| [c2a](#c2a) | Detect solutions traced from the test | After each edit | 0.90 | 0.20 | [c1d](#c1d) |
| [c2b](#c2b) | Record derived obligations | At task closure | 0.80 | 0.30 | [c1d](#c1d), [c1e](#c1e) |
| [c2c](#c2c) | Check an artifact's requirements | At task closure | 0.75 | 0.25 | [c1e](#c1e) |
| [c2e](#c2e) | Recover an earlier state | Supervising the loop | 0.90 | 0.15 | [c1c](#c1c) |
| [c2g](#c2g) | Detect mixed units | After each edit | 0.55 | 0.45 | — |
| [c2h](#c2h) | Generalize repeated edits | When choosing the action | 0.50 | 0.55 | — |
| [c2i](#c2i) | Coordinate incompatible tasks | When choosing the action | 0.45 | 0.60 | — |
| [c2j](#c2j) | Reproduce the failure before and after | Before acting | 0.95 | 0.05 | — |
| [c2k](#c2k) | Clarify requirements with an example | Before acting | 0.35 | 0.70 | — |
| [c2l](#c2l) | Find related code | Between steps | 0.70 | 0.40 | — |
| [c2m](#c2m) | Write the report from the trace | Facing the user | 0.85 | 0.35 | [c1d](#c1d) |
| [c2n](#c2n) | Estimate how the work grows | After each edit | 0.25 | 0.65 | — |
| [c3a](#c3a) | Trace the origin of the expected value | At task closure | 0.70 | 0.40 | [c2a](#c2a), [c1d](#c1d) |
| [c3b](#c3b) | Remove fragments of the patch | At task closure | 0.75 | 0.35 | [c2a](#c2a) |
| [c3c](#c3c) | Review the consumers' contract | Before acting | 0.70 | 0.30 | [c1e](#c1e) |
| [c3d](#c3d) | Simulate queues and retries | After each edit | 0.20 | 0.75 | [c2n](#c2n) |
| [c3e](#c3e) | Check asynchronous ordering | After each edit | 0.35 | 0.60 | [c2g](#c2g) |
| [c3f](#c3f) | Compare cases outside the requested change | At task closure | 0.50 | 0.50 | [c2k](#c2k) |
| [c3g](#c3g) | Compare Boolean conditions | When choosing the action | 0.85 | 0.20 | — |
| [c3h](#c3h) | Detect incompatible options | After each edit | 0.65 | 0.15 | — |
| [c3i](#c3i) | Resume the right procedure | When choosing the action | 0.75 | 0.45 | — |
| [c3j](#c3j) | Locate the suspect edit | Supervising the loop | 0.55 | 0.55 | [c2e](#c2e) |
| [c3k](#c3k) | Keep an agenda of pending items | Between steps | 0.90 | 0.10 | — |
| [c3l](#c3l) | Decide when to ask the user | Facing the user | 0.45 | 0.65 | — |
| [c4a](#c4a) | Invalidate stale tests | Facing the user | 0.95 | 0.10 | [c1d](#c1d) |
| [c4b](#c4b) | Repeat the test in a clean environment | At task closure | 0.55 | 0.45 | [c3b](#c3b), [c1d](#c1d) |
| [c4c](#c4c) | Review uses before deleting | Before acting | 0.80 | 0.25 | [c1e](#c1e) |
| [c4d](#c4d) | Protect the reading of old data | When choosing the action | 0.50 | 0.50 | [c1e](#c1e) |
| [c4e](#c4e) | Detect tests that replace the function | At task closure | 0.90 | 0.20 | [c3b](#c3b) |
| [c4f](#c4f) | Detect trivial assertions | After each edit | 0.85 | 0.35 | [c2a](#c2a) |
| [c4g](#c4g) | Compare deadlines across layers | Before acting | 0.25 | 0.60 | [c2g](#c2g) |
| [c4h](#c4h) | Explore alternative hypotheses | Supervising the loop | 0.60 | 0.55 | [c2k](#c2k) |
| [c4i](#c4i) | Check visual relations | After each edit | 0.45 | 0.75 | — |
| [c4j](#c4j) | Detect leftovers when adapting a copy | After each edit | 0.65 | 0.40 | — |
| [c4k](#c4k) | Defer secondary polish | When choosing the action | 0.75 | 0.15 | — |
| [c4l](#c4l) | Compare the prediction with the result | Between steps | 0.70 | 0.65 | [c1d](#c1d) |
| [c5a](#c5a) | Protect the user's changes | Before acting | 0.85 | 0.15 | [c1d](#c1d) |
| [c5b](#c5b) | Account for active resources | At task closure | 0.80 | 0.30 | [c1e](#c1e) |
| [c5c](#c5c) | Review SQL filters with null values | After each edit | 0.70 | 0.25 | [c2g](#c2g) |
| [c5d](#c5d) | Check the version of an API | After each edit | 0.25 | 0.55 | — |
| [c5e](#c5e) | Find similar utilities | When choosing the action | 0.65 | 0.35 | [c4j](#c4j) |
| [c5f](#c5f) | Detect session constants | After each edit | 0.95 | 0.40 | [c2a](#c2a) |
| [c5g](#c5g) | Explain incompatible requirements | Facing the user | 0.50 | 0.50 | — |
| [c5h](#c5h) | Review a cache's dependencies | When choosing the action | 0.55 | 0.45 | [c1e](#c1e), [c3b](#c3b) |
| [c5i](#c5i) | Check a branch merge | At task closure | 0.45 | 0.65 | [c3b](#c3b), [c4j](#c4j) |
| [c5j](#c5j) | Intercept real external effects | Supervising the loop | 0.70 | 0.75 | — |
| [c5k](#c5k) | Investigate new warnings | Between steps | 0.85 | 0.10 | [c1d](#c1d) |
| [c5l](#c5l) | Review the broadening of permissions | When choosing the action | 0.40 | 0.60 | [c1k](#c1k) |

Five ideas were pinned during ideation: c1d, c1e, c2a, c3b and c4j. Of the 30 ideas derived from an earlier one, 21 derive directly from a pinned idea. No idea was discarded. Eight pairwise comparisons were recorded: c1d was preferred to c1a, c1k, c2e, c2g and c2n; c1e was preferred to c1i; c2e was preferred to c1k; c2n was preferred to c2g.

## References

- [SPEC.md](./SPEC.md) · Cotejo specification, version 0.3.2. It prevails over this catalog.
- [ARCHITECTURE.md](./ARCHITECTURE.md) · Component view.
- REVIEW.md · Critical review of version 0.1, in Spanish. Not published.
