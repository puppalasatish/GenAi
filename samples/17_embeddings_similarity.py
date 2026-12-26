"""Embeddings similarity with pure Python.

A toy "hashed" embedder: hash each word and word-pair into a fixed-size
vector (the hashing trick), normalise it, and compare with cosine similarity.
It only captures word overlap, not meaning, but the search code is the same
one you would use with real embeddings from a model.
Run: python samples/17_embeddings_similarity.py
"""

from __future__ import annotations

import hashlib
import math
import re

from _client import chat_messages, get_client

DIM = 256

FAQ = [
    "How do I reset my password? Use the 'Forgot password' link on the login page.",
    "Can I change my billing date? Yes, under Settings > Billing you can pick a new date.",
    "How do I export my data? Go to Settings > Privacy and click Export data.",
    "Is there a mobile app? Yes, for Android and iOS, search for our name in the store.",
    "How do I delete my account? Contact support; deletion is done within 7 days.",
]

MOCK_RULES = [(r"password", "Click 'Forgot password' on the login page to reset it.")]


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return words + [f"{a}_{b}" for a, b in zip(words, words[1:], strict=False)]


def embed(text: str, dim: int = DIM) -> list[float]:
    vector = [0.0] * dim
    for token in tokens(text):
        digest = hashlib.md5(token.encode("utf-8")).digest()  # noqa: S324 - not for security
        index = int.from_bytes(digest[:4], "little") % dim
        vector[index] += 1.0 if digest[4] % 2 == 0 else -1.0
    norm = math.sqrt(sum(v * v for v in vector)) or 1.0
    return [v / norm for v in vector]


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def search(query: str, docs: list[str], k: int = 2) -> list[tuple[float, str]]:
    q = embed(query)
    scored = [(cosine(q, embed(doc)), doc) for doc in docs]
    return sorted(scored, reverse=True)[:k]


def main() -> str:
    query = "I forgot my password, how can I reset it?"
    hits = search(query, FAQ)
    for score, doc in hits:
        print(f"{score:.3f}  {doc}")
    context = "\n".join(doc for _, doc in hits)
    system = "Answer the question using only the FAQ entries given."
    answer = get_client(MOCK_RULES).chat(
        chat_messages(system, f"FAQ:\n{context}\n\nQuestion: {query}")
    )
    print(f"answer: {answer}")
    return hits[0][1]


if __name__ == "__main__":
    main()
