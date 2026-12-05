"""Run the QA team on one site from targets.yaml:  Mapper -> Planner -> Workers (in parallel) -> Judge -> report.

Usage:  python run_team.py              (first site in targets.yaml)
        python run_team.py my-site      (site by name)
        python run_team.py my-site --show   (open visible browser windows)
        python run_team.py my-site --plan-only   (stop after the Planner: see the test cases, no Workers)

The web UI runs the same team: see server.py.
"""

import sys

from behavioral_qa.config import load_targets
from behavioral_qa.pipeline import run_pipeline

STAGE_NUMBERS = {"mapper": 1, "planner": 2, "workers": 3, "judge": 4, "reproducer": 5}


def print_event(e: dict) -> None:
    """Show the team's progress events in the terminal."""
    kind = e["type"]
    if kind == "stage":
        print(f"\n=== {STAGE_NUMBERS[e['stage']]}. {e['stage'].upper()}: {e['text']} ===")
    elif kind == "page":
        print(f"  [mapper] {e['url']}")
    elif kind == "mapper_error":
        print(f"  [mapper] {e['text']}")
    elif kind == "plan":
        for tc in e["test_cases"]:
            print(f"  {tc['id']}: {tc['title']}")
            print(f"       start: {tc['start_url']}")
            print(f"       goal:  {tc['goal']}")
    elif kind == "step":
        print(f"[{e['id']}] step {e['step']}: {e['action']} {e['target']} | {e['thought'][:80]}")
    elif kind == "judged":
        print(f"\n{e['id']} [{e['verdict'].upper()}] {e['summary']}")
        for b in e["bugs"]:
            print(f"   BUG ({b['severity']}): {b['bug']}")
            print(f"        rule: {b['rule']}")
            print(f"        evidence: {b['evidence']}")
        for b in e["rejected"]:
            print(f"   REJECTED: {b['bug'][:80]} ({b['reason']})")
        print(f"   Worker flagged {e['suspicions']}, Judge kept {len(e['bugs'])}")
    elif kind == "issues":
        print(f"\n=== REPORTER: {e['text']} ===")
        for i in e["issues"]:
            print(f"  {i['id']} ({i['severity']}) {i['bug'][:90]}  [found by {', '.join(i['found_by'])}]")
    elif kind == "reproduced":
        outcome = {True: "REPRODUCED", False: "not reproduced, dropped", None: "not checked (out of LLM calls), kept"}
        print(f"  {e['id']}: {outcome[e['reproduced']]} ({e['steps']} steps)")
    elif kind == "done":
        for i in e["issues"]:
            print(f"\nISSUE {i['id']} ({i['severity']}): {i['bug']}")
            print(f"   rule: {i['rule']}")
            print(f"   evidence: {i['evidence'][0]}  (found by {', '.join(i['found_by'])})")
        for i in e["dropped"]:
            print(f"\nDROPPED {i['id']}: {i['bug'][:90]} (did not happen again)")
        u = e["usage"]
        print(f"\n{e['total_bugs']} confirmed issue(s) from {e['reports']} report(s) by {e['workers']} workers "
              f"in {e['seconds']}s, "
              f"{u['llm_calls']} LLM calls, {u['input_tokens'] + u['output_tokens']} tokens")
        print(f"Full run saved to runs/{e['file']}")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # Windows terminals choke on some LLM characters
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    targets = load_targets()
    site = next(s for s in targets["sites"] if not args or s["name"] == args[0])
    run_pipeline(site, targets["limits"], print_event,
                 headless="--show" not in sys.argv, plan_only="--plan-only" in sys.argv)


if __name__ == "__main__":
    main()
