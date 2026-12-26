"""Streaming output.

Print tokens as they arrive so users see progress immediately. Measure time
to first token, keep the full text for logging, and stop early on a stop
marker instead of paying for output you will throw away.
Run: python samples/16_streaming.py
"""

from __future__ import annotations

import sys
import time

from _client import get_client

PROMPT = "List three tips for writing clear commit messages, then write END."

MOCK_RULES = [
    (
        r"commit messages",
        "1. Use the imperative mood: 'Add login check'. "
        "2. Keep the subject under 50 characters. "
        "3. Explain why, not only what, in the body. END "
        "(anything after the marker is ignored)",
    ),
]


def stream_until(chunks, stop: str = "END", out=sys.stdout) -> tuple[str, float | None]:
    start = time.perf_counter()
    first_token_at = None
    text = ""
    for chunk in chunks:
        if first_token_at is None:
            first_token_at = time.perf_counter() - start
        text += chunk
        if stop in text:
            text = text.split(stop, 1)[0]
            out.write(chunk.split(stop, 1)[0])
            break
        out.write(chunk)
        out.flush()
    out.write("\n")
    return text.strip(), first_token_at


def main() -> str:
    client = get_client(MOCK_RULES)
    chunks = client.stream([{"role": "user", "content": PROMPT}])
    text, ttft = stream_until(chunks)
    ttft_ms = f"{ttft * 1000:.1f} ms" if ttft is not None else "n/a"
    print(f"--- {len(text)} chars, time to first token {ttft_ms}")
    return text


if __name__ == "__main__":
    main()
