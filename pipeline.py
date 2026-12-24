import os
import time

import httpx
from dotenv import load_dotenv
from google.cloud import bigquery, storage

import gcp
from models import to_record

load_dotenv()

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_IDS = [int(c) for c in os.environ["CHANNEL_IDS"].split(",")]


MAX_RETRIES = 5


def fetch_messages(channel_id: str, after: int | None = None, limit: int = 100) -> list[dict]:
    params = {"limit": limit}
    if after is not None:
        params["after"] = after

    for attempt in range(1, MAX_RETRIES + 1):
        response = httpx.get(
            f"https://discord.com/api/v10/channels/{channel_id}/messages",
            headers={"Authorization": f"Bot {TOKEN}"},
            params=params,
        )

        if response.status_code == 429:
            wait = float(response.json().get("retry_after", 1))
            print(f"  rate limited, waiting {wait:.2f}s (attempt {attempt}/{MAX_RETRIES})")
            time.sleep(wait)
            continue

        response.raise_for_status()
        return response.json()

    raise RuntimeError(f"Still rate limited after {MAX_RETRIES} attempts")


def fetch_new_messages(channel_id: int, after: int | None, page_size: int = 100) -> list[dict]:
    """Every message newer than `after`, oldest first, across as many pages as needed."""
    collected: list[dict] = []
    cursor = after
    while True:
        page = fetch_messages(channel_id, after=cursor, limit=page_size)
        if not page:
            break
        page.sort(key=lambda m: int(m["id"]))  # oldest first, whatever order Discord used
        collected.extend(page)
        cursor = int(page[-1]["id"])  # newest ID in this page
        print(f"  page of {len(page)}, cursor -> {cursor}")
        if len(page) < page_size:  # a short page means nothing more to get
            break
    return collected


if __name__ == "__main__":
    bq = bigquery.Client(project=gcp.PROJECT, location="me-west1")
    gcs = storage.Client(project=gcp.PROJECT)
    cursors = gcp.get_cursors(bq)

    for channel_id in CHANNEL_IDS:
        cursor = cursors.get(channel_id)  # None if this channel is new
        print(f"Channel {channel_id}: cursor {cursor}")

        raw = fetch_new_messages(channel_id, after=cursor)
        records = [to_record(m) for m in raw]

        if records:
            gcp.save(records, gcs, bq)  # save after EACH channel
        print(f"  {len(records)} new")
