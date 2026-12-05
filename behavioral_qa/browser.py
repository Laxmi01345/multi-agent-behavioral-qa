"""The agents' eyes (observe) and hands (act), plus the domain guard."""

import json
from urllib.parse import urlparse

MAX_PAGE_TEXT = 3000   # characters of page text sent to the LLM, to keep each call small
MAP_PAGE_TEXT = 800    # shorter text per page in the site map, so many pages fit in one Planner call
SPA_RENDER_MS = 600    # extra wait after an action, for pages that redraw themselves (React, Vue)


def is_allowed(url: str, allowed_domains: list[str]) -> bool:
    """Guard: True only if the URL's domain is on the allowed list."""
    host = urlparse(url).hostname or ""
    return any(host == d or host.endswith("." + d) for d in allowed_domains)


def _label(element) -> str:
    """The text a user would read on a button or link (or its accessible name, for icon buttons)."""
    text = element.inner_text().strip()
    return text or element.get_attribute("aria-label") or element.get_attribute("title") or ""


def describe(page) -> dict:
    """Everything a user can see and use on the current page, as plain data."""
    fields = []
    for i in page.query_selector_all("input:not([type=hidden]), textarea, select"):
        name = i.get_attribute("name") or i.get_attribute("placeholder") or i.get_attribute("id")
        if name:
            fields.append(name)
    return {
        "url": page.url,
        "title": page.title(),
        # <button> elements, plus <input type="submit"> / <input type="button"> (their label is their value).
        "buttons": [b for b in (_label(e) for e in page.query_selector_all("button")) if b]
                   + [v for v in (e.get_attribute("value")
                                  for e in page.query_selector_all("input[type=submit], input[type=button]")) if v],
        "links": [a for a in (_label(e) for e in page.query_selector_all("a")) if a],
        "fields": fields,
        "text": " ".join(page.inner_text("body").split())[:MAP_PAGE_TEXT],   # what the page says (prices etc.)
    }


def observe(page) -> str:
    """Turn the current page into text the LLM can read."""
    d = describe(page)
    text = page.inner_text("body")[:MAX_PAGE_TEXT]
    return (
        f"URL: {d['url']}\n"
        f"PAGE TEXT:\n{text}\n"
        f"BUTTONS: {d['buttons']}\n"
        f"LINKS: {d['links']}\n"
        f"FIELDS: {d['fields']}"
    )


def settle(page, seconds: float = 5) -> None:
    """Wait for the page to finish loading. Some sites never go fully quiet (a slow backend,
    live updates), so wait at most a few seconds and then carry on with what is on screen."""
    try:
        page.wait_for_load_state("networkidle", timeout=seconds * 1000)
    except Exception:
        pass
    # Single-page apps (React, Vue) redraw the page without loading a new one, so "network idle" can come
    # before the new content is on screen. A short pause makes sure we read the page AFTER it changed.
    page.wait_for_timeout(SPA_RENDER_MS)


def open_page(page, url: str) -> None:
    page.goto(url, wait_until="load", timeout=30000)
    settle(page)


def follow_route(page, route: list[str]) -> None:
    """Open route[0], then click the links route[1:] one by one, like a user would."""
    open_page(page, route[0])
    for href in route[1:]:
        page.locator(f"a[href={json.dumps(href)}]").first.click(timeout=5000)
        settle(page)


def act(page, action: dict) -> str:
    """Do a click or fill in the browser. Returns a short note on what happened."""
    target = action.get("target", "")
    if action["action"] == "click":
        for element in (
            page.get_by_role("button", name=target, exact=True),
            page.get_by_role("link", name=target, exact=True),
            page.get_by_text(target, exact=True),
            # The agent sometimes names an element by its id / name / test id instead of its label.
            page.locator(f"[id={json.dumps(target)}], [name={json.dumps(target)}], [data-test={json.dumps(target)}]"),
        ):
            if element.count():
                element.first.click(timeout=5000)
                settle(page)
                return f"clicked '{target}'"
        return f"no button or link called '{target}'"
    if action["action"] == "fill":
        value = action.get("value", "")
        for element in (
            page.locator(f"[name='{target}']"),
            page.get_by_placeholder(target, exact=True),
            page.locator(f"[id='{target}']"),
        ):
            if element.count():
                element.first.fill(value, timeout=5000)
                return f"filled '{target}' with '{value}'"
        return f"no field called '{target}'"
    if action["action"] == "back":
        page.go_back()
        settle(page)
        return "went back to the previous page"
    return f"unknown action '{action['action']}'"
