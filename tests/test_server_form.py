"""The URL + rules checks (used by the web UI and the MCP server), tested without starting a run."""

import pytest

from behavioral_qa.sites import make_site

PRESETS = [{"name": "local-shop", "url": "http://localhost:8000"}]


def test_guard_allows_only_the_typed_domain():
    site = make_site("https://shop.example.com/products", ["Rule A."], PRESETS)
    assert site["allowed_domains"] == ["shop.example.com"]
    assert site["name"] == "shop-example-com"


def test_known_site_keeps_its_name_for_the_answer_key():
    assert make_site("http://localhost:8000/", ["Rule A."], PRESETS)["name"] == "local-shop"


def test_blank_rules_are_dropped():
    assert make_site("http://localhost:8000", ["  ", "Rule A.", ""], PRESETS)["rules"] == ["Rule A."]


@pytest.mark.parametrize("url, rules", [
    ("localhost:8000", ["Rule A."]),            # no http://
    ("ftp://files.example.com", ["Rule A."]),   # not a website
    ("http://localhost:8000", ["   "]),         # no rules
    ("http://localhost:8000", ["r"] * 11),      # too many rules
])
def test_bad_forms_are_refused(url, rules):
    with pytest.raises(ValueError):
        make_site(url, rules, PRESETS)
