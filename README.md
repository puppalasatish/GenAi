# GenAi Samples

A small cookbook of prompt-engineering and LLM patterns I keep coming back to.
Each sample is one short Python file (under 120 lines) that shows one idea and
runs **offline** with a tiny deterministic mock model, so you can read the
code, run it and change it without an API key. Point it at OpenAI, Azure OpenAI
or a local Ollama model when you want real answers.

No frameworks and no SDKs: just the Python standard library, so the pattern is
what you see, not hidden behind a library.

## Patterns

| # | Pattern | When to use | Sample | Run |
|---|---------|-------------|--------|-----|
| 01 | Zero-shot vs few-shot | Output format matters; show 2-4 examples instead of describing it | [01_zero_vs_few_shot.py](samples/01_zero_vs_few_shot.py) | `python samples/01_zero_vs_few_shot.py` |
| 02 | Role / system prompts | Set tone, audience and house rules once | [02_system_roles.py](samples/02_system_roles.py) | `python samples/02_system_roles.py` |
| 03 | Chain-of-thought vs answer-only | Multi-step reasoning, maths, logic | [03_chain_of_thought.py](samples/03_chain_of_thought.py) | `python samples/03_chain_of_thought.py` |
| 04 | Self-consistency voting | Answers that can be checked by majority; cheap confidence score | [04_self_consistency.py](samples/04_self_consistency.py) | `python samples/04_self_consistency.py` |
| 05 | Structured JSON + validation & repair | Model output feeds code or an API | [05_structured_json.py](samples/05_structured_json.py) | `python samples/05_structured_json.py` |
| 06 | Templating with injection guards | Any prompt that contains user text | [06_templating_injection_guard.py](samples/06_templating_injection_guard.py) | `python samples/06_templating_injection_guard.py` |
| 07 | Delimiters & context isolation | RAG / pasted documents you do not control | [07_delimiters_context.py](samples/07_delimiters_context.py) | `python samples/07_delimiters_context.py` |
| 08 | ReAct tool loop | The model needs facts or exact maths it should not guess | [08_react_tool_loop.py](samples/08_react_tool_loop.py) | `python samples/08_react_tool_loop.py` |
| 09 | Routing / classification | Different requests need different prompts or models | [09_routing.py](samples/09_routing.py) | `python samples/09_routing.py` |
| 10 | Map-reduce summarisation | Text longer than the context window or your budget | [10_map_reduce_summary.py](samples/10_map_reduce_summary.py) | `python samples/10_map_reduce_summary.py` |
| 11 | Extraction with a schema | Pull typed fields out of free text | [11_schema_extraction.py](samples/11_schema_extraction.py) | `python samples/11_schema_extraction.py` |
| 12 | Prompt chaining | A big task that splits into checkable steps | [12_prompt_chaining.py](samples/12_prompt_chaining.py) | `python samples/12_prompt_chaining.py` |
| 13 | Critique and revise | Quality against a clear rubric matters more than latency | [13_critique_revise.py](samples/13_critique_revise.py) | `python samples/13_critique_revise.py` |
| 14 | Guardrails: PII redaction | Personal data must not leave your machine | [14_pii_guardrails.py](samples/14_pii_guardrails.py) | `python samples/14_pii_guardrails.py` |
| 15 | Token counting & cost | Before shipping; to trim context to a budget | [15_token_cost.py](samples/15_token_cost.py) | `python samples/15_token_cost.py` |
| 16 | Streaming output | Chat UIs, long answers, early stop | [16_streaming.py](samples/16_streaming.py) | `python samples/16_streaming.py` |
| 17 | Embeddings similarity | Search / retrieval; picking context for a prompt | [17_embeddings_similarity.py](samples/17_embeddings_similarity.py) | `python samples/17_embeddings_similarity.py` |

All samples share [`samples/_client.py`](samples/_client.py): a ~120-line client
with a rule-based `MockClient` and an `HTTPClient` for OpenAI-compatible APIs.

## Quickstart

Python 3.10 or newer. Nothing to install for the samples themselves.

```bash
git clone https://github.com/puppalasatish/GenAi.git
cd GenAi
python samples/05_structured_json.py
```

Run the tests and linter (every sample runs offline, in well under a second):

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
ruff check . && ruff format --check .
```

### Use a real model

Set environment variables (or put them in a git-ignored `.env` file in the repo
root; real environment variables win). Never commit keys.

| Provider | Variables |
|----------|-----------|
| Offline mock (default) | `LLM_PROVIDER=mock` |
| OpenAI or compatible | `LLM_PROVIDER=openai`, `OPENAI_API_KEY`, optional `OPENAI_MODEL` (default `gpt-4o-mini`), `OPENAI_BASE_URL` |
| Azure OpenAI | `LLM_PROVIDER=azure`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT`, optional `AZURE_OPENAI_API_VERSION` (default `2024-06-01`) |
| Ollama (local) | `LLM_PROVIDER=ollama`, optional `OLLAMA_MODEL` (default `llama3.2`), `OLLAMA_BASE_URL` |

```powershell
$env:LLM_PROVIDER = "ollama"; python samples/09_routing.py
```

Real models will not answer exactly like the mock. That is the point of the
parsing, validation and fallback code in each sample.

## Prompt checklist

The questions I go through before a prompt goes anywhere near production:

1. **Task** - Is the instruction one clear sentence? Is the audience stated?
2. **Role** - Do the rules live in the system message, and the data in the user message?
3. **Examples** - Would 2-4 examples replace a paragraph of description?
4. **Format** - Is the output format exact (JSON keys, allowed values, a fixed `Answer:` line)?
5. **Validation** - Does code check the output, and is there a repair or fallback path?
6. **Untrusted input** - Is user text and retrieved content inside delimiters, length-limited and treated as data?
7. **Grounding** - Must the model cite sources, and is "I don't know" an allowed answer?
8. **Privacy** - Is PII redacted before it is sent?
9. **Reasoning** - For multi-step problems, is brief reasoning requested, and is the final answer still parseable?
10. **Budget** - Do I know the tokens and cost per call, and what happens when context is too long?
11. **Determinism** - Is temperature low for extraction and classification, higher only for creative or voting tasks?
12. **Tests** - Is there a small set of inputs with expected outputs that I rerun after every prompt change?

## Layout

```
samples/      one pattern per file + _client.py (mock and HTTP client)
tests/        runs every sample offline and checks the key behaviour
.github/      CI: ruff + pytest on Python 3.10 and 3.13
```

## More

- Larger, end-to-end projects: [GenAI_Applied](https://github.com/puppalasatish/GenAI_Applied)
- Notes and reading list: [softbooktech.com/library](https://www.softbooktech.com/library/)

These are small learning samples, not a framework. If something is unclear or
wrong, issues and suggestions are welcome.

## License

[MIT](LICENSE) - Copyright (c) 2026 Satish Puppala
