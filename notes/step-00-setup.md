# Step 0: Setup (revision notes)

## What we built
A skeleton that runs: folders, git, a virtual environment, the design doc, a targets file and 3 tests.

## Each file and why it exists
| File | What it is | Why |
|---|---|---|
| `PROJECT.md` | The design doc | Every decision in one place. Any AI chat reads it first, so it can't drift into a different project. |
| `targets.yaml` | Sites, specs, limits | The *only* sites the agents may visit. The guard (step 3) reads its domain list. |
| `truth/` | Known bugs per site | The answer key. Only the eval script reads it. |
| `behavioral_qa/config.py` | Loads `targets.yaml` | One place to read settings, so every part of the system sees the same limits. |
| `.gitignore` | Files git must skip | Keeps `.env` (API key), `.venv` and `runs/` out of GitHub. |
| `.env.example` | Template for secrets | Shows which keys are needed, without real values. |
| `requirements.txt` | Libraries | Added only in the step that needs them, so you know why each is there. |
| `tests/test_setup.py` | First tests | Proves the skeleton works and checks the answer-key rule. |

## Concepts
- **Virtual environment (`.venv`)**: a private folder of libraries for this project only, so versions don't clash
  with other projects. It stores its own folder path, which is why we rebuilt it after renaming the folder.
- **Oracle**: whatever tells you the *correct* behavior. Here, the 5-line spec in `targets.yaml`. Without an oracle
  an agent can't tell a bug from a feature.
- **Ground truth / answer key**: bugs we already know exist, in `truth/`. Lets us measure recall (how many known
  bugs were found) and precision (how many reports were real).
- **Why known bugs never go in `targets.yaml`**: agents read that file. If the answers were in it, the agent could
  copy them and the score would be fake. A test enforces this.
- **Config outside code**: sites and limits live in YAML, so adding a site means editing a file, not code.
- **Secrets never in git**: once a key is pushed to GitHub, treat it as leaked, even if you delete it later.

## Environment check
- Node.js v24.13.0 and npx 11.6.2 are installed. Playwright MCP runs on Node, so step 2 can use it.

## Recall questions
- What is an oracle in testing, and what is ours?
- Why do known bugs live in `truth/` and not in `targets.yaml`?
- Why did the virtual environment need to be rebuilt after the folder was renamed?
