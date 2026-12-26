"""Zero-shot vs few-shot prompting.

Zero-shot: describe the task and hope the model picks the right format.
Few-shot: show 2-4 worked examples so the format (and edge cases) are obvious.
Run: python samples/01_zero_vs_few_shot.py
"""

from __future__ import annotations

from _client import Message, get_client

LABELS = ("positive", "negative", "mixed")

REVIEWS = [
    "Battery lasts two days and the screen is gorgeous.",
    "Stopped charging after a week. Support never replied.",
    "Great camera, but it overheats when I play games.",
]

FEW_SHOT_EXAMPLES = [
    ("Fast delivery and works perfectly.", "positive"),
    ("Box arrived crushed and the lid is cracked.", "negative"),
    ("Nice sound, terrible battery.", "mixed"),
]


def _guess(review: str) -> str:
    text = review.lower()
    good = any(w in text for w in ("great", "gorgeous", "lasts", "perfect"))
    bad = any(w in text for w in ("stopped", "never", "overheats", "terrible"))
    return "mixed" if good and bad else "positive" if good else "negative"


def _mock(messages: list[Message]) -> str:
    review = messages[-1]["content"].split("Review:")[-1].split("\n")[0].strip()
    label = _guess(review)
    if "Examples:" in messages[-1]["content"]:
        return label
    # Zero-shot replies are chattier and harder to parse, like real models often are.
    return f"I would say the sentiment of this review is {label.capitalize()}."


MOCK_RULES = [(r"Review:", _mock)]


def zero_shot(review: str) -> str:
    return f"Classify the sentiment of this product review.\nReview: {review}"


def few_shot(review: str) -> str:
    examples = "\n".join(f"Review: {r}\nLabel: {label}" for r, label in FEW_SHOT_EXAMPLES)
    return (
        f"Classify the sentiment as one of: {', '.join(LABELS)}. Reply with the label only.\n"
        f"Examples:\n{examples}\n\nReview: {review}\nLabel:"
    )


def is_clean_label(reply: str) -> bool:
    return reply.strip().lower() in LABELS


def main() -> dict[str, list[str]]:
    client = get_client(MOCK_RULES)
    results: dict[str, list[str]] = {"zero_shot": [], "few_shot": []}
    for review in REVIEWS:
        for name, build in (("zero_shot", zero_shot), ("few_shot", few_shot)):
            prompt = build(review)
            reply = client.chat([{"role": "user", "content": prompt}]).strip()
            results[name].append(reply)
    for name, replies in results.items():
        clean = sum(is_clean_label(r) for r in replies)
        print(f"\n== {name}: {clean}/{len(replies)} replies are a bare label")
        for review, reply in zip(REVIEWS, replies, strict=True):
            print(f"  {review[:45]:<45} -> {reply}")
    return results


if __name__ == "__main__":
    main()
