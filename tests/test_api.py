from datetime import UTC, datetime

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import api
from models import Message


def make_message(msg_id: int, channel_id: int = 1, day: int = 1, attachments: int = 0) -> Message:
    return Message(
        id=msg_id,
        channel_id=channel_id,
        author_id=100,
        author_name="test_user",
        content="hello",
        created_at=datetime(2026, 11, day, tzinfo=UTC),
        attachment_count=attachments,
        embed_count=0,
    )


@pytest.fixture
def client(tmp_path, monkeypatch):
    path = tmp_path / "messages.parquet"
    messages = [
        make_message(1, channel_id=1, day=1),
        make_message(2, channel_id=2, day=2, attachments=1),
        make_message(3, channel_id=1, day=3),
    ]
    pd.DataFrame([m.model_dump() for m in messages]).to_parquet(path)
    monkeypatch.setattr(api, "DATA_PATH", path)  # point the API at the fake file
    return TestClient(api.app)


def ids(response) -> list[str]:
    return [m["id"] for m in response.json()]


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_newest_first_with_string_ids(client):
    assert ids(client.get("/messages")) == ["3", "2", "1"]


def test_filter_by_channel(client):
    assert ids(client.get("/messages", params={"channel_id": 1})) == ["3", "1"]


def test_filter_has_attachments(client):
    assert ids(client.get("/messages", params={"has_attachments": "true"})) == ["2"]


def test_since_without_timezone_is_treated_as_utc(client):
    assert ids(client.get("/messages", params={"since": "2026-11-02"})) == ["3", "2"]


def test_limit_above_max_is_rejected(client):
    assert client.get("/messages", params={"limit": 1000}).status_code == 422


def test_no_data_file_returns_empty_list(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DATA_PATH", tmp_path / "missing.parquet")
    assert TestClient(api.app).get("/messages").json() == []
