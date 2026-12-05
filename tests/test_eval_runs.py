"""The eval averages, tested without running any agent."""

from eval_runs import fmt, summarize


def test_average_skips_missing_values():
    cards = [{"recall": 1.0, "precision": None, "tokens": 100},
             {"recall": 0.5, "precision": 0.8, "tokens": 300}]
    avg = summarize(cards)
    assert avg["recall"] == 0.75 and avg["precision"] == 0.8 and avg["tokens"] == 200
    assert avg["seconds"] is None


def test_formatting():
    assert fmt("recall", 0.75) == "75%" and fmt("tokens", 31654) == "31,654" and fmt("duplicates", 0.4) == "0.4"
