"""Extraction with a schema.

Describe each field (type, required, hint) once in code, render it into the
prompt, then coerce and check the reply against the same schema. Missing
values must come back as null, never invented.
Run: python samples/11_schema_extraction.py
"""

from __future__ import annotations

import json
from datetime import date

from _client import get_client

SCHEMA = {
    "invoice_number": (str, True, "as printed, e.g. INV-0042"),
    "vendor": (str, True, "company that sent the invoice"),
    "total": (float, True, "grand total as a number, no currency sign"),
    "currency": (str, True, "ISO code such as INR, USD, EUR"),
    "due_date": (date, False, "YYYY-MM-DD, null if not stated"),
}

TEXTS = [
    "Invoice INV-0042 from Acme Tools Pvt Ltd. Amount payable: Rs 12,450.50. Due 2026-02-01.",
    "Hello, attaching bill #B-77 from Blue Cart for USD 89.",
]

MOCK_RULES = [
    (
        r"INV-0042 from",
        '{"invoice_number": "INV-0042", "vendor": "Acme Tools Pvt Ltd", '
        '"total": "12,450.50", "currency": "INR", "due_date": "2026-02-01"}',
    ),
    (
        r"B-77",
        '{"invoice_number": "B-77", "vendor": "Blue Cart", "total": 89, '
        '"currency": "USD", "due_date": null}',
    ),
]


def schema_prompt(text: str) -> str:
    fields = "\n".join(
        f'- "{name}": {typ.__name__}{"" if required else " or null"} - {hint}'
        for name, (typ, required, hint) in SCHEMA.items()
    )
    return (
        "Extract these fields from the text. Respond with one JSON object only. "
        f"Use null when a value is not present; do not guess.\n{fields}\n\nText: {text}"
    )


def coerce(raw: dict) -> tuple[dict, list[str]]:
    record, problems = {}, []
    for name, (typ, required, _) in SCHEMA.items():
        value = raw.get(name)
        if value is None:
            record[name] = None
            if required:
                problems.append(f"{name}: missing")
            continue
        try:
            if typ is float:
                value = float(str(value).replace(",", ""))
            elif typ is date:
                value = date.fromisoformat(str(value))
            else:
                value = str(value).strip()
        except ValueError:
            problems.append(f"{name}: cannot read {value!r} as {typ.__name__}")
            value = None
        record[name] = value
    return record, problems


def main() -> list[dict]:
    client = get_client(MOCK_RULES)
    records = []
    for text in TEXTS:
        raw = json.loads(client.chat([{"role": "user", "content": schema_prompt(text)}]))
        record, problems = coerce(raw)
        records.append(record)
        print(f"{text[:40]}...\n  {record}\n  problems: {problems or 'none'}")
    return records


if __name__ == "__main__":
    main()
