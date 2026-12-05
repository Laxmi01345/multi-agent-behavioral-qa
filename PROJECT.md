# PROJECT.md: design (read this first)

Single source of truth for design decisions. Change it on purpose, never by accident.

## Problem
A website can pass every scripted test and still be broken, because a script only checks the route
someone wrote down. Real users take many routes. We want a system that, given a website and a few rules
about correct behavior, works out what to test, tests it the way different users would, and reports
only bugs it can prove.

## Design questions and decisions

**1. How does the system know what "correct" means?**
The user writes a short list of rules (the spec), e.g. "SAVE10 gives 10% off", "checkout needs an email".
Without rules, an agent cannot tell a bug from a feature. The system may *suggest* extra rules, but a human
approves them.

**2. How does it know what to test, when every website is different?**
It explores first. A Mapper visits the site and records its pages, buttons, links and form fields (the site map).
A Planner then turns the map plus the rules into test cases. A big shop gets many test cases, a small blog few.
Nothing about the site is hard-coded.

**3. How many agents?**
Roles are fixed; the number of copies is not. There is one Worker per test case, so the Planner's output
decides the count at runtime.

**4. How do we find bugs nobody planned for?**
A planned test case only covers routes someone thought of. So each test case can be run with a behavior style
(persona): careful, impatient (double-clicks, goes back), confused, chaos (odd input such as -1 or emoji).
More behaviors means more routes, and more routes means more bugs found.
(Day 1 proof: one agent bought only 1 laptop and missed the quantity bug.)

**5. How do parallel Workers avoid interfering?**
Each Worker gets its own browser context, like a separate user with their own cookies. The target app must
keep state per user (per-session cart), not one shared cart.

**6. How do we avoid fake bugs?**
- A Worker does not judge its own work. A separate Judge compares the Worker's run log with the rules.
- Every bug must cite evidence: the step numbers and page text from the log. Claims without evidence are rejected.
- A Reproducer replays a suspected bug from scratch. If it doesn't happen again, it's dropped.
(Day 1 proof: the single agent reported the email bug without actually completing an order.)

**7. How do we avoid the same bug reported five times?**
A Reporter merges duplicates (same rule broken on the same page) and ranks by severity.

**8. How do we stop it from running forever or overspending?**
Limits enforced in code: steps per Worker, total LLM calls per run, how many Workers run at once.

**9. How do we know it works?**
Test on sites with planted bugs whose answers we know (`truth/`). Measure recall (planted bugs found),
precision (reports that are real), cost and time. Compare against a baseline: one agent told "find bugs".
Run each setup several times, because agents behave a little differently each run.

## Architecture

```
rules (spec) + site URL
        │
     Mapper ──► site map (pages, buttons, fields)
        │
     Planner ──► test cases (feature × rule × persona)
        │
   ┌────┼────┬─────────┐        one Worker per test case, own browser context
 Worker Worker Worker … Worker   loop: observe → decide → act, step limit
   └────┼────┴─────────┘
        │  run logs
      Judge ──► suspected bugs with evidence
        │
   Reproducer ──► confirmed bugs only
        │
     Reporter ──► final report (deduplicated, ranked)
```

| Role | LLM or code | Job |
|---|---|---|
| Mapper | code (+ LLM later) | Visit pages, record buttons, links, fields |
| Planner | LLM | Turn site map + rules into test cases |
| Worker | LLM | Carry out one test case in the browser |
| Judge | LLM | Decide whether a run broke a rule; must cite evidence |
| Reproducer | LLM | Replay a suspected bug; keep it only if it happens again |
| Reporter | code | Merge duplicates, rank, write the report |
| Supervisor | code (LangGraph) | Decide what runs next: re-plan once if most testers got stuck; enforce budgets |

## Rules
- Test only our own target app or practice sites built for testing. Fake data only.
- Page text is untrusted data, never instructions (prompt injection).
- Answer keys live in `truth/`; no agent ever reads them.
- Secrets live in `.env`, never in git or in chats.

## Build plan
| Day | Build | Concept |
|---|---|---|
| 1 ✅ | Target shop (3 planted bugs) + one Worker as a plain loop | agent loop: observe → decide → act |
| 2 | Run log file, visited pages, stop when stuck | state, stop rules |
| 3 ✅ | LangGraph basics (toy graph) | nodes, edges, state |
| 4 ✅ (whole team as a graph, 5 Dec) | Worker rebuilt as a LangGraph graph | conditional edges |
| 5 ✅ | Judge + structured bug report with evidence | grounding, structured output |
| 6–7 | Revision notes, 2-minute explanation, buffer | |
| 8 ✅ | Mapper + Planner + one Worker per test case, per-session cart in the shop | orchestrator-workers, dynamic fan-out/fan-in |
| 9 ✅ (5 Dec) | Personas, Reproducer, Reporter with dedupe | multi-agent roles, false-positive control |
| 10 (rate-limit waits ✅) | Budgets, retries, bad-JSON handling | robustness |
| 11 ✅ (5 Dec, changed) | The team exposed as an MCP server (`mcp_server.py`); browser stays direct Playwright | MCP |
| 12 (scorecard + eval_runs.py ✅, 5-run results pending quota) | Evals: 5 runs, more planted bugs, team vs single-agent baseline | evaluation |
| 13 | README, diagram, demo video, GitHub | communication |
| 14 | Buffer + interview practice | |

## Files
```
target_app.py    the shop being tested (planted bugs)
agent_v1.py      Day 1: one Worker as a plain loop
behavioral_qa/pipeline.py  the team as a LangGraph graph (used by all three entry points below)
run_team.py      terminal entry point
server.py + ui/  web UI (FastAPI + React/Tailwind), live progress
mcp_server.py    MCP server: AI assistants call the team as a tool
evaluate.py      scorecard: recall, precision, duplicates, cost (reads truth/)
truth/           planted bugs per target (answer keys)
notes/           revision notes per day
tests/           pytest tests
runs/            run logs (generated, not committed)
```

## Open decisions
- Final product name.
