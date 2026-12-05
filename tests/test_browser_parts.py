"""Small browser helpers, tested without a browser."""

from behavioral_qa.browser import is_allowed


def test_guard_allows_subdomains_but_not_lookalikes():
    assert is_allowed("https://www.saucedemo.com/inventory.html", ["saucedemo.com"])
    assert not is_allowed("https://saucedemo.com.evil.io/", ["saucedemo.com"])
