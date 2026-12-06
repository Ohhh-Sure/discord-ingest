from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, Query

DATA_PATH = Path("data/messages.parquet")
ID_COLUMNS = ["id", "channel_id", "author_id"]

app = FastAPI(title="Discord Ingest API")


def load_messages() -> pd.DataFrame:
    if not DATA_PATH.exists():
        return pd.DataFrame()
    return pd.read_parquet(DATA_PATH)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/messages")
def get_messages(
    channel_id: int | None = None,
    author_id: int | None = None,
    since: datetime | None = None,
    has_attachments: bool | None = None,
    limit: int = Query(50, ge=1, le=500),
):
    df = load_messages()
    if df.empty:
        return []

    if channel_id is not None:
        df = df[df["channel_id"] == channel_id]
    if author_id is not None:
        df = df[df["author_id"] == author_id]
    if since is not None:
        if since.tzinfo is None:
            since = since.replace(tzinfo=UTC)  # treat a bare date/time as UTC
        df = df[df["created_at"] >= since]
    if has_attachments is not None:
        df = df[(df["attachment_count"] > 0) == has_attachments]

    df = df.sort_values("id", ascending=False).head(limit)  # newest first
    df[ID_COLUMNS] = df[ID_COLUMNS].astype(str)
    return df.to_dict(orient="records")
