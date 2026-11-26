"""The blind-review sheets: what a reviewer writes counts as written, or the table refuses the sheet."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from cotejo_bench.config import BenchError
from cotejo_bench.results import Reviews, write_reviews

REJECTIONS = "review_id,packet,confirmed,minutes,notes\n"
JUDGE = "review_id,packet,correct,minutes,notes\n"


def sheets(tmp_path: Path, rejections: str, judge: str = JUDGE, encoding: str = "utf-8") -> Path:
    directory = tmp_path / "reviews"
    directory.mkdir()
    (directory / "rejections.csv").write_text(rejections, encoding=encoding)
    (directory / "judge.csv").write_text(judge, encoding=encoding)
    (directory / "key.json").write_text(json.dumps({"Xa": {}, "Xb": {}, "Ja": {}}))
    return directory


def refusal(directory: Path) -> str:
    with pytest.raises(BenchError) as error:
        Reviews(directory)
    return str(error.value)


def test_answers_in_any_case_a_byte_order_mark_and_quoted_notes_are_read(tmp_path: Path):
    directory = sheets(tmp_path, REJECTIONS + 'Xa,packets/Xa.md, YES ,2.5,"true, as the run shows"\n'
                                              "Xb,packets/Xb.md,No,1,\n\n",
                       JUDGE + "Ja,packets/Ja.md,,,\n", encoding="utf-8-sig")
    reviews = Reviews(directory)
    assert reviews.rejections == {"Xa": "yes", "Xb": "no"}
    assert reviews.judgements == {"Ja": ""}  # Still to review.
    assert reviews.minutes() == 3.5


@pytest.mark.parametrize("answer", ["sí", "si", "y", "true", "x"])
def test_an_answer_other_than_yes_or_no_is_refused(tmp_path: Path, answer: str):
    directory = sheets(tmp_path, REJECTIONS + "Xa,packets/Xa.md,yes,1,\n", JUDGE + f"Ja,packets/Ja.md,{answer},2,\n")
    assert f"line 2 (Ja): correct is '{answer}'; write yes or no" in refusal(directory)


def test_a_sheet_separated_by_semicolons_is_refused(tmp_path: Path):
    directory = sheets(tmp_path, "review_id;packet;confirmed;minutes;notes\nXa;packets/Xa.md;yes;2;\n")
    assert "separated by semicolons" in refusal(directory)


@pytest.mark.parametrize("cells", ["yes,2,5,", "yes,2,true, as the run shows"])
def test_a_decimal_comma_or_a_note_with_commas_outside_quotes_is_refused(tmp_path: Path, cells: str):
    directory = sheets(tmp_path, REJECTIONS + f"Xa,packets/Xa.md,{cells}\n")
    assert "line 2 (Xa) has more cells than the header" in refusal(directory)


@pytest.mark.parametrize("minutes", ["3 min", "-1", "nan"])
def test_minutes_that_are_not_a_duration_are_refused(tmp_path: Path, minutes: str):
    directory = sheets(tmp_path, REJECTIONS + f"Xa,packets/Xa.md,yes,{minutes},\n")
    assert f"line 2 (Xa): minutes is '{minutes}'" in refusal(directory)


def test_a_repeated_unknown_or_missing_review_id_is_refused(tmp_path: Path):
    directory = sheets(tmp_path, REJECTIONS + "Xa,packets/Xa.md,yes,1,\nXa,packets/Xa.md,no,1,\n"
                                              "Xz,packets/Xz.md,no,1,\n,packets/Xb.md,no,1,\n")
    message = refusal(directory)
    assert "line 3 (Xa) repeats the review of line 2" in message
    assert "line 4 (Xz) is not a review that cotejo-bench reviews wrote" in message
    assert "line 5 has no review_id" in message


def test_the_lines_at_fault_in_both_sheets_are_named_at_once(tmp_path: Path):
    directory = sheets(tmp_path, REJECTIONS + "Xa,packets/Xa.md,sí,1,\n", JUDGE + "Ja,packets/Ja.md,yes,2,5,\n")
    message = refusal(directory)
    assert "rejections.csv cannot be read" in message and "line 2 (Xa): confirmed is 'sí'" in message
    assert "judge.csv cannot be read" in message and "line 2 (Ja) has more cells than the header" in message


def test_a_sheet_that_is_not_utf_8_is_refused(tmp_path: Path):
    directory = sheets(tmp_path, REJECTIONS + "Xa,packets/Xa.md,yes,1,sí\n", encoding="cp1252")
    assert "is not UTF-8" in refusal(directory)


def test_the_sheets_are_not_rewritten_over_an_answer_that_cannot_be_read(tmp_path: Path):
    directory = sheets(tmp_path, REJECTIONS + "Xa,packets/Xa.md,sí,1,\n")
    before = (directory / "rejections.csv").read_bytes()
    with pytest.raises(BenchError):
        write_reviews(tmp_path)
    assert (directory / "rejections.csv").read_bytes() == before
