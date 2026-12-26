"""Self-consistency voting.

Sample the same reasoning prompt several times at a higher temperature,
parse each final answer and take the majority. Agreement rate doubles as a
cheap confidence score.
Run: python samples/04_self_consistency.py
"""

from __future__ import annotations

import itertools
import re
from collections import Counter

from _client import Message, get_client

PROMPT = (
    "A shop sells pens in packs of 6. Riya needs 40 pens. How many packs must she buy?\n"
    "Think briefly, then end with 'Answer: <integer>'."
)

# Fake "noisy" model: mostly right, sometimes forgets to round up.
NOISY_REPLIES = [
    "40 / 6 = 6.67, round up.\nAnswer: 7",
    "6 packs give 36, not enough.\nAnswer: 7",
    "40 / 6 is about 6.\nAnswer: 6",
    "7 packs = 42 pens >= 40.\nAnswer: 7",
    "Six packs.\nAnswer: 6",
]


def mock_rules() -> list:
    replies = itertools.cycle(NOISY_REPLIES)

    def reply(_: list[Message]) -> str:
        return next(replies)

    return [(r"packs of 6", reply)]


def extract(reply: str) -> str | None:
    match = re.search(r"Answer:\s*(\S+)", reply)
    return match.group(1).strip(".") if match else None


def vote(answers: list[str | None]) -> tuple[str | None, float]:
    """Return the majority answer and the share of samples that agreed."""
    valid = [a for a in answers if a is not None]
    if not valid:
        return None, 0.0
    winner, count = Counter(valid).most_common(1)[0]
    return winner, count / len(answers)


def main(n: int = 5) -> tuple[str | None, float]:
    client = get_client(mock_rules())
    messages = [{"role": "user", "content": PROMPT}]
    answers = [extract(client.chat(messages, temperature=0.8)) for _ in range(n)]
    winner, agreement = vote(answers)
    print(f"samples: {answers}")
    print(f"majority answer: {winner}  (agreement {agreement:.0%})")
    if agreement < 0.6:
        print("low agreement -> treat as uncertain, ask a human or a stronger model")
    return winner, agreement


if __name__ == "__main__":
    main()
