"""Role / system prompts.

The system message sets who the model is, who it talks to and the house rules.
Same user question, three system prompts, three very different answers.
Run: python samples/02_system_roles.py
"""

from __future__ import annotations

from _client import chat_messages, get_client

QUESTION = "What is a database index?"

SYSTEM_PROMPTS = {
    "senior_engineer": (
        "You are a senior backend engineer. Answer in at most two sentences. Mention one trade-off."
    ),
    "teacher": (
        "You are a patient teacher talking to a 12-year-old. Use one everyday analogy. No jargon."
    ),
    "reviewer": (
        "You are a code reviewer. Answer only as 3 short bullet points starting with '- '."
    ),
}

MOCK_RULES = [
    (
        r"senior backend engineer",
        "An index is a sorted lookup structure (usually a B-tree) that lets the database "
        "find rows without scanning the table. Trade-off: faster reads, slower writes.",
    ),
    (
        r"12-year-old",
        "Think of the index at the back of a book: instead of reading every page to find "
        "'volcano', you look it up and jump straight to page 42.",
    ),
    (
        r"code reviewer",
        "- Speeds up WHERE and JOIN lookups\n- Costs extra disk and slower inserts\n"
        "- Index columns you filter on, not every column",
    ),
]


def main() -> dict[str, str]:
    client = get_client(MOCK_RULES)
    answers = {}
    for role, system in SYSTEM_PROMPTS.items():
        answers[role] = client.chat(chat_messages(system, QUESTION))
        print(f"\n== {role}\n{answers[role]}")
    return answers


if __name__ == "__main__":
    main()
