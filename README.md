# Multi-Agent Behavioral QA System

AI agents that use a website like real users, compare what happens with a short spec of how the site should
behave, and file bug reports where every claim cites evidence (logged actions and screenshots).
Browser access goes through the Playwright MCP server, behind a guard layer that enforces allowed sites,
allowed tools and step limits in code.

Status: step 0 (setup). Design: see [PROJECT.md](PROJECT.md).

## Setup
Needs Python 3.11+ and Node.js 18+.
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
cp .env.example .env            # then add your API key
pytest
```
