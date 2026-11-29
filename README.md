# Incident Investigator

An AI agent that tells on-call engineers **why** their app broke. Given an alert, it reads logs, recent deploys
and config changes, tests theories against the evidence, and writes a root-cause report where every claim
cites its evidence. It never changes anything without human approval.

Status: step 0 (setup). Design: see [PROJECT.md](PROJECT.md).

## Setup
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
cp .env.example .env            # then add your API key
pytest
```
