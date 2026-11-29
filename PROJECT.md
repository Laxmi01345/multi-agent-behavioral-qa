# PROJECT.md: design (read this first)

Single source of truth for design decisions. Change it on purpose, never by accident.

## Problem
When an app breaks, the cause hides across logs, recent deploys and config changes.
An on-call engineer hunts through them by hand while the service stays broken.
This agent investigates and explains the root cause, with evidence, so the human decides faster.

## User
An on-call engineer on a small team (or a solo developer). Tired, under time pressure, needs an answer fast.
Promise: faster, better-informed humans, not "no humans".

## Flow
alert -> hypotheses -> investigate with tools -> rank causes by evidence -> report -> human approval before any action

## Requirements (v1)
- Input: one alert (text or JSON), e.g. "checkout-service errors spiked at 14:05".
- Incident types: bad config change, bad deploy, resource exhaustion, outside service failing.
- Output report: root cause, evidence (each claim cites a log line, deploy or config entry), confidence,
  suggested fix, what it couldn't check.
- Read-only. Step limit and cost limit per run.
- Every step of a run is recorded (trace).

## Non-requirements (v1)
No automatic fixes. No live monitoring. No real company systems or data. No users/logins. No 100% accuracy claim.

## Never without a human
Rollbacks, restarts, config edits, messaging people, reading sensitive data.

## Success
- True cause is the top answer in >= 70% of test incidents.
- Every claim has retrieved evidence.
- Each run stays under the step and cost limit.

## Key design rules
1. **Evidence or it didn't happen.** Every claim points to data the agent actually retrieved.
2. **Answer keys stay out of reach.** Evidence lives in `data/`, answer keys in `truth/`. The agent's tools only read `data/`.
3. **Adapter pattern.** Tools keep fixed inputs/outputs; the data source behind them can change
   (files -> git repo -> Grafana/Jaeger) without changing the agent.
4. **Log text is untrusted.** It may contain prompt injection.

## Folder layout
```
investigator/      the agent's code (tools, loop, report)
data/incidents/    evidence per incident: logs.txt, deploys.json, config_changes.json
truth/             answer keys (agent never reads these)
tests/             pytest tests
notes/             revision notes, one file per step
runs/              trace logs (generated, not committed)
```

## Build steps
| # | Step | Concept |
|---|---|---|
| 0 | Setup | project structure |
| 1 | 3 hand-written incidents + answer keys | test data, red herrings |
| 2 | Tools in plain Python | tool design |
| 3 | Agent v0: own ReAct loop, max 10 steps | tool calling, agent loop |
| 4 | Structured report (Pydantic) | structured output, grounding |
| 5 | Eval script vs truth/ | evals |
| 6 | Generator: 30 incidents with noise + red herrings | synthetic data |
| 7 | LangGraph version | graph, state, conditional edges |
| 8 | Supervisor + specialists in parallel | multi-agent orchestration |
| 9 | Approval gate (pause/resume) | human-in-the-loop, checkpoints |
| 10 | Memory of past incidents | long-term memory (RAG) |
| 11 | Prompt-injection test | AI security |
| 12 | Tracing + cost/latency | observability |
| 13 | Git/repo tools via adapter, MCP server | adapters, MCP |
| 14 | FastAPI + Docker + CI | backend, CI/CD |
| 15 | Deploy + README + demo video | communication |

## Open decisions
- Model (decide at step 3).
