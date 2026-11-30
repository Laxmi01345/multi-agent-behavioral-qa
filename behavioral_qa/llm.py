"""The one place that talks to the LLM. To change model or provider, change only this file."""

import json
import os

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


def ask_json(system: str, user: str, temperature: float = 0.3) -> dict:
    """Send instructions + one message, get back a JSON object.
    temperature: 0 = always the same answer (steady), higher = more varied ideas."""
    reply = _client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={"type": "json_object"},
        temperature=temperature,
    )
    return json.loads(reply.choices[0].message.content)
