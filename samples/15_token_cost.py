"""Token counting and cost estimate.

Know roughly what a call costs before you make it, and trim context to a
budget. Uses `tiktoken` when installed, else a simple ~4-characters-per-token
rule, which is close enough for English text and budgeting.
Run: python samples/15_token_cost.py
"""

from __future__ import annotations

import math

# Example prices in USD per 1M tokens (input, output). They change often:
# check your provider's pricing page before relying on these numbers.
PRICES = {
    "small-model": (0.15, 0.60),
    "large-model": (2.50, 10.00),
    "local-model": (0.0, 0.0),
}


def count_tokens(text: str) -> int:
    try:
        import tiktoken

        return len(tiktoken.get_encoding("cl100k_base").encode(text))
    except Exception:  # noqa: BLE001 - not installed or no cached encoding offline
        return math.ceil(len(text) / 4)


def estimate_cost(prompt: str, expected_output_tokens: int, model: str) -> float:
    price_in, price_out = PRICES[model]
    return (count_tokens(prompt) * price_in + expected_output_tokens * price_out) / 1_000_000


def fit_to_budget(chunks: list[str], budget_tokens: int) -> list[str]:
    """Keep chunks in order (most relevant first) until the budget is used up."""
    kept, used = [], 0
    for chunk in chunks:
        cost = count_tokens(chunk)
        if used + cost > budget_tokens:
            break
        kept.append(chunk)
        used += cost
    return kept


def main() -> dict[str, float]:
    system = "You are a helpful assistant that answers from the given notes only."
    notes = [
        f"Note {i}: " + "The deployment checklist says to run migrations first. " * 6
        for i in range(1, 11)
    ]
    question = "What should run first during a deployment?"

    kept = fit_to_budget(notes, budget_tokens=300)
    prompt = "\n".join([system, *kept, question])
    tokens = count_tokens(prompt)
    print(f"notes kept: {len(kept)}/{len(notes)}  prompt tokens: ~{tokens}")

    costs = {}
    for model in PRICES:
        one_call = estimate_cost(prompt, expected_output_tokens=150, model=model)
        costs[model] = one_call
        monthly = one_call * 10_000 * 30
        print(f"{model:<12} 1 call ${one_call:.6f}   10k calls/day for 30 days ${monthly:,.2f}")
    return costs


if __name__ == "__main__":
    main()
