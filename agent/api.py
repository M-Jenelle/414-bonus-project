"""Call the OpenAI Responses API with local browser images and a JSON schema."""

import base64
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from scripts.study import ROOT


DEFAULT_MODEL = "gpt-5.4-mini-2026-03-17"
SETTINGS = ("OPENAI_API_KEY", "OPENAI_MODEL", "PLAYTEST_BROWSER")


def config():
    """Read simple KEY=value entries without executing .env as shell code."""
    env = ROOT / ".env"
    settings = {}
    if env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.strip().removeprefix("export ").partition("=")
            key = key.strip()
            if sep and key in SETTINGS:
                settings[key] = value.strip().strip("'\"")
    return {key: os.environ.get(key) or settings.get(key) or "" for key in SETTINGS}


def json_object(properties):
    return {
        "type": "object", "properties": properties,
        "required": list(properties), "additionalProperties": False,
    }


class ApiError(RuntimeError):
    pass


class Evaluator:
    def __init__(self, key, model):
        self.key = key
        self.model = model

    def respond(self, prompt, images, properties):
        content = [{"type": "input_text", "text": prompt}]
        for screenshot in images:
            image = base64.b64encode(screenshot).decode("ascii")
            content.append({
                "type": "input_image", "detail": "high",
                "image_url": f"data:image/jpeg;base64,{image}",
            })
        payload = {
            "model": self.model,
            "input": [{"role": "user", "content": content}],
            "reasoning": {"effort": "low"},
            "max_output_tokens": 2000,
            "store": False,
            "text": {"format": {
                "type": "json_schema", "name": "playtest_response",
                "strict": True, "schema": json_object(properties),
            }},
        }
        request = Request(
            "https://api.openai.com/v1/responses",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=90) as response:
                raw = json.load(response)
        except HTTPError as exc:
            # API error bodies can echo credential fragments. Log the status only.
            hint = {
                401: "Check the API key.",
                403: "Check the API project's permissions.",
                404: "Check the model ID and project access.",
                429: "Check API credits or rate limits before resuming.",
            }.get(exc.code, "Check the API service and model settings.")
            raise ApiError(f"OpenAI API returned HTTP {exc.code}. {hint}") from None
        except (URLError, TimeoutError):
            raise ApiError("Could not reach the OpenAI API. Check network access before resuming.") from None
        outputs = [
            part["text"] for item in raw.get("output", [])
            for part in item.get("content", []) if part.get("type") == "output_text"
        ]
        if raw.get("status") != "completed" or not outputs:
            raise ApiError("The model did not return a complete structured response.")
        try:
            answer = json.loads("".join(outputs))
        except json.JSONDecodeError:
            raise ApiError("The model response could not be parsed as JSON.") from None
        return {
            "answer": answer, "model": raw.get("model"), "response_id": raw.get("id"),
            "usage": raw.get("usage"),
        }
