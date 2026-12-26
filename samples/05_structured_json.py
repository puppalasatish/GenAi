"""Structured JSON output with validation and repair.

1. Ask for JSON only, with the exact keys and allowed values.
2. Try a cheap local repair (code fences, trailing commas, surrounding prose).
3. Validate. If it still fails, send the errors back to the model once or twice.
Run: python samples/05_structured_json.py
"""

from __future__ import annotations

import json
import re

from _client import get_client

TASK = "Email from Priya: the login page is down for all EU users, please fix by 2026-01-15."

PROMPT = (
    "Turn the message into a ticket. Respond with JSON only, no prose, using exactly "
    'these keys: {"title": str, "priority": "low"|"medium"|"high", "due": "YYYY-MM-DD"}.\n'
    f"Message: {TASK}"
)

MOCK_RULES = [
    (
        r"Fix this JSON",
        '{"title": "EU login page down", "priority": "high", "due": "2026-01-15"}',
    ),
    # First attempt: fenced, trailing comma, and an invalid enum value.
    (
        r"Respond with JSON only",
        'Sure! Here it is:\n```json\n{"title": "EU login page down", '
        '"priority": "urgent", "due": "2026-01-15",}\n```',
    ),
]


def local_repair(text: str) -> str:
    text = re.sub(r"```(?:json)?", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        text = text[start : end + 1]
    return re.sub(r",\s*([}\]])", r"\1", text)


def validate(data: object) -> list[str]:
    if not isinstance(data, dict):
        return ["top level must be an object"]
    errors = []
    if set(data) != {"title", "priority", "due"}:
        errors.append(f"keys must be title, priority, due (got {sorted(data)})")
    if not isinstance(data.get("title"), str) or not data.get("title"):
        errors.append("title must be a non-empty string")
    if data.get("priority") not in ("low", "medium", "high"):
        errors.append(f"priority must be low|medium|high (got {data.get('priority')!r})")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(data.get("due", ""))):
        errors.append("due must be YYYY-MM-DD")
    return errors


def parse(reply: str) -> tuple[dict | None, list[str]]:
    try:
        data = json.loads(local_repair(reply))
    except json.JSONDecodeError as exc:
        return None, [f"invalid JSON: {exc.msg}"]
    errors = validate(data)
    return (data if not errors else None), errors


def main(max_repairs: int = 2) -> dict | None:
    client = get_client(MOCK_RULES)
    reply = client.chat([{"role": "user", "content": PROMPT}])
    data, errors = parse(reply)
    for attempt in range(1, max_repairs + 1):
        if data is not None:
            break
        print(f"attempt {attempt}: {errors}")
        fix = (
            "Fix this JSON so it passes validation. Respond with JSON only.\n"
            f"Errors: {errors}\nJSON: {reply}"
        )
        reply = client.chat([{"role": "user", "content": PROMPT}, {"role": "user", "content": fix}])
        data, errors = parse(reply)
    print("ticket:", data if data is not None else f"gave up: {errors}")
    return data


if __name__ == "__main__":
    main()
