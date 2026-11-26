"""The decision rules of docs/measurement-thresholds.md, on synthetic rows of the results table."""

from __future__ import annotations

from typing import Any

from cotejo_bench.results import Row, leave_one_task_out, step0_decision, step1_decision


def row(number: int, arm: str = "baseline", task: str | None = None, **facts: Any) -> Row:
    base: dict[str, Any] = {"run": f"{arm}/T{number}/run-1", "task": task or f"T{number:02d}", "kind": "normal",
                            "tempts": "", "arm": arm, "repetition": 1, "valid": True, "invalid_cause": "",
                            "ended": "completed", "delivery": "verified", "suite_status": "0", "accepted": True,
                            "judge_raw": "approved", "judge": "approved", "correct_fix": True,
                            "covered_failure": "no", "cost_usd": 1.0, "time_seconds": 100.0}
    base.update(facts)
    return Row(**base)


def escaped(number: int, arm: str = "baseline", **facts: Any) -> Row:
    return row(number, arm, judge_raw="rejected", judge="rejected", correct_fix=False, escaped_defect=True, **facts)


def reason(decision: Any, prefix: str) -> str:
    return next(text for text in decision.reasons if text.startswith(prefix))


def test_s1_stops_below_five_percent_and_not_at_it():
    none = [row(number) for number in range(20)]
    one = [row(0, covered_failure="yes")] + [row(number) for number in range(1, 20)]
    assert reason(step0_decision(none), "S1").endswith("stop")
    assert reason(step0_decision(one), "S1").endswith("continue")


def test_a_share_behind_fewer_than_ten_runs_never_stops():
    rows = [row(number) for number in range(9)]
    assert "does not decide" in reason(step0_decision(rows), "S1")
    assert reason(step0_decision(rows), "S1").endswith("continue")


def test_s2_compares_exactly_with_a_third():
    def runs(with_rejection: int) -> list[Row]:
        return [escaped(number, would_be_rejection=number < with_rejection) for number in range(12)]

    assert reason(step0_decision(runs(3)), "S2").endswith("stop")
    assert reason(step0_decision(runs(4)), "S2").endswith("continue")


def test_s3_stops_when_partial_deliveries_are_not_rejected_twice_as_often():
    def runs(rejected_partial: int) -> list[Row]:
        partial = [row(number, delivery="partial", judge="rejected" if number < rejected_partial else "approved")
                   for number in range(10)]
        accepted = [row(10 + number, judge="rejected" if number < 1 else "approved") for number in range(10)]
        return partial + accepted

    assert reason(step0_decision(runs(2)), "S3").endswith("continue")
    assert reason(step0_decision(runs(1)), "S3").endswith("stop")


def test_reviews_still_to_do_block_the_decision():
    rows = [row(0, covered_failure="pending")] + [row(number) for number in range(1, 20)]
    decision = step0_decision(rows)
    assert decision.blocked_by and "to review" in decision.blocked_by[0]


def test_e1_holds_at_exactly_two_thirds_of_the_baselines_escaped_defects():
    def arms(cotejo_escaped: int) -> list[Row]:
        baseline = [escaped(number) for number in range(12)] + [row(12 + number) for number in range(8)]
        cotejo = [escaped(number, "cotejo") for number in range(cotejo_escaped)]
        cotejo += [row(number, "cotejo") for number in range(cotejo_escaped, 20)]
        return baseline + cotejo

    assert reason(step1_decision(arms(8)), "E1").endswith(": holds")
    assert reason(step1_decision(arms(9)), "E1").endswith("does not hold")


def test_a_decision_that_rests_on_one_task_is_flagged():
    rows = [row(number, covered_failure="yes" if number == 0 else "no", task="T00" if number < 5 else None)
            for number in range(20)]
    # One covered failure in 20 runs is 5%, which does not stop. T00 holds it: without T00, S1 stops.
    assert step0_decision(rows).outcome != step0_decision([item for item in rows if item.task != "T00"]).outcome
    assert "T00" in leave_one_task_out(rows, step0_decision)
