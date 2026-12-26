"""Chain-of-thought vs answer-only.

Asking for short reasoning before the answer often helps on multi-step
problems. Always ask for a fixed final line so code can parse the result.
Run: python samples/03_chain_of_thought.py
"""

from __future__ import annotations

import re

from _client import get_client

PROBLEM = (
    "A bat and a ball cost 1.10 in total. The bat costs 1.00 more than the ball. "
    "How much does the ball cost?"
)
EXPECTED = 0.05

ANSWER_ONLY = f"{PROBLEM}\nReply with the number only."
STEP_BY_STEP = (
    f"{PROBLEM}\nThink step by step in at most 4 short lines. "
    "Then write the final line exactly as 'Answer: <number>'."
)

MOCK_RULES = [
    (
        r"step by step",
        "Let ball = x, so bat = x + 1.00.\n"
        "x + (x + 1.00) = 1.10 -> 2x = 0.10.\n"
        "x = 0.05.\nAnswer: 0.05",
    ),
    # The classic "intuitive" mistake, which answer-only prompts tend to produce.
    (r"number only", "0.10"),
]


def parse_answer(reply: str) -> float | None:
    """Prefer an explicit 'Answer:' line, else fall back to the last number."""
    match = re.search(r"Answer:\s*\$?(-?\d+(?:\.\d+)?)", reply)
    numbers = re.findall(r"-?\d+(?:\.\d+)?", reply)
    if match:
        return float(match.group(1))
    return float(numbers[-1]) if numbers else None


def main() -> dict[str, float | None]:
    client = get_client(MOCK_RULES)
    results = {}
    for name, prompt in (("answer_only", ANSWER_ONLY), ("chain_of_thought", STEP_BY_STEP)):
        reply = client.chat([{"role": "user", "content": prompt}])
        value = parse_answer(reply)
        ok = value is not None and abs(value - EXPECTED) < 1e-9
        results[name] = value
        print(f"\n== {name} ({'correct' if ok else 'wrong'})\n{reply}")
    return results


if __name__ == "__main__":
    main()
