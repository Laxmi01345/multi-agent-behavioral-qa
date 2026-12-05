"""The QA team as an MCP server: AI assistants (Claude Code, Claude Desktop, Cursor) can call it as a tool.

Tools:
  list_example_sites()            practice sites from targets.yaml, with their rules
  plan_tests(url, rules)          Mapper + Planner only: see the test cases (fast, a few LLM calls)
  test_website(url, rules)        the whole team: Mapper -> Planner -> Workers -> Judge -> report (minutes)

Run (stdio, the assistant starts it):  python mcp_server.py
Add to Claude Code:  claude mcp add behavioral-qa -- <path>/.venv/Scripts/python <path>/mcp_server.py
The same safety rules as the web UI apply: only the domain in the URL is visited, limits from targets.yaml.
"""

import sys
import threading
from contextlib import redirect_stdout

import anyio
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from behavioral_qa.config import load_targets
from behavioral_qa.pipeline import run_pipeline
from behavioral_qa.sites import make_site

mcp = MCPServer(
    "behavioral-qa",
    instructions=(
        "Tests a website like real users and reports only bugs it can prove with evidence. "
        "Give a URL and rules describing correct behaviour. Use only sites the user owns or practice sites."
    ),
)
busy = threading.Lock()      # one run at a time: runs share the browser budget and the LLM cost counter


def _run(url: str, rules: list[str], plan_only: bool) -> dict:
    """Run the team in a worker thread (Playwright's sync API can't run on the server's event loop)."""
    targets = load_targets()
    try:
        site = make_site(url, rules, targets["sites"])
    except ValueError as e:
        raise ToolError(str(e))     # ToolError: the assistant sees this message and can fix its request
    if not busy.acquire(blocking=False):
        raise ToolError("A run is already in progress. Try again when it has finished.")
    try:
        # stdout carries the MCP messages; anything a part of the team prints must go to stderr instead.
        with redirect_stdout(sys.stderr):
            return run_pipeline(site, targets["limits"], lambda event: None, plan_only=plan_only)
    finally:
        busy.release()


@mcp.tool()
def list_example_sites() -> list[dict]:
    """Practice sites that are safe to test, with example rules for each."""
    return [{"name": s["name"], "url": s["url"], "rules": s["rules"]} for s in load_targets()["sites"]]


@mcp.tool()
async def plan_tests(url: str, rules: list[str]) -> dict:
    """Explore a website and write test cases for the given rules, without running them.

    url: full address, e.g. http://localhost:8000. rules: how the site should behave, one rule per item.
    """
    run = await anyio.to_thread.run_sync(_run, url, rules, True)
    return {"pages": [p["url"] for p in run["site_map"]],
            "test_cases": [{k: tc[k] for k in ("id", "title", "rule", "goal")} for tc in run["test_cases"]]}


@mcp.tool()
async def test_website(url: str, rules: list[str]) -> dict:
    """Test a website like real users: explore it, plan tests, run them in browsers with different user
    behaviours, and report only bugs that a separate Judge proved with a quote from the page and that happened
    again when replayed in a fresh browser. Duplicates are merged. Takes a few minutes.

    url: full address, e.g. http://localhost:8000. rules: how the site should behave, one rule per item.
    """
    run = await anyio.to_thread.run_sync(_run, url, rules, False)
    return {
        "bugs": [{"rule": i["rule"], "bug": i["bug"], "severity": i["severity"], "evidence": i["evidence"],
                  "found_by": i["found_by"], "reproduced": i.get("reproduced")} for i in run["issues"]],
        "dropped_as_not_reproducible": [i["bug"] for i in run["dropped"]],
        "test_cases": [{"title": r["title"], "verdict": r["verdict"], "summary": r["summary"]} for r in run["results"]],
        "cost": {**run["usage"], "seconds": run["seconds"]},
        "saved_run": f"runs/{run['file']}",
    }


if __name__ == "__main__":
    mcp.run()
