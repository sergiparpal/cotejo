# Cotejo

Cotejo is a harness that checks, when a coding agent ends its turn, what can be considered verified in the version it delivers, without modifying or retraining the LLM. The first profile covers one host agent with session-start and end-of-turn hooks, a local Git repository, Python code and pytest.

## Documents

- `SPEC.md` defines the scope, the decision rules, the default policy and the acceptance cases. It prevails over any other document.
- `ARCHITECTURE.md` shows the components and the sequence of a closure.
- `CATALOG.md` describes the 60 mechanisms. Only c4a, c1d and c1e are in scope; read their cards to understand the intent of the MVP. The other 57 are a portfolio of candidates, not scope. If a card contradicts `SPEC.md`, apply `SPEC.md`.
- `PROMPT.md`, in Spanish, splits the work into three sessions, each ending with a stop for the task owner's review. Blocks marked «Para quien encarga» are notes for the task owner, not instructions.
- `REVIEW.md`, in Spanish, explains why the design is what it is; its section references point to version 0.1. It is a local support document: it is git-ignored, it must never be committed or published, and it may be missing from a clone or worktree.

## Language

- Everything stored in the repository is in English: code, identifiers, script messages, commit messages, README, documentation and the explanations of the cases.
- Talk to the task owner in Spanish. They use the Spanish column of the glossary at the end of `SPEC.md`; when one of their terms has an entry there, apply the definition in `SPEC.md`.

## Commands

- `uv sync` installs the pinned toolchain: Python 3.12, pytest and pyright.
- `uv run python acceptance/validate.py -v` checks that the acceptance cases follow `acceptance/FORMAT.md` and that each example repository behaves as its case states. It never runs Cotejo.

## How to work

- Before starting, inspect the repository, the documents and the Git state, and keep existing work. Summarize the plan in a few lines.
- Work only on the session the task owner hands over, and stop when its deliverables are done. Do not chain one session into the next.
- Resolve reversible implementation decisions following the project's conventions, and record them. If an ambiguity changes the required behavior, stop and ask.
- Do not widen the scope. Out of scope: the executor with pre-action control, the planner, sharing runs between mechanisms, dependency-based invalidation, a custom static analyzer and the other 57 mechanisms.
- Once the acceptance cases are frozen under a Git tag, only the task owner can change them. If a case looks wrong or contradicts `SPEC.md`, stop and ask. A case that does not pass is reported as not passed; the case is never adjusted.
- Never enable Cotejo's own hooks in this repository: they would block the development session with a half-built verifier. Test them in a separate example repository.
