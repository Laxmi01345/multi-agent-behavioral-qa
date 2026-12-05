"""Mapper (plain code, no LLM): follow links and record what is on each page.

Pages are reached the way a user reaches them: open the start page, then CLICK links.
Typing the address directly fails on many single-page apps (React, Vue), so every page
also records its "route": the start URL plus the links clicked to get there.
"""

from playwright.sync_api import sync_playwright

from behavioral_qa.browser import describe, follow_route, is_allowed

# Never follow links that could change or destroy data just by being visited.
RISKY_WORDS = ("logout", "log-out", "signout", "delete", "remove", "reset")


def map_site(start_url: str, allowed_domains: list[str], max_pages: int = 10, emit=None) -> list[dict]:
    """Visit pages breadth-first (closest pages first) and return one description per page.
    emit: optional function that receives progress events (see pipeline.py)."""
    emit = emit or (lambda e: print(f"  [mapper] {e.get('url') or e.get('text')}"))
    site_map = []
    to_visit = [[start_url]]          # each entry is a route: [start_url, link href, link href, ...]
    seen = set()
    queued = {start_url}              # addresses already waiting in to_visit, so each is queued once

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()

        while to_visit and len(site_map) < max_pages:
            route = to_visit.pop(0)
            try:
                follow_route(page, route)
            except Exception as e:
                emit({"type": "mapper_error", "text": f"could not reach {' -> '.join(route)}: {str(e)[:100]}"})
                continue
            if not is_allowed(page.url, allowed_domains) or page.url in seen:
                continue
            seen.add(page.url)

            info = describe(page)
            info["route"] = route
            site_map.append(info)
            emit({"type": "page", "url": page.url, "title": info["title"]})

            for a in page.query_selector_all("a[href]"):
                href = a.get_attribute("href")
                full = a.evaluate("a => a.href").split("#")[0]   # full address, without #section
                if (is_allowed(full, allowed_domains) and full not in queued
                        and not any(w in full.lower() for w in RISKY_WORDS)):
                    queued.add(full)
                    to_visit.append(route + [href])

        browser.close()
    return site_map
