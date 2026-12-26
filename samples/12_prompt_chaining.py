"""Prompt chaining.

Split one big ask into small steps where each output feeds the next prompt:
outline -> draft -> title. Small steps are easier to test, and you can check
(and stop) between them instead of debugging one giant prompt.
Run: python samples/12_prompt_chaining.py
"""

from __future__ import annotations

from _client import get_client

TOPIC = "why small pull requests get reviewed faster"

MOCK_RULES = [
    (
        r"Write a 3-point outline",
        "- Small diffs are quick to read\n- Reviewers find bugs more easily\n"
        "- Fast feedback keeps work moving",
    ),
    (
        r"Write one short paragraph",
        "A small pull request can be read in a few minutes, so reviewers pick it up "
        "sooner. With less code on screen, bugs stand out and comments are concrete. "
        "Quick feedback means the author stays in context and merges the same day.",
    ),
    (r"Suggest one title", "Small PRs, Fast Reviews"),
]


def step(client, prompt: str) -> str:
    return client.chat([{"role": "user", "content": prompt}]).strip()


def outline(client, topic: str) -> list[str]:
    text = step(client, f"Write a 3-point outline about {topic}. One '- ' bullet per line.")
    points = [ln[2:].strip() for ln in text.splitlines() if ln.strip().startswith("- ")]
    if len(points) != 3:
        raise ValueError(f"expected 3 outline points, got {len(points)}: {text!r}")
    return points


def draft(client, points: list[str]) -> str:
    bullets = "\n".join(f"- {p}" for p in points)
    return step(client, f"Write one short paragraph covering these points in order:\n{bullets}")


def title(client, paragraph: str) -> str:
    return step(client, f"Suggest one title (max 6 words) for:\n{paragraph}").strip('"')


def main() -> dict[str, object]:
    client = get_client(MOCK_RULES)
    points = outline(client, TOPIC)
    paragraph = draft(client, points)
    headline = title(client, paragraph)
    print(f"outline: {points}\n\n# {headline}\n\n{paragraph}")
    return {"outline": points, "draft": paragraph, "title": headline}


if __name__ == "__main__":
    main()
