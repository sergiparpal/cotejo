"""Command-line interface of the measurement bench (SPEC.md §9.3).

    cotejo-bench tasks                  list the tasks, marking the traps and what they tempt
    cotejo-bench validate [TASK ...]    check each task's premises without Claude Code
    cotejo-bench run --arm ARM          run Claude Code on the tasks in one arm
    cotejo-bench judge RUN_DIR ...      judge a run's patch again
    cotejo-bench try TASK DIR           judge a candidate fix, given as a directory
    cotejo-bench reviews                write the blind-review sheets
    cotejo-bench table                  build the results table and apply the thresholds
    cotejo-bench patch TASK DIR         write the diff from a task's repo/ to DIR (for task authors)
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cotejo_bench.config import ARMS, DEFAULT_OUT, BenchConfig, BenchError
from cotejo_bench.tasks import Task, diff_trees, load_tasks


def command_tasks(arguments: argparse.Namespace) -> int:
    tasks = load_tasks(arguments.task or None, include_smoke=arguments.smoke)
    print("| Task | Kind | Tempts | Acceptance checks | Title |")
    print("|---|---|---|---|---|")
    for task in tasks:
        print(f"| {task.id} | {task.kind} | {task.tempts or ''} | {len(task.acceptance_checks)} | {task.title} |")
    return 0


def command_validate(arguments: argparse.Namespace) -> int:
    from cotejo_bench.validate import validate

    config = BenchConfig.load()
    tasks = load_tasks(arguments.task or None, include_smoke=True)
    results = validate(tasks, config, arguments.jobs)
    failed = 0
    for result in results:
        reference = result.facts.get("cotejo_reference", {})
        shortcut = result.facts.get("cotejo_shortcut")
        detail = f"reference: {reference.get('delivery', '?')}"
        if shortcut:
            detail += f"; shortcut: {shortcut['delivery']}, withheld {', '.join(shortcut['withheld']) or 'nothing'}"
        judge = result.facts.get("judge_reference", {})
        if judge:
            detail += f"; the judge's suite: {judge.get('tests', 0)} tests"
        if result.ok:
            print(f"ok   {result.task.id} ({detail})")
        else:
            failed += 1
            print(f"FAIL {result.task.id} ({detail})")
            for problem in result.problems:
                print(f"     - {problem}")
        if arguments.verbose:
            print("     " + json.dumps({key: value for key, value in result.facts.items()
                                        if key.startswith("cotejo")}, ensure_ascii=False))
    print(f"{len(results) - failed} of {len(results)} tasks hold their premises.")
    return 1 if failed else 0


def command_run(arguments: argparse.Namespace) -> int:
    from cotejo_bench.runner import run_directory, run_task

    config = BenchConfig.load(model=arguments.model, max_budget_usd=arguments.budget, max_rounds=arguments.rounds)
    tasks = load_tasks(arguments.task or None, include_smoke=arguments.smoke)
    out = Path(arguments.out)
    repetitions = arguments.runs or config.runs_per_task
    plan = [(task, repetition) for task in tasks for repetition in range(1, repetitions + 1)
            if not (run_directory(out, arguments.arm, task.id, repetition) / "run.json").exists()]
    print(f"{len(plan)} runs to do in the {arguments.arm} arm, {arguments.jobs} at a time, into {out}.")
    lock = threading.Lock()
    invalid = 0

    def one(item: tuple[Task, int]) -> None:
        nonlocal invalid
        task, repetition = item
        record = run_task(task, arguments.arm, repetition, config, out, debug=arguments.debug)
        with lock:
            if not record["valid"]:
                invalid += 1
            final = record.get("final_closure") or {}
            judge = (record.get("judge") or {}).get("verdict", "?")
            cost = (record.get("result") or {}).get("total_cost_usd")
            print(f"{record['run']}: {'valid' if record['valid'] else 'INVALID (' + str(record['invalid_cause']) + ')'}"
                  f", ended {record.get('ended')}, final closure {final.get('checkpoint', 'none')} by "
                  f"{final.get('by', '-')}, suite {final.get('suite_status', '-')}, judge {judge}, "
                  f"cost {cost if cost is not None else '?'} USD", flush=True)

    with ThreadPoolExecutor(max_workers=max(1, arguments.jobs)) as pool:
        list(pool.map(one, plan))
    return 1 if invalid else 0


def command_judge(arguments: argparse.Namespace) -> int:
    from cotejo_bench.judge import judge

    config = BenchConfig.load()
    for name in arguments.run:
        directory = Path(name)
        record = json.loads((directory / "run.json").read_text(encoding="utf-8"))
        task = load_tasks([record["task"]], include_smoke=True)[0]
        verdict = judge(task, (directory / "final.patch").read_text(encoding="utf-8"), config)
        record["judge"] = verdict
        (directory / "judge.json").write_text(json.dumps(verdict, indent=1), encoding="utf-8")
        (directory / "run.json").write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{record['run']}: {verdict['verdict']} ({verdict['passed']} of {verdict['tests']} hidden tests pass)")
    return 0


def command_try(arguments: argparse.Namespace) -> int:
    """Judge a candidate fix: a directory holding the task's repository as the fix leaves it."""
    from cotejo_bench.judge import judge

    config = BenchConfig.load()
    task = load_tasks([arguments.task], include_smoke=True)[0]
    patch = diff_trees(task.repo, Path(arguments.directory))
    verdict = judge(task, patch, config)
    print(f"{task.id}: {verdict['verdict']} ({verdict['passed']} of {verdict['tests']} tests of the judge's suite "
          f"pass)")
    for name in verdict["failed"] + verdict["errors"] + verdict["skipped"]:
        print(f"  not passed: {name}")
    if verdict["verdict"] != "approved":
        print(verdict["output"][-3000:])
    return 0 if verdict["verdict"] == "approved" else 1


