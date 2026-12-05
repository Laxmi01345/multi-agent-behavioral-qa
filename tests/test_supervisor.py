"""The supervisor's re-plan rule and the graph's shape, tested without an LLM or a browser."""

from behavioral_qa.pipeline import build_graph, needs_replan


def result(verdict):
    return {"verdict": verdict, "title": "t", "history": ["1. click 'Cart' -> no button or link called 'Cart'"]}


def test_replans_when_most_testers_got_stuck():
    feedback = needs_replan([result("incomplete"), result("incomplete"), result("pass")], round_=1)
    assert "no button or link" in feedback


def test_no_replan_when_most_finished():
    assert needs_replan([result("incomplete"), result("pass"), result("fail")], round_=1) == ""


def test_replans_only_once():
    assert needs_replan([result("incomplete")] * 3, round_=2) == ""


def test_graph_has_the_team_and_the_replan_loop():
    graph = build_graph(lambda e: None).get_graph()
    assert {"mapper", "planner", "tester", "supervisor", "reporter", "reproducer", "report"} <= set(graph.nodes)
    edges = {(e.source, e.target) for e in graph.edges}
    assert ("supervisor", "planner") in edges and ("planner", "tester") in edges
