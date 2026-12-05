"""Reproducer: replay each issue from scratch and keep it only if it happens again.

A bug seen once can be a fluke: a slow page, a Worker that mis-clicked, a timing problem. The Reproducer gives a
FRESH Worker (new browser = new user, empty cart) the original tester's steps and asks it to repeat them.
A separate Judge then checks the new log. The issue is reproduced only if the Judge again finds the SAME rule
broken, with a quote that code verifies on the new pages.
"""

from behavioral_qa.judge import judge
from behavioral_qa.worker import run_worker


def replay_goal(issue: dict, history: list[str]) -> str:
    """The Reproducer's instructions: the first tester's steps up to the evidence, then what to check."""
    last_step = max(issue["source"]["steps"])
    steps = [h for h in history if h.split(".", 1)[0].isdigit() and int(h.split(".", 1)[0]) <= last_step
             and "reported bug" not in h]
    return (
        "REPRODUCE a suspected bug from a fresh start.\n"
        "Steps the first tester took:\n" + "\n".join(steps) + "\n"
        f"Suspected bug: {issue['bug']}\n"
        f"Rule: {issue['rule']}\n"
        "Repeat the same actions (the wording on the page may differ slightly) and check whether the same wrong "
        "result appears. Report it if it does, then finish with done."
    )


def reproduce(issue: dict, original: dict, test_case: dict, site: dict, limits: dict,
              headless: bool = True, emit=None) -> dict:
    """original = the first tester's result. Returns {"reproduced": bool, "evidence": [...], "steps": n}."""
    replay = {"id": f"R-{issue['id']}", "title": f"Reproduce {issue['id']}", "persona": "careful",
              "start_url": test_case["start_url"], "route": test_case.get("route", [test_case["start_url"]]),
              "goal": replay_goal(issue, original["history"])}
    result = run_worker(replay, site["rules"], site["allowed_domains"],
                        limits["max_steps"], limits["pause_seconds"], headless, emit=emit,
                        notes=site.get("notes", ""))
    if result.get("out_of_llm"):
        # The replay could not finish: "not checked" (None), which is different from "did not happen again".
        return {"reproduced": None, "evidence": [], "steps": result["steps"]}
    accepted, _ = judge(replay, result, site["rules"])
    same_rule = [b for b in accepted if b["rule"] == issue["rule"]]
    return {"reproduced": bool(same_rule), "evidence": [b["evidence"] for b in same_rule], "steps": result["steps"]}
