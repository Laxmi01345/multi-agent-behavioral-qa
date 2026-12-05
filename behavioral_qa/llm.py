"""The one place that talks to the LLM. To change model or provider, change only this file."""

import json
import os
import time

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")

# max_retries: if Groq says "too many requests", wait and try again instead of crashing.
_client = OpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",
    max_retries=5,
)


# One entry per LLM call: {"seconds", "input_tokens", "output_tokens"}. run_team.py saves it with the run,
# and evaluate.py turns it into cost and time numbers.
usage_log = []


def reset_usage() -> None:
    """Start counting from zero (one count per run; the web server runs many runs in one process)."""
    usage_log.clear()


def usage_summary() -> dict:
    return {
        "llm_calls": len(usage_log),
        "input_tokens": sum(u["input_tokens"] for u in usage_log),
        "output_tokens": sum(u["output_tokens"] for u in usage_log),
        "llm_seconds": round(sum(u["seconds"] for u in usage_log), 1),
    }


def ask_json(system: str, user: str, temperature: float = 0.3) -> dict:
    """Send instructions + one message, get back a JSON object.
    temperature: 0 = always the same answer (steady), higher = more varied ideas."""
    started = time.time()
    reply = _client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={"type": "json_object"},
        temperature=temperature,
    )
    usage_log.append({"seconds": time.time() - started,
                      "input_tokens": reply.usage.prompt_tokens if reply.usage else 0,
                      "output_tokens": reply.usage.completion_tokens if reply.usage else 0})
    return json.loads(reply.choices[0].message.content)
