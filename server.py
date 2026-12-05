"""API for the web UI: start a QA run on any URL and stream the team's progress live.

Run it:  uvicorn server:app --port 8001
UI (dev):  cd ui && npm run dev   ->  http://localhost:5173   (calls this API through a proxy)
UI (built): cd ui && npm run build, then open http://localhost:8001

Endpoints:
  GET  /api/presets           sites from targets.yaml, to fill the form quickly
  POST /api/runs              {"url": "...", "rules": ["...", ...]}  ->  {"id": "..."}
  GET  /api/runs/{id}/events  live progress as Server-Sent Events (one JSON event per message)
"""

import asyncio
import json
import threading
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from behavioral_qa.config import ROOT, load_targets
from behavioral_qa.sites import make_site
from behavioral_qa.pipeline import run_pipeline

app = FastAPI(title="Behavioral QA")
runs: dict[str, list[dict]] = {}       # run id -> its events so far (the UI reads them in order)
busy = threading.Lock()                # one run at a time: runs share the browser budget and the LLM cost counter


class RunRequest(BaseModel):
    url: str
    rules: list[str]


@app.get("/api/presets")
def presets():
    return [{"name": s["name"], "url": s["url"], "rules": s["rules"]} for s in load_targets()["sites"]]


@app.post("/api/runs")
def start_run(req: RunRequest):
    targets = load_targets()
    try:
        site = make_site(req.url, req.rules, targets["sites"])
    except ValueError as e:
        raise HTTPException(400, str(e))
    if not busy.acquire(blocking=False):
        raise HTTPException(409, "A run is already in progress. Wait for it to finish.")

    run_id = uuid4().hex[:8]
    events = runs[run_id] = []
    events.append({"type": "start", "site": site, "limits": targets["limits"]})

    def work():
        try:
            run_pipeline(site, targets["limits"], events.append)
        except Exception as e:                     # show the problem in the UI instead of failing silently
            events.append({"type": "error", "text": f"{type(e).__name__}: {str(e)[:300]}"})
        finally:
            events.append({"type": "end"})
            busy.release()

    # Playwright's sync API can't run inside the server's event loop, so the team runs in its own thread.
    threading.Thread(target=work, daemon=True).start()
    return {"id": run_id}


@app.get("/api/runs/{run_id}/events")
async def run_events(run_id: str):
    if run_id not in runs:
        raise HTTPException(404, "Unknown run")
    events = runs[run_id]

    async def stream():
        sent = 0
        while True:
            while sent < len(events):
                yield f"data: {json.dumps(events[sent])}\n\n"
                sent += 1
                if events[sent - 1]["type"] == "end":
                    return
            await asyncio.sleep(0.3)

    return StreamingResponse(stream(), media_type="text/event-stream")


# The built React app (ui/dist), if it exists, is served at "/".
if (ROOT / "ui" / "dist").is_dir():
    app.mount("/", StaticFiles(directory=ROOT / "ui" / "dist", html=True), name="ui")
