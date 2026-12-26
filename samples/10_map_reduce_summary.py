"""Summarisation with map-reduce.

Text longer than the context window (or than you want to pay for) is split
into chunks. Map: summarise each chunk on its own. Reduce: merge the partial
summaries into one. Chunks are independent, so the map step can run in parallel.
Run: python samples/10_map_reduce_summary.py
"""

from __future__ import annotations

import re

from _client import Message, get_client

DOCUMENT = """\
Our team moved the nightly reports from a single large server to a queue of small workers.
The old server often ran out of memory on month-end, and reports arrived late.

The new design puts one message per report on a queue. Each worker picks a message,
builds the report and stores it in object storage. Failed messages are retried three times.

After two months, the average finish time dropped from 4 hours to 50 minutes.
Month-end no longer needs a manual restart, and cost went down by about 30 percent.

Open issues: two reports still depend on a shared temp folder, and the dashboard
does not show retry counts yet. Both are planned for next quarter.
"""

MAP_PROMPT = "Summarise this part of a document in one sentence:\n---\n{chunk}\n---"
REDUCE_PROMPT = (
    "Combine these partial summaries into 3 bullet points starting with '- '. "
    "Keep numbers exact.\n{summaries}"
)


def _mock_map(messages: list[Message]) -> str:
    chunk = messages[-1]["content"].split("---")[1]
    first_sentence = re.split(r"(?<=[.!?])\s", chunk.strip())[0]
    return " ".join(first_sentence.split())


MOCK_REDUCE = (
    "- Nightly reports moved from one large server to a queue of small workers.\n"
    "- Average finish time dropped from 4 hours to 50 minutes.\n"
    "- Still open: a shared temp folder and retry counts on the dashboard."
)

MOCK_RULES = [
    (r"Combine these partial summaries", MOCK_REDUCE),
    (r"Summarise this part", _mock_map),
]


def chunk_text(text: str, max_words: int = 40) -> list[str]:
    """Pack whole paragraphs into chunks of at most ~max_words words."""
    chunks, current = [], []
    for para in [p for p in text.split("\n\n") if p.strip()]:
        if current and len(" ".join(current + [para]).split()) > max_words:
            chunks.append("\n\n".join(current))
            current = []
        current.append(para.strip())
    if current:
        chunks.append("\n\n".join(current))
    return chunks


def summarise(client, text: str, max_words: int = 40) -> str:
    chunks = chunk_text(text, max_words)
    partials = [
        client.chat([{"role": "user", "content": MAP_PROMPT.format(chunk=c)}]) for c in chunks
    ]
    print(f"map: {len(chunks)} chunks")
    for p in partials:
        print(f"  * {p}")
    joined = "\n".join(f"* {p}" for p in partials)
    return client.chat([{"role": "user", "content": REDUCE_PROMPT.format(summaries=joined)}])


def main() -> str:
    summary = summarise(get_client(MOCK_RULES), DOCUMENT)
    print(f"reduce:\n{summary}")
    return summary


if __name__ == "__main__":
    main()
