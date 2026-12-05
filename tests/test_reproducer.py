"""The Reproducer's replay instructions, tested without an LLM or a browser."""

from behavioral_qa.reproducer import replay_goal

ISSUE = {"bug": "Coupon charges 10%", "rule": "Coupon SAVE10 gives 10% off the total.",
         "source": {"steps": [3]}}
HISTORY = ["1. click Add Laptop  -> clicked 'Add Laptop'",
           "2. fill code SAVE10 -> filled 'code' with 'SAVE10'",
           "3. click Apply coupon  -> clicked 'Apply coupon'",
           "4. reported bug: total is $100",
           "5. click Checkout  -> clicked 'Checkout'"]


def test_replays_steps_up_to_the_evidence_only():
    goal = replay_goal(ISSUE, HISTORY)
    assert "Apply coupon" in goal and "Checkout" not in goal   # steps after the evidence are not needed
    assert "reported bug" not in goal                          # the old verdict is not given to the new tester
    assert ISSUE["rule"] in goal


def test_replay_that_runs_out_of_llm_calls_is_not_checked_rather_than_dropped():
    from unittest.mock import patch
    from behavioral_qa.reproducer import reproduce
    issue = {**ISSUE, "id": "I1"}
    tc = {"start_url": "http://shop/"}
    site = {"rules": [ISSUE["rule"]], "allowed_domains": ["shop"]}
    limits = {"max_steps": 5, "pause_seconds": 0}
    with patch("behavioral_qa.reproducer.run_worker", return_value={"steps": 2, "out_of_llm": True}):
        outcome = reproduce(issue, {"history": HISTORY}, tc, site, limits)
    assert outcome["reproduced"] is None          # kept as "not replayed", not dropped as a fluke
