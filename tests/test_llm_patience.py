"""The rate-limit handling, tested with a fake client (no network)."""

from unittest.mock import MagicMock, patch

import httpx
import pytest
from openai import BadRequestError, RateLimitError

from behavioral_qa import llm


def rate_limited(retry_after):
    response = httpx.Response(429, headers={"retry-after": str(retry_after)},
                              request=httpx.Request("POST", "https://api.groq.com"))
    return RateLimitError("too many requests", response=response, body=None)


def test_waits_as_asked_then_succeeds():
    ok = MagicMock()
    with patch.object(llm._client.chat.completions, "create", side_effect=[rate_limited(2), ok]), \
         patch("behavioral_qa.llm.time.sleep") as sleep:
        assert llm._create_with_patience(model="m") is ok
    sleep.assert_called_once_with(3)            # 2 s asked + 1 s margin


def test_daily_limit_stops_with_a_clear_error():
    with patch.object(llm._client.chat.completions, "create", side_effect=[rate_limited(12000)]), \
         patch("behavioral_qa.llm.time.sleep"):
        with pytest.raises(llm.DailyLimitReached):
            llm._create_with_patience(model="m")


def test_budget_stops_extra_calls():
    llm.start_run(budget=2)
    llm.usage_log.extend([{"seconds": 0, "input_tokens": 0, "output_tokens": 0}] * 2)
    with pytest.raises(llm.BudgetExceeded):
        llm.ask_json("system", "user")
    llm.start_run()


def test_retries_when_the_model_writes_invalid_json():
    bad = BadRequestError("Failed to validate JSON", response=httpx.Response(
        400, request=httpx.Request("POST", "https://api.groq.com")), body=None)
    ok = MagicMock()
    with patch.object(llm._client.chat.completions, "create", side_effect=[bad, bad, ok]):
        assert llm._create_with_patience(model="m") is ok
