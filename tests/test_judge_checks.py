"""The Judge's evidence check, tested with a made-up log (no LLM, no browser)."""

from behavioral_qa.judge import check_evidence, format_log

RULES = ["Coupon SAVE10 gives 10% off the total."]
LOG = [
    {"step": 1, "did": "click 'Add to cart'", "page": "Cart: Laptop $1000 Total: $1000"},
    {"step": 2, "did": "fill coupon SAVE10", "page": "Cart: Laptop $1000 Total: $1000"},
    {"step": 3, "did": "click 'Apply'", "page": "Coupon applied. Total:  $100"},
]


def bug(**changes):
    good = {"rule": 1, "bug": "SAVE10 charges 10% instead of 10% off", "steps": [3],
            "quote": "total: $100", "severity": "high"}
    return {**good, **changes}


def test_keeps_a_bug_whose_quote_is_on_the_cited_page():
    accepted, rejected = check_evidence([bug()], LOG, RULES)
    assert len(accepted) == 1 and not rejected
    assert accepted[0]["rule"] == RULES[0]        # rule 1, in the spec's own wording


def test_rejects_a_quote_that_is_not_on_the_page():
    accepted, rejected = check_evidence([bug(quote="Total: $900")], LOG, RULES)
    assert not accepted and rejected[0]["reason"] == "quote is not on the cited pages"


def test_rejects_unknown_steps_and_unknown_rules():
    _, rejected = check_evidence([bug(steps=[9]), bug(rule=5)], LOG, RULES)
    assert [r["reason"] for r in rejected] == ["cites steps that are not in the log",
                                               "names a rule that is not in the spec"]


def test_log_repeats_page_text_only_when_it_changes():
    text = format_log(LOG)
    assert text.count("Laptop $1000") == 1 and "(same as the previous step)" in text
