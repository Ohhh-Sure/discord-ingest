import json
import os

import httpx
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = os.environ["CHANNEL_IDS"].split(",")[1]  # start with dockside

response = httpx.get(
    f"https://discord.com/api/v10/channels/{CHANNEL_ID}/messages",
    headers={"Authorization": f"Bot {TOKEN}"},
    params={"limit": 10},
)
response.raise_for_status()  # crash loudly on 401/403/404 instead of continuing with garbage
messages = response.json()

# Save the raw response so you can study it
with open("sample_messages.json", "w", encoding="utf-8") as f:
    json.dump(messages, f, indent=2, ensure_ascii=False)

for m in messages:
    print(
        m["id"],
        m["author"]["username"],
        repr(m["content"][:40]),
        f"{len(m['attachments'])} attachments",
    )
