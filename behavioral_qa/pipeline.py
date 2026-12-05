"""The whole QA team as a LangGraph graph.

    START -> mapper -> planner --(one Send per test case)--> tester x N --> supervisor --> report -> END
                          ^                                                    |
                          +------------- re-plan once if most testers got stuck +

- tester = one Worker (browser) + its Judge, for ONE test case. LangGraph runs the testers in parallel
  (max_concurrency = max_workers) and waits for all of them before the supervisor runs (fan-out / fan-in).
- supervisor = plain code that looks at the round's results and decides: report, or re-plan once.

Used by run_team.py (terminal), server.py (web UI) and mcp_server.py (AI assistants). Progress is reported as
small events (plain dicts) through `emit`, so each of them can show it in its own way.
"""

import json
import operator
import time
from datetime import datetime
from typing import Annotated, Callable, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from behavioral_qa.config import ROOT
from behavioral_qa.judge import judge
from behavioral_qa.llm import reset_usage, usage_summary
from behavioral_qa.mapper import map_site
from behavioral_qa.planner import plan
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
    run: dict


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
                          feedback=state.get("feedback", ""))
        emit({"type": "plan", "round": round_,
              "test_cases": [{k: tc[k] for k in ("id", "title", "rule", "start_url", "goal")} for tc in test_cases]})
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
                            limits["max_steps"], limits["pause_seconds"], headless, emit=emit)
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

    def report(state: TeamState) -> dict:
        site = state["site"]
        results = sorted((r for r in state["results"] if r["round"] == state["round"]),
                         key=lambda r: int(r["id"][2:]))
        run = {"site": site["name"], "url": site["url"], "rules": site["rules"], "rounds": state["round"],
               "usage": usage_summary(), "site_map": state["site_map"],
               "test_cases": state["test_cases"], "results": results}
        return {"run": run}

    graph = StateGraph(TeamState)
    graph.add_node("mapper", mapper)
    graph.add_node("planner", planner)
    graph.add_node("tester", tester)
    graph.add_node("supervisor", supervisor)
    graph.add_node("report", report)
    graph.add_edge(START, "mapper")
    graph.add_edge("mapper", "planner")
    graph.add_conditional_edges("planner", fan_out, ["tester", END])
    graph.add_edge("tester", "supervisor")            # waits for every tester of the round (fan-in)
    graph.add_conditional_edges("supervisor", lambda s: "planner" if s["replan"] else "report",
                                ["planner", "report"])
    graph.add_edge("report", END)
    return graph.compile()


def run_pipeline(site: dict, limits: dict, emit: Emit, headless: bool = True, plan_only: bool = False) -> dict:
    """Run the team on one site and save the run to runs/. site = {"name", "url", "allowed_domains", "rules"}."""
    started = time.time()
    reset_usage()                      # count only this run's LLM calls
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
          "rounds": run["rounds"], "total_bugs": sum(len(r["bugs"]) for r in run["results"]),
          "workers": len(run["results"])})
    return run


def graph_diagram() -> str:
    """The graph as a Mermaid diagram (for the README)."""
    return build_graph(lambda e: None).get_graph().draw_mermaid()
