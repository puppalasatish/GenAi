"""ReAct-style tool loop.

The model alternates Thought -> Action -> Observation until it gives a Final
Answer. Our code parses the Action line, runs a whitelisted tool and appends
the result. A step limit stops runaway loops.
Run: python samples/08_react_tool_loop.py
"""

from __future__ import annotations

import ast
import operator
import re

from _client import Message, get_client

FACTS = {"eiffel tower height": "330 metres", "burj khalifa height": "828 metres"}

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
}


def calculator(expression: str) -> str:
    """Safe arithmetic: only numbers and + - * /, no eval()."""

    def walk(node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](walk(node.operand))
        raise ValueError(f"unsupported expression: {expression!r}")

    return f"{walk(ast.parse(expression, mode='eval').body):g}"


def lookup(key: str) -> str:
    return FACTS.get(key.strip().lower(), "not found")


TOOLS = {"calculator": calculator, "lookup": lookup}

SYSTEM = (
    "Solve the question step by step. Tools: lookup[key] returns a fact, "
    "calculator[expression] does arithmetic. Each turn write either\n"
    "Thought: ...\nAction: tool[input]\nor\nFinal Answer: ...\n"
    "Wait for the Observation after each Action."
)

_SCRIPT = [
    "Thought: I need both heights.\nAction: lookup[Burj Khalifa height]",
    "Thought: Now the Eiffel Tower.\nAction: lookup[Eiffel Tower height]",
    "Thought: Divide the two.\nAction: calculator[828 / 330]",
    "Final Answer: The Burj Khalifa is about 2.5 times as tall as the Eiffel Tower.",
]


def _mock(messages: list[Message]) -> str:
    steps = sum("Observation:" in m["content"] for m in messages)
    return _SCRIPT[min(steps, len(_SCRIPT) - 1)]


MOCK_RULES = [(r"Tools: lookup", _mock)]


def run_action(reply: str) -> str:
    match = re.search(r"Action:\s*(\w+)\[(.*?)\]", reply)
    if not match:
        return "error: no Action found, use tool[input] or Final Answer"
    name, arg = match.groups()
    if name not in TOOLS:
        return f"error: unknown tool {name!r}"
    try:
        return TOOLS[name](arg)
    except (ValueError, SyntaxError, ZeroDivisionError) as exc:
        return f"error: {exc}"


def main(max_steps: int = 6) -> str | None:
    client = get_client(MOCK_RULES)
    question = "How many times taller is the Burj Khalifa than the Eiffel Tower?"
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    for step in range(1, max_steps + 1):
        reply = client.chat(messages)
        print(f"--- step {step}\n{reply}")
        if "Final Answer:" in reply:
            return reply.split("Final Answer:", 1)[1].strip()
        observation = run_action(reply)
        print(f"Observation: {observation}")
        messages += [
            {"role": "assistant", "content": reply},
            {"role": "user", "content": f"Observation: {observation}"},
        ]
    print("stopped: step limit reached")
    return None


if __name__ == "__main__":
    main()
