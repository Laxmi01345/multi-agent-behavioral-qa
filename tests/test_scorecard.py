"""The scorecard maths, tested with a made-up run (no LLM, no browser)."""

from evaluate import scorecard

KNOWN = [{"id": "B1"}, {"id": "B2"}, {"id": "B3"}]
RUN = {
    "rules": ["Rule A.", "Rule B."],
    "test_cases": [{"rule": "Rule A."}, {"rule": "rule a"}],          # rule B has no test case
    "results": [
        {"verdict": "fail", "bugs": [{"bug": "x"}, {"bug": "y"}]},
        {"verdict": "fail", "bugs": [{"bug": "z"}, {"bug": "w"}]},
        {"verdict": "incomplete", "bugs": []},
    ],
}


def test_recall_precision_duplicates():
    # 4 reports: two about B2, one about B1, one false alarm. B3 missed.
    card = scorecard(RUN, KNOWN, ["B2", "B2", "B1", None])
    assert card["recall"] == 2 / 3
    assert card["precision"] == 3 / 4
    assert card["duplicates"] == 1
    assert card["false_alarms"] == 1
    assert card["missed"] == ["B3"]


def test_coverage_and_completion():
    card = scorecard(RUN, KNOWN, [None] * 4)
    assert card["rule_coverage"] == 1 / 2
    assert card["completion"] == 2 / 3


def test_no_answer_key_means_no_recall():
    assert "recall" not in scorecard(RUN, None, [])
