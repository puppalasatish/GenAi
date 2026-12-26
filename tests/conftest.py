from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"
sys.path.insert(0, str(SAMPLES_DIR))


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """Force the deterministic mock client, even if a local .env says otherwise."""
    monkeypatch.setenv("LLM_PROVIDER", "mock")


def load_sample(stem: str):
    path = SAMPLES_DIR / f"{stem}.py"
    spec = importlib.util.spec_from_file_location(f"sample_{stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def sample():
    return load_sample
