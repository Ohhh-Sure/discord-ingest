import httpx
import pytest
import respx

import pipeline
from pipeline import fetch_messages

DISCORD = {"host": "discord.com", "path": "/api/v10/channels/123/messages"}


@respx.mock
def test_returns_messages_on_success():
    respx.get(**DISCORD).mock(return_value=httpx.Response(200, json=[{"id": "1"}]))

    assert fetch_messages("123") == [{"id": "1"}]


@respx.mock
def test_waits_and_retries_after_429(monkeypatch):
    waits = []
    monkeypatch.setattr(pipeline.time, "sleep", waits.append)  # record instead of really sleeping
    route = respx.get(**DISCORD).mock(
        side_effect=[
            httpx.Response(429, json={"retry_after": 0.5}),  # 1st call: rate limited
            httpx.Response(200, json=[{"id": "1"}]),  # 2nd call: success
        ]
    )

    assert fetch_messages("123") == [{"id": "1"}]
    assert route.call_count == 2
    assert waits == [0.5]  # waited exactly what Discord asked


@respx.mock
def test_gives_up_after_max_retries(monkeypatch):
    monkeypatch.setattr(pipeline.time, "sleep", lambda s: None)
    respx.get(**DISCORD).mock(return_value=httpx.Response(429, json={"retry_after": 0.1}))

    with pytest.raises(RuntimeError):
        fetch_messages("123")


@respx.mock
def test_does_not_retry_on_403():
    route = respx.get(**DISCORD).mock(return_value=httpx.Response(403))

    with pytest.raises(httpx.HTTPStatusError):
        fetch_messages("123")
    assert route.call_count == 1  # failed immediately, no pointless retries
