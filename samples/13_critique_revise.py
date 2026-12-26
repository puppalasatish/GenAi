"""Critique and revise.

Generate a draft, have the model critique it against an explicit rubric, then
revise using the critique. Stop when the critic says NO_ISSUES or after a
fixed number of rounds. Works best when the rubric is concrete and checkable.
Run: python samples/13_critique_revise.py
"""

from __future__ import annotations

from _client import Message, get_client

TASK = "Write a 2-sentence release note for: added CSV export to the reports page."
RUBRIC = [
    "mentions where the feature is (reports page)",
    "says how to use it (which button)",
    "no marketing words like 'amazing' or 'revolutionary'",
    "at most 2 sentences",
]

DRAFTS = {
    0: "Amazing news! We added a revolutionary CSV export.",
    1: "You can now export reports as CSV. Open the Reports page and click Export > CSV.",
}


def _mock_critic(messages: list[Message]) -> str:
    text = messages[-1]["content"]
    if "Amazing" in text:
        return "- uses marketing words\n- does not say where or how to use it"
    return "NO_ISSUES"


def _mock_writer(messages: list[Message]) -> str:
    return DRAFTS[1 if "Critique:" in messages[-1]["content"] else 0]


MOCK_RULES = [(r"Review the text against", _mock_critic), (r"release note", _mock_writer)]


def critique(client, text: str) -> str:
    rubric = "\n".join(f"- {r}" for r in RUBRIC)
    prompt = (
        f"Review the text against this rubric:\n{rubric}\n"
        "List each problem as a '- ' bullet. If there are none, reply exactly NO_ISSUES.\n"
        f"Text: {text}"
    )
    return client.chat([{"role": "user", "content": prompt}]).strip()


def revise(client, text: str, notes: str) -> str:
    prompt = f"{TASK}\nPrevious version: {text}\nCritique:\n{notes}\nReturn only the new text."
    return client.chat([{"role": "user", "content": prompt}]).strip()


def main(max_rounds: int = 3) -> str:
    client = get_client(MOCK_RULES)
    text = client.chat([{"role": "user", "content": TASK}]).strip()
    print(f"draft 0: {text}")
    for round_no in range(1, max_rounds + 1):
        notes = critique(client, text)
        if notes == "NO_ISSUES":
            print(f"critic: no issues after {round_no - 1} revision(s)")
            break
        print(f"critic:\n{notes}")
        text = revise(client, text, notes)
        print(f"draft {round_no}: {text}")
    return text


if __name__ == "__main__":
    main()
