"""The Reporter's code parts, tested without an LLM."""

from unittest.mock import patch

from behavioral_qa.reporter import build_issues, valid_groups


def bug(rule, text, severity="high", step=3):
    return {"rule": rule, "bug": text, "severity": severity, "evidence": f'step {step}: "x"', "steps": [step]}


RESULTS = [
    {"id": "TC1", "title": "cart", "bugs": [bug("R1", "total ignores quantity")]},
    {"id": "TC2", "title": "coupon", "bugs": [bug("R1", "total wrong for 2 laptops"), bug("R2", "coupon wrong", "medium")]},
    {"id": "TC3", "title": "email", "bugs": [bug("R3", "no email accepted"), bug("R3", "bad email accepted", "low")]},
]


def test_valid_groups_needs_every_report_exactly_once():
    assert valid_groups([[1, 3], [2]], 3)
    assert not valid_groups([[1, 2]], 3)          # report 3 missing
    assert not valid_groups([[1, 2], [2, 3]], 3)  # report 2 twice
    assert not valid_groups("nonsense", 3)


def test_merges_same_bug_and_keeps_different_bugs_under_one_rule():
    # LLM answers per rule with 2+ reports: R1 -> one bug, R3 -> two different bugs.
    answers = iter([{"groups": [[1, 2]]}, {"groups": [[1], [2]]}])
    with patch("behavioral_qa.reporter.ask_json", side_effect=lambda *a, **k: next(answers)):
        issues = build_issues(RESULTS)
    assert len(issues) == 4                                    # 5 reports -> 4 issues
    first = issues[0]
    assert first["rule"] == "R1" and first["found_by"] == ["TC1", "TC2"]   # found twice -> ranked first
    assert [i["severity"] for i in issues] == ["high", "high", "medium", "low"]
    assert [i["id"] for i in issues] == ["I1", "I2", "I3", "I4"]


def test_bad_llm_answer_merges_nothing():
    with patch("behavioral_qa.reporter.ask_json", return_value={"groups": [[1]]}):   # leaves report 2 out
        issues = build_issues(RESULTS)
    assert len(issues) == 5
