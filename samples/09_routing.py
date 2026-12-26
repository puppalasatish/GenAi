"""Routing / classification.

A small, cheap call picks a label from a fixed set; code then sends the
request to a specialised prompt (or model). Never trust the label blindly:
normalise it and fall back to a safe default.
Run: python samples/09_routing.py
"""

from __future__ import annotations

from _client import Message, chat_messages, get_client

ROUTES = {
    "billing": "You are a billing assistant. Be precise about amounts and dates.",
    "technical": "You are a support engineer. Ask for logs and give numbered steps.",
    "sales": "You are a friendly sales assistant. Keep it short, no pressure.",
    "other": "You are a general helpdesk assistant. Offer to connect a human.",
}

CLASSIFY_SYSTEM = (
    f"Classify the customer message into one of: {', '.join(ROUTES)}. "
    "Reply with the single label in lowercase and nothing else."
)

KEYWORDS = {
    "billing": ("invoice", "charged", "refund"),
    "technical": ("error", "crash", "login"),
    "sales": ("pricing", "plan", "demo"),
}


def _mock_classify(messages: list[Message]) -> str:
    text = messages[-1]["content"].lower()
    for label, words in KEYWORDS.items():
        if any(w in text for w in words):
            return f" {label.capitalize()}.\n"  # a bit messy on purpose
    return "unsure"


MOCK_RULES = [
    (r"Classify the customer message", _mock_classify),
    (r"billing assistant", "I can see a duplicate charge; a refund will be issued in 3-5 days."),
    (r"support engineer", "1. Clear the app cache. 2. Retry. 3. If it fails, send the log file."),
    (r"sales assistant", "The Team plan is 8 USD per user per month. Want a demo?"),
    (r"helpdesk", "Let me connect you with a colleague who can help."),
]


def normalise(label: str) -> str:
    clean = label.strip().strip(".").lower()
    return clean if clean in ROUTES else "other"


def handle(client, message: str) -> tuple[str, str]:
    label = normalise(client.chat(chat_messages(CLASSIFY_SYSTEM, message)))
    reply = client.chat(chat_messages(ROUTES[label], message))
    return label, reply


def main() -> list[tuple[str, str]]:
    client = get_client(MOCK_RULES)
    messages = [
        "I was charged twice on my last invoice.",
        "The app shows an error when I try to login.",
        "What does your pricing look like for 20 people?",
        "Do you have an office in Pune?",
    ]
    results = []
    for message in messages:
        label, reply = handle(client, message)
        results.append((label, reply))
        print(f"[{label:<9}] {message}\n            -> {reply}")
    return results


if __name__ == "__main__":
    main()
