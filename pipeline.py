import os
import httpx
import pandas as pd
import time


from pathlib import Path
from dotenv import load_dotenv
from models import Message, to_record

load_dotenv()

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = os.environ["CHANNEL_IDS"].split(",")[0]
DATA_DIR = Path("data")


# NEW: find where we left off
def get_cursor(path: Path) -> int | None:
    """Newest message ID already saved, or None on the very first run."""
    if not path.exists():
        return None
    ids = pd.read_parquet(path, columns=["id"])["id"]  # reads only one column
    return int(ids.max())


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

def fetch_new_messages(channel_id: str, after: int | None, page_size: int = 100) -> list[dict]:
    """Every message newer than `after`, oldest first, across as many pages as needed."""
    collected: list[dict] = []
    cursor = after
    while True:
        page = fetch_messages(channel_id, after=cursor, limit=page_size)
        if not page:
            break
        page.sort(key=lambda m: int(m["id"]))  # oldest first, whatever order Discord used
        collected.extend(page)
        cursor = int(page[-1]["id"])            # newest ID in this page
        print(f"  page of {len(page)}, cursor -> {cursor}")
        if len(page) < page_size:               # a short page means nothing more to get
            break
    return collected

# CHANGED: appends to the existing file instead of overwriting it
def save_parquet(records: list[Message], path: Path) -> None:
    new_df = pd.DataFrame([r.model_dump() for r in records])
    if path.exists():
        df = pd.concat([pd.read_parquet(path), new_df], ignore_index=True)
    else:
        df = new_df
    df = df.drop_duplicates(subset="id").sort_values("id")
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)


if __name__ == "__main__":
    out = DATA_DIR / "messages.parquet"
    cursor = get_cursor(out)
    print(f"Cursor: {cursor}")

    raw = fetch_new_messages(CHANNEL_ID, after=cursor)
    records = [to_record(m) for m in raw]

    if not records:
        print("No new messages.")
    else:
        save_parquet(records, out)
        print(f"Saved {len(records)} new messages to {out}")