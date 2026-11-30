"""Run the QA team on one site from targets.yaml:  Mapper -> Planner -> Workers (in parallel) -> report.

Usage:  python run_team.py              (first site in targets.yaml)
        python run_team.py my-site      (site by name)
        python run_team.py my-site --show   (open visible browser windows)
        python run_team.py my-site --plan-only   (stop after the Planner: see the test cases, no Workers)
"""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from behavioral_qa.config import load_targets
from behavioral_qa.llm import usage_summary
from behavioral_qa.mapper import map_site
from behavioral_qa.planner import plan
from behavioral_qa.worker import run_worker


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # Windows terminals choke on some LLM characters
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    headless = "--show" not in sys.argv
    targets = load_targets()
    limits = targets["limits"]
    site = next(s for s in targets["sites"] if not args or s["name"] == args[0])
    started = time.time()

    print(f"\n=== 1. MAPPER: exploring {site['url']} ===")
    site_map = map_site(site["url"], site["allowed_domains"], limits["max_pages"])

    print(f"\n=== 2. PLANNER: writing test cases from {len(site_map)} pages and {len(site['rules'])} rules ===")
    test_cases = plan(site_map, site["rules"], limits["max_test_cases"])
    for tc in test_cases:
        print(f"  {tc['id']}: {tc['title']}")
        print(f"       start: {tc['start_url']}")
        print(f"       goal:  {tc['goal']}")
    if "--plan-only" in sys.argv:
        return

    print(f"\n=== 3. WORKERS: {len(test_cases)} test cases, {limits['max_workers']} at a time ===")
    # The count of Workers is decided at runtime by the Planner (dynamic fan-out).
    with ThreadPoolExecutor(max_workers=limits["max_workers"]) as pool:
        results = list(pool.map(
            lambda tc: run_worker(tc, site["rules"], site["allowed_domains"],
                                  limits["max_steps"], limits["pause_seconds"], headless),
            test_cases,
        ))
    # Collecting every Worker's result back into one list is the fan-in.

    print("\n=== 4. RESULTS ===")
    for r in results:
        print(f"\n{r['id']} [{r['verdict'].upper()}] {r['title']} ({r['steps']} steps)")
        if r["summary"]:
            print(f"   {r['summary']}")
        for b in r["bugs"]:
            print(f"   BUG: {b['bug']}")
            print(f"        evidence: {b['evidence']}")
    total_bugs = sum(len(r["bugs"]) for r in results)
    seconds = round(time.time() - started)
    usage = usage_summary()
    print(f"\n{total_bugs} bug report(s) from {len(results)} workers in {seconds}s, "
          f"{usage['llm_calls']} LLM calls, {usage['input_tokens'] + usage['output_tokens']} tokens")

    out = Path("runs") / f"{datetime.now():%Y%m%d-%H%M%S}-{site['name']}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"site": site["name"], "rules": site["rules"], "seconds": seconds,
                               "usage": usage, "site_map": site_map,
                               "test_cases": test_cases, "results": results}, indent=2))
    print(f"Full run saved to {out}")


if __name__ == "__main__":
    main()
