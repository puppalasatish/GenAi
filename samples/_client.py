"""A tiny LLM client shared by every sample (standard library only).

`LLM_PROVIDER=mock` (the default) is a deterministic offline fake: no network,
no API key. Set it to `openai`, `azure` or `ollama` to use a real model.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from collections.abc import Callable, Iterator
from pathlib import Path

Message = dict[str, str]
Reply = str | Callable[[list[Message]], str]
Rule = tuple[str, Reply]
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def load_dotenv(path: Path = ENV_FILE) -> None:
    """Read KEY=VALUE lines from .env without overriding real env vars."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def chat_messages(system: str, user: str) -> list[Message]:
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


class MockClient:
    """Deterministic fake model driven by (regex, reply) rules.

    The first regex matching the conversation wins; a reply is a string or a
    function of the messages. `self.log` keeps every request for inspection.
    """

    name = "mock"

    def __init__(self, rules: list[Rule] | None = None) -> None:
        self.rules = list(rules or [])
        self.log: list[list[Message]] = []

    def chat(self, messages: list[Message], temperature: float = 0.0) -> str:
        self.log.append([dict(m) for m in messages])
        text = "\n".join(m["content"] for m in messages)
        for pattern, reply in self.rules:
            if re.search(pattern, text, re.IGNORECASE | re.DOTALL):
                return reply(messages) if callable(reply) else reply
        first_line = messages[-1]["content"].strip().splitlines()[0]
        return f"[mock] {first_line[:80]}"

    def stream(self, messages: list[Message], temperature: float = 0.0) -> Iterator[str]:
        yield from re.findall(r"\S+\s*", self.chat(messages, temperature))


class HTTPClient:
    """OpenAI-compatible chat completions over plain HTTP (OpenAI, Azure, Ollama)."""

    def __init__(self, provider: str) -> None:
        self.name = provider
        if provider == "openai":
            base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
            self.url = f"{base}/chat/completions"
            self.headers = {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}
            self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        elif provider == "azure":
            endpoint = os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/")
            self.model = os.environ["AZURE_OPENAI_DEPLOYMENT"]
            version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-06-01")
            self.url = (
                f"{endpoint}/openai/deployments/{self.model}/chat/completions?api-version={version}"
            )
            self.headers = {"api-key": os.environ["AZURE_OPENAI_API_KEY"]}
        elif provider == "ollama":
            base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
            self.url = f"{base}/v1/chat/completions"
            self.headers = {}
            self.model = os.getenv("OLLAMA_MODEL", "llama3.2")
        else:
            raise ValueError(f"Unknown LLM_PROVIDER: {provider!r}")

    def _post(self, payload: dict):
        body = json.dumps({"model": self.model, **payload}).encode("utf-8")
        headers = {"Content-Type": "application/json", **self.headers}
        request = urllib.request.Request(self.url, data=body, headers=headers)  # noqa: S310
        return urllib.request.urlopen(request, timeout=120)  # noqa: S310 - URL from config

    def chat(self, messages: list[Message], temperature: float = 0.0) -> str:
        with self._post({"messages": messages, "temperature": temperature}) as response:
            return json.load(response)["choices"][0]["message"]["content"] or ""

    def stream(self, messages: list[Message], temperature: float = 0.0) -> Iterator[str]:
        payload = {"messages": messages, "temperature": temperature, "stream": True}
        with self._post(payload) as response:
            for raw in response:
                line = raw.decode("utf-8").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                choices = json.loads(data).get("choices") or []
                delta = choices[0].get("delta", {}).get("content") if choices else None
                if delta:
                    yield delta


def get_client(rules: list[Rule] | None = None) -> MockClient | HTTPClient:
    """Return the configured client. `rules` only affect the offline mock."""
    load_dotenv()
    provider = os.getenv("LLM_PROVIDER", "mock").strip().lower()
    return MockClient(rules) if provider == "mock" else HTTPClient(provider)
