# Step 0: Setup (revision notes)

## What we built
A project skeleton that runs: folders, git, a virtual environment, a design doc and one test.

## Each file and why it exists
| File | What it is | Why |
|---|---|---|
| `PROJECT.md` | The design doc | Every decision in one place. Any AI chat reads this first, so it can't drift into a different project. |
| `README.md` | Front page on GitHub | A recruiter reads this. Later it gets the architecture diagram and score. |
| `.gitignore` | List of files git must skip | Keeps `.env` (your API key) and `.venv` out of GitHub. |
| `.env.example` | Template for secrets | Shows which keys are needed, without the real values. |
| `requirements.txt` | Libraries to install | We add a library only in the step that needs it, so you know why each one is there. |
| `investigator/__init__.py` | Makes the folder a Python package | Lets other code say `import investigator`. |
| `tests/test_setup.py` | First test | Proves the skeleton works and checks the answer-key rule. |

## Concepts
- **Virtual environment (`.venv`)**: a private folder of libraries just for this project, so its versions don't clash with other projects.
- **Ground truth / answer key**: the known correct root cause of each test incident. Stored in `truth/`.
- **Why `data/` and `truth/` are separate**: the agent's tools can only read `data/`. If the answer sat next to
  the evidence, the agent could read it and its score would be fake. The test enforces this.
- **Secrets never in git**: once a key is pushed to GitHub, treat it as leaked, even if you delete it later.

## Recall questions
- Why is `.env` in `.gitignore`, and why do we commit `.env.example`?
- Why must `truth/` live outside `data/`?
- What does a virtual environment protect you from?
