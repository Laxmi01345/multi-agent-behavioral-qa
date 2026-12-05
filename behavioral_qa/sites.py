"""Turn "a URL + some rules" (from the web UI or an AI assistant) into a site entry, with safety checks."""

import re
from urllib.parse import urlparse

MAX_RULES = 10


def make_site(url: str, rules: list[str], presets: list[dict]) -> dict:
    """Turn the form into a site entry, like the ones in targets.yaml. Raises ValueError if the form is bad.
    The only domain the agents may visit is the one typed in: the guard comes from the URL itself."""
    url = url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Enter a full address starting with http:// or https://")
    rules = [r.strip() for r in rules if r.strip()]
    if not rules:
        raise ValueError("Add at least one rule: without rules the agents can't tell a bug from a feature.")
    if len(rules) > MAX_RULES:
        raise ValueError(f"At most {MAX_RULES} rules per run.")
    preset = next((p for p in presets if p["url"].rstrip("/") == url.rstrip("/")), None)
    # A known site keeps its name, so evaluate.py finds its answer key in truth/<name>.yaml.
    name = preset["name"] if preset else re.sub(r"[^a-z0-9]+", "-", parsed.netloc.lower()).strip("-")
    return {"name": name, "url": url, "allowed_domains": [parsed.hostname], "rules": rules}
