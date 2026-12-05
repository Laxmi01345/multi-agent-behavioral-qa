"""Grade one run against the answer key in truth/<site>.yaml and print the scorecard.

Usage:  python evaluate.py                       (the newest run in runs/)
        python evaluate.py runs/<file>.json      (a specific run)

This is the GRADER, not an agent: it may read truth/. The agents never do.
Every score is also added to runs/scores.csv, so you can compare runs over time.
"""

import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import yaml

from behavioral_qa.config import ROOT, load_targets
from behavioral_qa.llm import ask_json

MATCH_SYSTEM = """You grade a QA tool. You get the KNOWN BUGS of a website (the answer key)
and the BUG REPORTS the tool wrote. For each report, decide which known bug it describes, or null
if it describes none of them (a false alarm, or a real problem not in the answer key).
A report matches only if it is about the same wrong behaviour, not just the same page.
Reply as JSON: {"matches": [{"report": 1, "bug": "B2" or null, "why": "<short reason>"}]}"""

CSV_COLUMNS = ["graded", "run", "recall", "precision", "false_alarms", "duplicates", "rule_coverage",
               "completion", "test_cases", "bug_reports", "llm_calls", "tokens", "seconds", "found", "missed"]


def match_reports(reports: list[dict], known_bugs: list[dict]) -> list[str | None]:
    """Ask the LLM which known bug each report is about. Returns one bug id (or None) per report."""
    if not reports:
        return []
    user = (
        "KNOWN BUGS:\n" + "\n".join(f"{b['id']}: {b['title']}. {b['details']}" for b in known_bugs) + "\n\n"
        "BUG REPORTS:\n" + "\n".join(f"{i}. {r['bug']} | evidence: {str(r['evidence'])[:300]}"
                                     f" | test case: {r.get('context', '')}"
                                     for i, r in enumerate(reports, 1))
    )
    reply = ask_json(MATCH_SYSTEM, user, temperature=0)
    valid_ids = {b["id"] for b in known_bugs}
    found = {m.get("report"): m.get("bug") for m in reply.get("matches", [])}
    # Code check: anything that is not a real bug id counts as "no match".
    return [found.get(i) if found.get(i) in valid_ids else None for i in range(1, len(reports) + 1)]


def _words(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", text.lower()).strip()


def reports_of(run: dict) -> list[dict]:
    """What the team finally reported. New runs: the merged, reproduced issues (what a user reads).
    Older runs (before the Reporter): every Judge-confirmed bug of every tester."""
    if "issues" in run:
        titles = {r["id"]: r["title"] for r in run["results"]}
        return [{"bug": i["bug"], "evidence": i["evidence"][0],
                 "context": "found by " + ", ".join(titles.get(t, t) for t in i["found_by"])} for i in run["issues"]]
    return [{**b, "context": f"{r.get('title', '')}. {r.get('summary', '')}"} for r in run["results"] for b in r["bugs"]]


def scorecard(run: dict, known_bugs: list[dict] | None, matches: list[str | None]) -> dict:
    """All the numbers for one run. Plain code, no LLM, so it is easy to test."""
    results = run["results"]
    reports = reports_of(run)
    rules = run.get("rules", [])
    planned_rules = {_words(tc.get("rule", "")) for tc in run["test_cases"]}
    usage = run.get("usage", {})

    card = {
        "test_cases": len(run["test_cases"]),
        "rule_coverage": sum(_words(r) in planned_rules for r in rules) / len(rules) if rules else None,
        "completion": sum(r["verdict"] != "incomplete" for r in results) / len(results) if results else None,
        "bug_reports": len(reports),
        "seconds": run.get("seconds"),
        "llm_calls": usage.get("llm_calls"),
        "tokens": (usage.get("input_tokens", 0) + usage.get("output_tokens", 0)) if usage else None,
    }
    if known_bugs is not None:
        found = {m for m in matches if m}
        true_reports = sum(m is not None for m in matches)
        card["recall"] = len(found) / len(known_bugs) if known_bugs else None
        card["precision"] = true_reports / len(reports) if reports else None
        card["duplicates"] = true_reports - len(found)       # extra reports about a bug already reported
        card["false_alarms"] = len(reports) - true_reports
        card["found"] = sorted(found)
        card["missed"] = [b["id"] for b in known_bugs if b["id"] not in found]
    return card


def known_bugs_for(site: str) -> list[dict] | None:
    truth_file = ROOT / "truth" / f"{site}.yaml"
    return yaml.safe_load(truth_file.read_text())["bugs"] if truth_file.exists() else None


def grade(run: dict):
    """Grade one run against its answer key. Returns (known_bugs, reports, matches, card)."""
    known_bugs = known_bugs_for(run["site"])
    reports = reports_of(run)
    matches = match_reports(reports, known_bugs) if known_bugs is not None else []
    return known_bugs, reports, matches, scorecard(run, known_bugs, matches)


def save_score(run_name: str, card: dict) -> None:
    """Append one scorecard to runs/scores.csv, so runs can be compared over time."""
    scores = ROOT / "runs" / "scores.csv"
    is_new = not scores.exists()
    with scores.open("a", newline="") as f:
        row = {"graded": f"{datetime.now():%Y-%m-%d %H:%M}", "run": run_name, **card}
        row["found"], row["missed"] = " ".join(card.get("found", [])), " ".join(card.get("missed", []))
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        if is_new:
            writer.writeheader()
        writer.writerow(row)


def pct(x) -> str:
    return "n/a" if x is None else f"{x:.0%}"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    runs = sorted((ROOT / "runs").glob("*.json"))
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else runs[-1]
    run = json.loads(path.read_text(encoding="utf-8"))
    if "rules" not in run:                                   # runs saved before rules were stored
        run["rules"] = next(s["rules"] for s in load_targets()["sites"] if s["name"] == run["site"])

    known_bugs, reports, matches, card = grade(run)

    print(f"\n=== SCORECARD: {path.name} ===")
    if known_bugs is None:
        print(f"  (no answer key at truth/{run['site']}.yaml, so no recall or precision)")
    else:
        print(f"  Recall      {pct(card['recall']):>5}   found {card['found']}, missed {card['missed']}")
        print(f"  Precision   {pct(card['precision']):>5}   {card['bug_reports']} reports: "
              f"{card['false_alarms']} false alarm(s), {card['duplicates']} duplicate(s)")
    print(f"  Rule cover  {pct(card['rule_coverage']):>5}   rules with at least one test case")
    print(f"  Completion  {pct(card['completion']):>5}   Workers that finished (not stopped by the step limit)")
    if card["llm_calls"] is None:
        print("  Cost        not recorded (this run is older than the cost log)")
    else:
        print(f"  Cost        {card['llm_calls']} LLM calls, {card['tokens']} tokens, {card['seconds']}s")
    if known_bugs is not None:
        print("\n  Each report:")
        for report, match in zip(reports, matches):
            print(f"    {match or 'FALSE ALARM?':<12} {report['bug'][:90]}")

    save_score(path.name, card)
    print("\nAdded to runs/scores.csv")


if __name__ == "__main__":
    main()
