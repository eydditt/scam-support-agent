import json
from pathlib import Path
import urllib.request

from service import setting

PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "classify.txt"
TYPES = {"scam", "takeover", "payment", "merchant", "history", "other"}
SAFE_SIGNALS = {"scam", "takeover", "payment", "merchant", "history", "pending", "sent", "impersonation", "pressure"}


class ModelUnavailable(Exception):
    pass


def classify_model(url, model, flags, timeout=2):
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": PROMPT.read_text(encoding="utf-8-sig")},
            {"role": "user", "content": json.dumps(sorted(flags & SAFE_SIGNALS))},
        ],
        "max_tokens": 96,
        "response_format": {"type": "json_object"},
    }
    native = url.rstrip("/").endswith("/api/chat")
    if native:
        payload.pop("max_tokens")
        payload.pop("response_format")
        payload.update({
            "stream": False,
            "think": False,
            "format": {
                "type": "object", "properties": {
                    "type": {"type": "string", "enum": sorted(TYPES)},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                },
                "required": ["type", "confidence"], "additionalProperties": False,
            },
            "options": {"num_predict": 64, "temperature": 0},
        })
    headers = {"Content-Type": "application/json"}
    if setting("MODEL_API_KEY"):
        headers["Authorization"] = "Bearer " + setting("MODEL_API_KEY")
    request = urllib.request.Request(url, json.dumps(payload).encode(), headers)
    for _ in range(2):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = json.load(response)
            if native:
                content = data["message"]["content"]
                usage = {"prompt_tokens": data["prompt_eval_count"], "completion_tokens": data["eval_count"]}
            else:
                content = data["choices"][0]["message"]["content"]
                usage = data.get("usage", {})
            result = json.loads(content)
            confidence = result["confidence"]
            if set(result) != {"type", "confidence"} or result["type"] not in TYPES:
                raise ValueError("unexpected schema")
            if type(confidence) not in (int, float) or not 0 <= confidence <= 1:
                raise ValueError("invalid confidence")
            counts = {
                "input_tokens": max(0, int(usage.get("prompt_tokens", 0))),
                "output_tokens": max(0, int(usage.get("completion_tokens", 0))),
            }
            return result["type"], confidence, counts
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            continue
    raise ModelUnavailable("model request failed validation or timed out")
