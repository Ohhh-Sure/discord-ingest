from datetime import UTC, datetime

import pandas as pd
from google.cloud import bigquery, storage

from models import Message

PROJECT = "project-a38ed0bd-a052-4fa5-a50"
TABLE = f"{PROJECT}.discord.messages"
BUCKET = "discord-ingest-raw-a38ed0bd"


def get_cursors(bq: bigquery.Client) -> dict[int, int]:
    """Newest saved message ID per channel, read from BigQuery."""
    query = f"SELECT channel_id, MAX(id) AS newest FROM `{TABLE}` GROUP BY channel_id"
    rows = bq.query(query).result()
    return {row.channel_id: row.newest for row in rows}


def save(records: list[Message], gcs: storage.Client, bq: bigquery.Client) -> None:
    """Copy one channel's new messages to the bucket, then load that file into BigQuery."""
    df = pd.DataFrame([r.model_dump() for r in records])
    now = datetime.now(UTC)
    path = f"raw/{now:%Y-%m-%d}/{records[0].channel_id}_{now:%H%M%S}.parquet"

    # 1. Copy the file to the bucket
    gcs.bucket(BUCKET).blob(path).upload_from_string(df.to_parquet(index=False))

    # 2. Load that file into the table
    config = bigquery.LoadJobConfig(source_format="PARQUET", write_disposition="WRITE_APPEND")
    bq.load_table_from_uri(f"gs://{BUCKET}/{path}", TABLE, job_config=config).result()
