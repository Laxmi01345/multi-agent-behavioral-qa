"""The whole QA team as a LangGraph graph.

    START -> mapper -> planner --(one Send per test case)--> tester x N --> supervisor --> reporter
                          ^                                                    |              |
                          +------------- re-plan once if most testers got stuck +         reproducer -> report -> END

- tester = one Worker (browser, with a persona) + its Judge, for ONE test case. LangGraph runs the testers in
  parallel (max_concurrency = max_workers) and waits for all of them before the supervisor runs (fan-out / fan-in).
- supervisor = plain code that looks at the round's results and decides: go on, or re-plan once.
- reporter = merges duplicate bug reports into issues and ranks them.
- reproducer = replays every issue in a fresh browser; issues that don't happen again are dropped as flukes.

Used by run_team.py (terminal), server.py (web UI) and mcp_server.py (AI assistants). Progress is reported as
small events (plain dicts) through `emit`, so each of them can show it in its own way.
"""

import json
import operator
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Annotated, Callable, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from behavioral_qa.config import ROOT
from behavioral_qa.judge import judge
from behavioral_qa.llm import start_run, usage_summary
from behavioral_qa.mapper import map_site
from behavioral_qa.planner import plan
from behavioral_qa.reporter import build_issues
from behavioral_qa.reproducer import reproduce
from behavioral_qa.worker import run_worker

Emit = Callable[[dict], None]
MAX_ROUNDS = 2           # the first plan + at most one re-plan, so a bad site can't loop forever


class TeamState(TypedDict, total=False):
    site: dict           # {"name", "url", "allowed_domains", "rules"}
    limits: dict
    plan_only: bool
    site_map: list
    test_cases: list
    round: int           # 1 = first plan, 2 = after a re-plan
    feedback: str        # the supervisor's note to the Planner when it re-plans
    results: Annotated[list, operator.add]   # every tester appends its result; LangGraph merges the lists
    replan: bool
    issues: list         # merged, ranked bugs (Reporter), each marked reproduced or not (Reproducer)
    run: dict


def public_issue(issue: dict) -> dict:
    """An issue without the internal 'source' report, for events, the saved run and the MCP reply."""
    return {k: v for k, v in issue.items() if k != "source"}


def needs_replan(results: list[dict], round_: int) -> str:
    """Supervisor rule (plain code): re-plan once if more than half of this round's testers got stuck.
    Returns feedback for the Planner, or "" to go on to the report."""
    stuck = [r for r in results if r["verdict"] == "incomplete"]
    if round_ >= MAX_ROUNDS or not results or len(stuck) * 2 <= len(results):
        return ""
    return "\n".join(f"- {r['title']}: last steps: {' | '.join(r['history'][-3:])[:300]}" for r in stuck)


