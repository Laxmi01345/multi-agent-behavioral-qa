"""Mapper (plain code, no LLM): follow links and record what is on each page."""

from playwright.sync_api import sync_playwright

from behavioral_qa.browser import describe, is_allowed

# Never follow links that could change or destroy data just by being visited.
RISKY_WORDS = ("logout", "log-out", "signout", "delete", "remove", "reset")


def map_site(start_url: str, allowed_domains: list[str], max_pages: int = 10) -> list[dict]:
    """Visit pages breadth-first (closest pages first) and return one description per page."""
    site_map = []
    to_visit = [start_url]
    seen = set()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()

        while to_visit and len(site_map) < max_pages:
            url = to_visit.pop(0)
            if url in seen:
                continue
            seen.add(url)

            try:
                page.goto(url, wait_until="networkidle", timeout=20000)
            except Exception as e:
                print(f"  [mapper] could not open {url}: {str(e)[:100]}")
                continue
            if not is_allowed(page.url, allowed_domains):     # a redirect took us off the site
                continue
            if page.url != url and page.url in seen:          # same page under another address (e.g. "/" added)
                continue
            seen.add(page.url)

            site_map.append(describe(page))
            print(f"  [mapper] {page.url}")

            for a in page.query_selector_all("a[href]"):
                href = a.evaluate("a => a.href").split("#")[0]   # full address, without #section
                if (is_allowed(href, allowed_domains) and href not in seen
                        and not any(w in href.lower() for w in RISKY_WORDS)):
                    to_visit.append(href)

        browser.close()
    return site_map
