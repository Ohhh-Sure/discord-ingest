import json
from datetime import datetime

from pydantic import BaseModel


class Message(BaseModel):
    id: int
    channel_id: int
    author_id: int
    author_name: str
    content: str
    created_at: datetime
    attachment_count: int
    embed_count: int


def to_record(raw: dict) -> Message:
    """Flatten one raw Discord message into a clean Message."""
    return Message(
        id=raw["id"],
        channel_id=raw["channel_id"],
        author_id=raw["author"]["id"],
        author_name=raw["author"]["username"],
        content=raw.get("content", ""),
        created_at=raw["timestamp"],
        attachment_count=len(raw.get("attachments", [])),
        embed_count=len(raw.get("embeds", [])),
    )


if __name__ == "__main__":
    with open("sample_messages.json", encoding="utf-8") as f:
        raw_messages = json.load(f)

    for raw in raw_messages:
        msg = to_record(raw)
        print(msg.id, type(msg.id).__name__, msg.created_at, msg.attachment_count, msg.embed_count)
