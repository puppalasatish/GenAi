from __future__ import annotations

import pytest

from _client import HTTPClient, MockClient, get_client


def test_default_is_offline_mock():
    assert isinstance(get_client(), MockClient)


def test_mock_rules_fallback_stream_and_log():
    client = MockClient([(r"hello", "hi there"), (r"echo", lambda m: m[-1]["content"].upper())])
    assert client.chat([{"role": "user", "content": "Hello!"}]) == "hi there"
    assert client.chat([{"role": "user", "content": "echo me"}]) == "ECHO ME"
    assert client.chat([{"role": "user", "content": "other"}]) == "[mock] other"
    assert "".join(client.stream([{"role": "user", "content": "hello"}])) == "hi there"
    assert len(client.log) == 4


def test_unknown_provider_is_rejected():
    with pytest.raises(ValueError):
        HTTPClient("nope")