def build_graph(emit: Emit, headless: bool = True):
    """Build the team graph. emit and headless are closed over, so the graph state holds only data."""

    def mapper(state: TeamState) -> dict:
        site = state["site"]
        emit({"type": "stage", "stage": "mapper", "text": f"Exploring {site['url']}"})
        return {"site_map": map_site(site["url"], site["allowed_domains"], state["limits"]["max_pages"], emit=emit)}

    def planner(state: TeamState) -> dict:
        site, round_ = state["site"], state.get("round", 0) + 1
        text = (f"Writing test cases from {len(state['site_map'])} pages and {len(site['rules'])} rules"
                if round_ == 1 else "Supervisor: most Workers got stuck, so the Planner is writing a new plan")
        emit({"type": "stage", "stage": "planner", "text": text})
        test_cases = plan(state["site_map"], site["rules"], state["limits"]["max_test_cases"],
                          feedback=state.get("feedback", ""), notes=site.get("notes", ""))
        emit({"type": "plan", "round": round_,
              "test_cases": [{k: tc.get(k) for k in ("id", "title", "rule", "persona", "start_url", "goal")}
                             for tc in test_cases]})
        return {"test_cases": test_cases, "round": round_}

    def fan_out(state: TeamState):
        """After planning: one tester per test case (the Planner decides how many), or stop."""
        if state.get("plan_only") or not state["test_cases"]:
            return END
        limits = state["limits"]
        emit({"type": "stage", "stage": "workers",
              "text": f"{len(state['test_cases'])} Workers, {limits['max_workers']} at a time"})
        return [Send("tester", {"site": state["site"], "limits": limits, "round": state["round"], "test_cases": [tc]})
                for tc in state["test_cases"]]

    def tester(state: TeamState) -> dict:
        """One Worker carries out its test case, then a separate Judge checks the run log."""
        tc, site, limits = state["test_cases"][0], state["site"], state["limits"]
        result = run_worker(tc, site["rules"], site["allowed_domains"],
                            limits["max_steps"], limits["pause_seconds"], headless, emit=emit,
                            notes=site.get("notes", ""))
        accepted, rejected = judge(tc, result, site["rules"])
        result["bugs"], result["rejected"], result["round"] = accepted, rejected, state["round"]
        if accepted:
            result["verdict"] = "fail"
        elif result["verdict"] == "fail":     # the Worker said fail, but no claim survived the evidence check
            result["verdict"] = "not proven"
        emit({"type": "judged", "id": result["id"], "verdict": result["verdict"], "summary": result["summary"],
              "suspicions": len(result["suspicions"]), "bugs": accepted,
              "rejected": [{"bug": b.get("bug", ""), "reason": b["reason"]} for b in rejected]})
        return {"results": [result]}

    def supervisor(state: TeamState) -> dict:
        emit({"type": "stage", "stage": "judge", "text": "Supervisor reviewing the Judge's verdicts"})
        current = [r for r in state["results"] if r["round"] == state["round"]]
        feedback = needs_replan(current, state["round"])
        return {"replan": bool(feedback), "feedback": feedback}

    def current_results(state: TeamState) -> list[dict]:
        return sorted((r for r in state["results"] if r["round"] == state["round"]), key=lambda r: int(r["id"][2:]))

    def reporter(state: TeamState) -> dict:
        issues = build_issues(current_results(state))
        reports = sum(len(r["bugs"]) for r in current_results(state))
        emit({"type": "issues", "issues": [public_issue(i) for i in issues],
              "text": f"Reporter merged {reports} bug reports into {len(issues)} issues"})
        return {"issues": issues}

    def reproducer(state: TeamState) -> dict:
        """Replay each issue in a fresh browser, in parallel. Off with limits.reproduce: false."""
        issues, limits = state["issues"], state["limits"]
        if not issues or not limits.get("reproduce", True):
            return {}
        emit({"type": "stage", "stage": "reproducer", "text": f"Replaying {len(issues)} issues in fresh browsers"})
        by_id = {r["id"]: r for r in current_results(state)}
        cases = {tc["id"]: tc for tc in state["test_cases"]}

        def one(issue):
            tc_id = issue["source"]["test_case"]
            outcome = reproduce(issue, by_id[tc_id], cases[tc_id], state["site"], limits, headless, emit)
            emit({"type": "reproduced", "id": issue["id"], **outcome})
            return {**issue, **{"reproduced": outcome["reproduced"], "replay_evidence": outcome["evidence"]}}

        with ThreadPoolExecutor(max_workers=limits["max_workers"]) as pool:
            return {"issues": list(pool.map(one, issues))}

    def report(state: TeamState) -> dict:
        site = state["site"]
        issues = [public_issue(i) for i in state.get("issues", [])]
        run = {"site": site["name"], "url": site["url"], "rules": site["rules"], "rounds": state["round"],
               "usage": usage_summary(), "site_map": state["site_map"], "test_cases": state["test_cases"],
               "results": current_results(state),
               "issues": [i for i in issues if i.get("reproduced") is not False],      # confirmed
               "dropped": [i for i in issues if i.get("reproduced") is False]}         # did not happen again
        return {"run": run}

    graph = StateGraph(TeamState)
    graph.add_node("mapper", mapper)
    graph.add_node("planner", planner)
    graph.add_node("tester", tester)
    graph.add_node("supervisor", supervisor)
    graph.add_node("reporter", reporter)
    graph.add_node("reproducer", reproducer)
    graph.add_node("report", report)
    graph.add_edge(START, "mapper")
    graph.add_edge("mapper", "planner")
    graph.add_conditional_edges("planner", fan_out, ["tester", END])
    graph.add_edge("tester", "supervisor")            # waits for every tester of the round (fan-in)
    graph.add_conditional_edges("supervisor", lambda s: "planner" if s["replan"] else "reporter",
                                ["planner", "reporter"])
    graph.add_edge("reporter", "reproducer")
    graph.add_edge("reproducer", "report")
    graph.add_edge("report", END)
    return graph.compile()


def run_pipeline(site: dict, limits: dict, emit: Emit, headless: bool = True, plan_only: bool = False) -> dict:
    """Run the team on one site and save the run to runs/. site = {"name", "url", "allowed_domains", "rules"}."""
    started = time.time()
    start_run(limits.get("max_llm_calls"))   # count only this run's LLM calls, and cap them
    graph = build_graph(emit, headless)
    state = graph.invoke(
        {"site": site, "limits": limits, "plan_only": plan_only, "results": []},
        config={"max_concurrency": limits["max_workers"], "recursion_limit": 50},
    )
    if plan_only or "run" not in state:
        return {"site": site["name"], "site_map": state.get("site_map", []),
                "test_cases": state.get("test_cases", []), "results": []}

    run = state["run"]
    run["seconds"] = round(time.time() - started)
    out = ROOT / "runs" / f"{datetime.now():%Y%m%d-%H%M%S}-{site['name']}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(run, indent=2), encoding="utf-8")
    run["file"] = out.name
    emit({"type": "done", "file": out.name, "seconds": run["seconds"], "usage": run["usage"],
          "rounds": run["rounds"], "issues": run["issues"], "dropped": run["dropped"],
          "total_bugs": len(run["issues"]), "reports": sum(len(r["bugs"]) for r in run["results"]),
          "workers": len(run["results"])})
    return run


def graph_diagram() -> str:
    """The graph as a Mermaid diagram (for the README)."""
    return build_graph(lambda e: None).get_graph().draw_mermaid()
