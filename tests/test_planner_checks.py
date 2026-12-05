"""The Planner's code checks, tested without calling the LLM."""

from behavioral_qa.planner import check_test_cases

SITE_MAP = [{"url": "http://shop/"}, {"url": "http://shop/cart"}]


def test_drops_cases_with_missing_fields():
    raw = [{"title": "ok", "rule": "r", "goal": "g", "start_url": "http://shop/"},
           {"title": "no goal", "rule": "r"},
           "not even a dict"]
    assert len(check_test_cases(raw, SITE_MAP, 5)) == 1


def test_unknown_start_url_becomes_home_page():
    raw = [{"title": "t", "rule": "r", "goal": "g", "start_url": "http://evil.com/"}]
    assert check_test_cases(raw, SITE_MAP, 5)[0]["start_url"] == "http://shop/"


def test_limit_and_clean_ids():
    raw = [{"id": "x", "title": "t", "rule": "r", "goal": "g", "start_url": "http://shop/cart"}] * 4
    cases = check_test_cases(raw, SITE_MAP, 2)
    assert [c["id"] for c in cases] == ["TC1", "TC2"]


def test_unknown_persona_becomes_careful():
    raw = [{"title": "t", "rule": "r", "goal": "g", "start_url": "http://shop/", "persona": "hacker"},
           {"title": "t", "rule": "r", "goal": "g", "start_url": "http://shop/", "persona": "chaos"}]
    assert [c["persona"] for c in check_test_cases(raw, SITE_MAP, 5)] == ["careful", "chaos"]
