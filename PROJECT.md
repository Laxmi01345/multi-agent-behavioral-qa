# PROJECT.md: design (read this first)

Single source of truth for design decisions. Change it on purpose, never by accident.

## Problem
Websites ship with behavior bugs: the page loads, but the cart total is wrong, a button does nothing,
a form accepts bad input. Scripted UI tests only check what someone thought to write down.
This system sends AI agents to use a website like real users, compares what happens with a short spec
of how the site *should* behave, and files bug reports backed by evidence.

## User
A developer or QA engineer on a small team who wants exploratory testing without writing test scripts.
Promise: likely bugs with evidence for a human to confirm, not "no QA needed".

## Agents
An **agent** here is a role with its own instructions that uses the model and may use tools.

| Version | Agents | Code (not an LLM) |
|---|---|---|
| v1 | **Explorer** (uses the site through browser tools on one mission), **Judge** (compares behavior with the spec, writes the bug report) | Reporter, guard layer |
| v2 | 3 Explorer personas (careful, impatient, chaos user), Judge, **Reproducer** (replays a bug to confirm it) | Supervisor + Reporter inside a LangGraph graph |

Each new agent must earn its place by improving the eval score.

## Flow (v1)
mission + spec -> Explorer acts in the browser (guarded) -> action log + screenshots -> Judge -> validated bug report

```
Model -> GUARD (our code) -> Playwright MCP server -> real browser
          blocks anything not allowed
```

## Requirements (v1)
- Input: a site from `targets.yaml` plus a plain-English mission, e.g. "add two items and check out".
- Explorer works only through Playwright MCP tools, which reach the browser via the guard layer.
- Bug report (Pydantic): title, steps to reproduce, expected (from the spec), actual, evidence
  (action log entries + screenshot), severity.
- Every claim cites evidence from the action log.
- Every step of a run is written to a JSON-lines log in `runs/`.

## Non-requirements (v1)
No testing sites we don't own or that aren't made for practice. No logins with real accounts. No load testing.
No fixing bugs. No claim of finding every bug.

## Guard rules (enforced in code, not in the prompt)
- Allowed tools only (from a fixed list).
- Allowed domains only (from `targets.yaml`).
- A pause between actions.
- A step limit per run.
- Page text is untrusted: it may contain prompt injection.

## Success
- Recall: share of known bugs (from `truth/`) that the system finds.
- Precision: share of reported bugs that are real.
- Cost and steps per mission.
- Must beat a baseline: a single prompt that just says "find bugs".

## Key design rules
1. **Evidence or it didn't happen.** Every claim points to a logged action or screenshot.
2. **Answer keys stay out of reach.** Known bugs live in `truth/`. No agent prompt or tool ever reads it.
   Only the eval script does.
3. **Guard every tool call.** The model never talks to the browser directly.
4. **Swap the model easily.** One small function calls the LLM, so changing provider touches one file.

## Stack
Python · Playwright MCP server (`@playwright/mcp`, needs Node.js, version pinned) · official MCP Python SDK (client) ·
one tool-calling LLM API · plain Python loop in v1, LangGraph in v2 · Pydantic · `targets.yaml` + `.env` ·
JSON-lines logs · pytest + a scoring script.

## Folder layout
```
behavioral_qa/   the system's code (guard, agents, report)
targets.yaml     sites, specs, limits (what the agents may see)
truth/           known bugs per site (answer keys, eval only)
tests/           pytest tests
notes/           revision notes, one file per step
runs/            run logs and screenshots (generated, not committed)
```

## Build steps
| # | Step | Concept | Done when |
|---|---|---|---|
| 0 | Repo, venv, `.env`, `.gitignore`, PROJECT.md, targets.yaml, check Node.js | project setup | the skeleton runs |
| 1 | **Your work:** pick 2 practice sites, use them by hand, write a 5-line spec each, copy known bugs into `truth/` | oracle, ground truth | specs and answer keys exist |
| 2 | Connect to Playwright MCP, list its tools, open a page and print its snapshot, no LLM | MCP client, tool discovery | a page's snapshot prints |
| 3 | Guard layer: allowed domains, allowed tools, pauses, step counter | least privilege, hard limits | an unlisted address is refused |
| 4 | Explorer: LLM loop on one mission through the guarded tools, step limit, full log | agent loop, tool calling | it finishes one mission |
| 5 | Judge + bug report: compare with spec, cite evidence, validated report | grounding, structured output | every claim has evidence |
| 6 | Eval harness: all missions on sites with known bugs; recall, precision, cost; plus "find bugs" baseline | evaluation | first scoreboard |
| 7 | v2: personas, Reproducer, LangGraph, single-agent vs team comparison | multi-agent orchestration | a comparison table |
| 8 | README, results table, demo recording | communication | understandable in 5 minutes |

## Open decisions
- Model / API key (decide at step 4).
- The 2 practice sites (step 1).
