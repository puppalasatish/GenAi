"""Guardrails: redact PII before it leaves your machine.

Replace emails, phone numbers, card numbers and IPs with numbered
placeholders, send only the redacted text, then put the real values back in
the reply locally. The mapping never goes to the provider.
Run: python samples/14_pii_guardrails.py
"""

from __future__ import annotations

import re

from _client import chat_messages, get_client

PATTERNS = {
    "EMAIL": r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+",
    "CARD": r"\b(?:\d[ -]?){13,19}\b",
    "PHONE": r"(?<![\w+])\+?\d(?:[ -]?\d){9,12}\b",
    "IP": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
}


def luhn_ok(number: str) -> bool:
    digits = [int(d) for d in re.sub(r"\D", "", number)][::-1]
    total = sum(
        d if i % 2 == 0 else (d * 2 - 9 if d * 2 > 9 else d * 2) for i, d in enumerate(digits)
    )
    return total % 10 == 0


def redact(text: str) -> tuple[str, dict[str, str]]:
    mapping: dict[str, str] = {}
    counters: dict[str, int] = {}

    for kind, pattern in PATTERNS.items():  # order matters: cards before phones

        def replace(match: re.Match, kind: str = kind) -> str:
            value = match.group(0)
            if kind == "CARD" and not luhn_ok(value):
                return value
            counters[kind] = counters.get(kind, 0) + 1
            placeholder = f"[{kind}_{counters[kind]}]"
            mapping[placeholder] = value
            return placeholder

        text = re.sub(pattern, replace, text)
    return text, mapping


def restore(text: str, mapping: dict[str, str]) -> str:
    for placeholder, value in mapping.items():
        text = text.replace(placeholder, value)
    return text


SYSTEM = "Draft a short, polite reply to the customer. Keep placeholders like [EMAIL_1] as is."
MOCK_RULES = [
    (
        r"refund",
        "Hi, we have started the refund for card [CARD_1]. "
        "A confirmation will be sent to [EMAIL_1] within 2 days.",
    ),
]


def main() -> dict[str, str]:
    client = get_client(MOCK_RULES)
    message = (
        "Please refund my order. Card 4111 1111 1111 1111, email asha.k@example.com, "
        "call me on +91 98765 43210. I logged in from 10.0.0.12."
    )
    redacted, mapping = redact(message)
    print(f"sent to model : {redacted}")
    reply = client.chat(chat_messages(SYSTEM, redacted))
    final = restore(reply, mapping)
    print(f"model reply   : {reply}\nshown to user : {final}")
    return {"redacted": redacted, "reply": reply, "final": final}


if __name__ == "__main__":
    main()
