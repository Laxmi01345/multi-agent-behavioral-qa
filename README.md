# Multi-Agent Behavioral QA System

AI agents that use a website like real users, compare what happens with a short spec of how the site should
behave, and file bug reports where every claim cites evidence (the logged step and a quote from the page, checked in code).
The team runs as a LangGraph graph (supervisor, parallel Workers), the browser is driven with Playwright
behind a guard layer that enforces allowed sites and step limits in code, and the whole team is also available
as an MCP server, so AI assistants (Claude, Cursor) can call "test this website" as a tool.

Status: full team working (Mapper, Planner, Workers with personas, Judge, Reporter, Reproducer), web UI, MCP server, scorecard. Design: see [PROJECT.md](PROJECT.md).

![Web UI after a run: 5 test cases, 3 bugs confirmed with evidence](docs/ui-screenshot.png)

## Run it with the web UI (React + Tailwind)
```bash
uvicorn target_app:app --port 8000     # the practice shop with planted bugs (optional)
uvicorn server:app --port 8001         # the API that runs the agent team
cd ui && npm install && npm run build  # once; then open http://localhost:8001
```
Enter a website and its rules, press **Start testing**, and watch the Mapper, Planner, Workers and Judge work live.
For UI development with hot reload: `cd ui && npm run dev` and open http://localhost:5173.

Terminal instead of UI: `python run_team.py local-shop`, then `python evaluate.py` for the scorecard.

## How the team works (LangGraph)
```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	mapper(mapper)
	planner(planner)
	tester(tester)
	supervisor(supervisor)
	reporter(reporter)
	reproducer(reproducer)
	report(report)
	__end__([<p>__end__</p>]):::last
	__start__ --> mapper;
	mapper --> planner;
	planner -.-> __end__;
	planner -.-> tester;
	reporter --> reproducer;
	reproducer --> report;
	supervisor -.-> planner;
	supervisor -.-> reporter;
	tester --> supervisor;
	report --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```
- **mapper** (code): visits the site and records pages, buttons, links and fields.
- **planner** (LLM + code checks): writes test cases from the site map and the rules.
- **tester** x N, in parallel (one per test case): a Worker uses the site in its own browser with a **persona**
  (careful, impatient, confused or chaos), then a separate **Judge** decides which rules were broken.
  Every bug must quote the page, and code checks the quote.
- **supervisor** (code): if most testers got stuck, sends feedback to the planner and re-plans once.
- **reporter**: merges duplicate reports into issues (same wrong behaviour, not just same rule) and ranks them.
- **reproducer**: replays every issue in a fresh browser; issues that don't happen again are dropped as flukes.
- **report**: saves the run (steps, evidence, issues, cost) to `runs/`. `evaluate.py` scores it against `truth/`.

## Evals
`python eval_runs.py --runs 5` runs the team and a single-agent baseline 5 times each, grades every run against
the answer key in `truth/` (recall, precision, false alarms, duplicates, cost) and writes `docs/eval-results.md`.
Groq's free tier (200k tokens/day) covers about 2-3 team runs a day; the script stops cleanly at the limit.

**Results so far** (practice shop with 4 planted bugs, `gpt-oss-120b`, 2 runs each, [full table](docs/eval-results.md)):

| Setup | Recall (planted bugs found) | Precision | False alarms | LLM calls | Time |
|---|---|---|---|---|---|
| Multi-agent team | **88%** | 100% | 0 | 98 | ~8.5 min |
| Single agent (same Judge) | 38% | 100% | 0 | 9 | ~45 s |

The team finds more than twice as many bugs, at about 10x the LLM calls. Every issue the team reported was
reproduced in a fresh browser. After the Reporter's grouping rule was tightened, the same runs' reports merge into
exactly the planted bugs (8 reports → 3 issues and 7 → 4), with the "empty email" and "malformed email" bugs kept apart.

**Real website** (saucedemo.com, `problem_user`, a demo shop built for test practice): the team found real bugs
(a product page showing another product, price sorting that does nothing, a last-name field that is always
rejected), and the Judge rejected a false claim. **Known limitation:** on this login-protected single-page app the
Reproducer (with the smaller `gpt-oss-20b` model) sometimes fails to replay a real bug and drops it, so replays on
real sites need a stronger model or recorded click paths.

## Use it from an AI assistant (MCP)
`mcp_server.py` exposes the team as MCP tools: `list_example_sites`, `plan_tests(url, rules)`, `test_website(url, rules)`.
```bash
claude mcp add behavioral-qa -- <repo>/.venv/Scripts/python <repo>/mcp_server.py
```
Then ask, e.g.: "Use behavioral-qa to test http://localhost:8000 with the local-shop rules."

## Setup
Needs Python 3.11+ and Node.js 18+.
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
cp .env.example .env            # then add your API key
pytest
```
