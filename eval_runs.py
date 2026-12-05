"""Evals: is the multi-agent team really better than one agent? Run both several times and compare.

Usage:  python eval_runs.py                  5 team runs + 5 baseline runs on local-shop
        python eval_runs.py local-shop --runs 3
        python eval_runs.py --team-only / --baseline-only

Why several runs: agents behave a little differently every time, so one good run proves little.
Baseline = ONE agent told "find where this site breaks the rules", with the same total step budget idea
(2 x max_steps), and the same Judge, so the comparison is about the team design, not about judging.
Results: printed, added to runs/scores.csv, and written to docs/eval-results.md.

Cost note: on Groq's free tier (200k tokens/day for gpt-oss-120b) one team run with replays uses roughly
60-80k tokens, so a full 5 + 5 eval needs a paid key or several days. The script stops cleanly at the limit.
"""

import json
import statistics
import sys
import time
from datetime import datetime

from behavioral_qa.config import ROOT, load_targets
from behavioral_qa.judge import judge
from behavioral_qa.llm import DailyLimitReached, start_run, usage_summary
from behavioral_qa.pipeline import run_pipeline
from behavioral_qa.worker import run_worker
from evaluate import grade, save_score

METRICS = ["recall", "precision", "false_alarms", "duplicates", "llm_calls", "tokens", "seconds"]


def baseline_run(site: dict, limits: dict) -> dict:
    """One agent, no Mapper/Planner/personas/Reporter/Reproducer: the simple design we compare against."""
    started = time.time()
    start_run()
    task = {"id": "TC1", "title": "Single agent: find rule violations", "start_url": site["url"],
            "persona": "careful",
            "goal": "Explore this website like a user and check every rule below. Find any place where the site "
                    "breaks a rule, report each problem with the exact page text, then finish."}
    result = run_worker(task, site["rules"], site["allowed_domains"], limits["max_steps"] * 2,
                        limits["pause_seconds"], emit=lambda e: None, notes=site.get("notes", ""))
    result["bugs"], result["rejected"] = judge(task, result, site["rules"])
    return {"site": site["name"], "rules": site["rules"], "test_cases": [], "results": [result],
            "usage": usage_summary(), "seconds": round(time.time() - started)}


def summarize(cards: list[dict]) -> dict:
    """Average of each metric over the runs (runs where a metric is missing are skipped)."""
    out = {}
    for m in METRICS:
        values = [c[m] for c in cards if c.get(m) is not None]
        out[m] = statistics.mean(values) if values else None
    return out


def fmt(metric: str, value) -> str:
    if value is None:
        return "n/a"
    if metric in ("recall", "precision"):
        return f"{value:.0%}"
    return f"{value:,.0f}" if value >= 10 else f"{value:.1f}"


def write_markdown(rows: dict[str, list[dict]], site: str) -> str:
    lines = [f"# Eval results: {site} ({datetime.now():%Y-%m-%d})", "",
             "Average over runs. Team = Mapper + Planner + parallel Workers with personas + Judge + Reporter + "
             "Reproducer. Baseline = one agent with the same Judge.", "",
             "| Setup | Runs | " + " | ".join(METRICS) + " |", "|---|---|" + "---|" * len(METRICS)]
    for name, cards in rows.items():
        if cards:
            avg = summarize(cards)
            lines.append(f"| {name} | {len(cards)} | " + " | ".join(fmt(m, avg[m]) for m in METRICS) + " |")
    lines += ["", "Each run:", "", "| Setup | Run | Recall | Precision | Found | Missed |", "|---|---|---|---|---|---|"]
    for name, cards in rows.items():
        for c in cards:
            lines.append(f"| {name} | {c['run']} | {fmt('recall', c.get('recall'))} | "
                         f"{fmt('precision', c.get('precision'))} | {' '.join(c.get('found', []))} | "
                         f"{' '.join(c.get('missed', []))} |")
    text = "\n".join(lines) + "\n"
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "eval-results.md").write_text(text, encoding="utf-8")
    return text


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    runs = int(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else 5
    if "--runs" in sys.argv:
        args.remove(str(runs))
    targets = load_targets()
    site = next(s for s in targets["sites"] if not args or s["name"] == args[0])
    setups = [s for s in ("team", "baseline") if f"--{'baseline' if s == 'team' else 'team'}-only" not in sys.argv]

    rows = {s: [] for s in setups}
    try:
        for i in range(1, runs + 1):
            for setup in setups:
                print(f"\n--- {setup} run {i}/{runs} ---")
                run = (run_pipeline(site, targets["limits"], lambda e: None) if setup == "team"
                       else baseline_run(site, targets["limits"]))
                name = run.get("file") or f"baseline-{datetime.now():%Y%m%d-%H%M%S}"
                if setup == "baseline":
                    (ROOT / "runs" / f"{name}.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
                _, _, _, card = grade(run)
                card["run"] = name
                save_score(name, card)
                rows[setup].append(card)
                print(f"    recall {fmt('recall', card.get('recall'))}, precision {fmt('precision', card.get('precision'))}, "
                      f"found {card.get('found')}, {card['llm_calls']} calls, {card['seconds']}s")
    except DailyLimitReached as e:
        print(f"\nStopped early: {e}")
    print("\n" + write_markdown(rows, site["name"]))


if __name__ == "__main__":
    main()