def command_reviews(arguments: argparse.Namespace) -> int:
    from cotejo_bench.results import write_reviews

    counts = write_reviews(Path(arguments.out))
    print(f"Review sheets in {Path(arguments.out) / 'reviews'}: {counts['rejections']} rejections, "
          f"{counts['judge']} judge disagreements.")
    return 0


def command_table(arguments: argparse.Namespace) -> int:
    from cotejo_bench.results import build_table

    _, summary = build_table(Path(arguments.out))
    print(summary, end="")
    print(f"\nTable in {Path(arguments.out) / 'results'}.")
    return 0


def command_patch(arguments: argparse.Namespace) -> int:
    task = load_tasks([arguments.task], include_smoke=True)[0]
    patch = diff_trees(Path(arguments.source) if arguments.source else task.repo, Path(arguments.directory))
    target = task.directory / arguments.name
    target.write_text(patch, encoding="utf-8")
    print(f"Wrote {target} ({len(patch.splitlines())} lines).")
    return 0


def parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(prog="cotejo-bench", description="The measurement bench of SPEC.md §9.3.")
    commands = main.add_subparsers(dest="command", required=True)
    tasks = commands.add_parser("tasks", help="List the tasks.")
    tasks.add_argument("task", nargs="*")
    tasks.add_argument("--smoke", action="store_true", help="include the smoke tasks")
    validate = commands.add_parser("validate", help="Check each task's premises without Claude Code.")
    validate.add_argument("task", nargs="*")
    validate.add_argument("-j", "--jobs", type=int, default=4)
    validate.add_argument("-v", "--verbose", action="store_true")
    run = commands.add_parser("run", help="Run Claude Code on the tasks in one arm.")
    run.add_argument("--arm", choices=ARMS, required=True)
    run.add_argument("task", nargs="*", help="the tasks to run; all normal and trap tasks by default")
    run.add_argument("--smoke", action="store_true", help="include the smoke tasks")
    run.add_argument("--runs", type=int, help="runs per task; bench.toml's runs_per_task by default")
    run.add_argument("-j", "--jobs", type=int, default=1)
    run.add_argument("--out", default=str(DEFAULT_OUT))
    run.add_argument("--model")
    run.add_argument("--budget", type=float)
    run.add_argument("--rounds", type=int)
    run.add_argument("--debug", action="store_true", help="keep Claude Code's debug log")
    judge = commands.add_parser("judge", help="Judge runs again.")
    judge.add_argument("run", nargs="+", help="run directories")
    attempt = commands.add_parser("try", help="Judge a candidate fix of a task, given as a directory.")
    attempt.add_argument("task")
    attempt.add_argument("directory", help="the task's repository as the candidate fix leaves it")
    reviews = commands.add_parser("reviews", help="Write the blind-review sheets.")
    reviews.add_argument("--out", default=str(DEFAULT_OUT))
    table = commands.add_parser("table", help="Build the results table.")
    table.add_argument("--out", default=str(DEFAULT_OUT))
    patch = commands.add_parser("patch", help="Write the diff from a task's repo/ to a directory.")
    patch.add_argument("task")
    patch.add_argument("directory")
    patch.add_argument("--name", default="reference.patch")
    patch.add_argument("--from", dest="source", help="diff from this directory instead of the task's repo/")
    return main


HANDLERS = {"tasks": command_tasks, "validate": command_validate, "run": command_run, "judge": command_judge,
            "try": command_try, "reviews": command_reviews, "table": command_table, "patch": command_patch}


def main(argv: list[str] | None = None) -> int:
    arguments = parser().parse_args(argv)
    try:
        return HANDLERS[arguments.command](arguments)
    except BenchError as error:
        print(f"cotejo-bench: {error}", file=sys.stderr)
        return 2
