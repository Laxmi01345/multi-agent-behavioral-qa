"""The one place that talks to the LLM. To change model or provider, change only this file."""

import json
import os
import time

from dotenv import load_dotenv
from openai import BadRequestError, OpenAI, RateLimitError

load_dotenv()

MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")

_client = OpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",
    max_retries=2,        # quick retries for network blips; rate limits are handled by _create_with_patience
)


# One entry per LLM call: {"seconds", "input_tokens", "output_tokens"}. run_team.py saves it with the run,
# and evaluate.py turns it into cost and time numbers.
usage_log = []


def reset_usage() -> None:
    """Start counting from zero, without a budget (kept for older callers)."""
    start_run()


def usage_summary() -> dict:
    return {
        "llm_calls": len(usage_log),
        "input_tokens": sum(u["input_tokens"] for u in usage_log),
        "output_tokens": sum(u["output_tokens"] for u in usage_log),
        "llm_seconds": round(sum(u["seconds"] for u in usage_log), 1),
    }


RATE_LIMIT_TRIES = 8      # how many times to wait and retry when the provider says "too many requests"
MAX_WAIT_SECONDS = 65     # per-minute limits reset within a minute; anything longer is a daily limit
JSON_TRIES = 2            # extra attempts when the model writes invalid JSON


class DailyLimitReached(RuntimeError):
    """The provider's daily quota is used up: waiting a minute won't help."""


class BudgetExceeded(RuntimeError):
    """This run used all the LLM calls it was allowed (limits.max_llm_calls)."""


call_budget = None        # max LLM calls for the current run; set by start_run()


def start_run(budget: int | None = None) -> None:
    """Start counting a new run from zero, with an optional cap on its LLM calls."""
    global call_budget
    call_budget = budget
    usage_log.clear()


def wait_seconds(headers) -> float | None:
    """How long the provider asks us to wait (the retry-after header), or None if it doesn't say."""
    try:
        return float(headers.get("retry-after"))
    except (TypeError, ValueError):
        return None


def _create_with_patience(**request):
    """Free tiers allow only a few thousand tokens per minute, and parallel Workers hit that quickly.
    On "too many requests", wait as long as the provider asks, then try again."""
    bad_json = 0
    for attempt in range(1, RATE_LIMIT_TRIES + 1):
        try:
            return _client.chat.completions.create(**request)
        except BadRequestError as e:
            # The model wrote invalid JSON and the provider rejected it. A new attempt usually works.
            if not ("validate JSON" in str(e) or "generate JSON" in str(e)) or bad_json == JSON_TRIES:
                raise
            bad_json += 1
        except RateLimitError as e:
            wait = wait_seconds(e.response.headers)
            if wait is not None and wait > MAX_WAIT_SECONDS:
                raise DailyLimitReached(f"LLM usage limit reached; try again in {wait / 60:.0f} min. "
                                        f"Provider says: {str(e)[:300]}") from e
            if attempt == RATE_LIMIT_TRIES:
                raise
            time.sleep(min(wait or 10 * attempt, MAX_WAIT_SECONDS) + 1)


def ask_json(system: str, user: str, temperature: float = 0.3) -> dict:
    """Send instructions + one message, get back a JSON object.
    temperature: 0 = always the same answer (steady), higher = more varied ideas."""
    if call_budget is not None and len(usage_log) >= call_budget:
        raise BudgetExceeded(f"This run used its budget of {call_budget} LLM calls")
    started = time.time()
    reply = _create_with_patience(
        model=MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={"type": "json_object"},
        temperature=temperature,
    )
    usage_log.append({"seconds": time.time() - started,
                      "input_tokens": reply.usage.prompt_tokens if reply.usage else 0,
                      "output_tokens": reply.usage.completion_tokens if reply.usage else 0})
    return json.loads(reply.choices[0].message.content)
