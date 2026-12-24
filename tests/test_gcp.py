from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import gcp
from models import Message


def test_get_cursors_returns_newest_id_per_channel():
    bq = MagicMock()
    bq.query.return_value.result.return_value = [
        SimpleNamespace(channel_id=1, newest=30),
        SimpleNamespace(channel_id=2, newest=20),
    ]

    assert gcp.get_cursors(bq) == {1: 30, 2: 20}


def test_save_appends_the_uploaded_file_to_the_table():
    bq, gcs = MagicMock(), MagicMock()
    message = Message(
        id=10,
        channel_id=1,
        author_id=100,
        author_name="test_user",
        content="hello",
        created_at=datetime(2026, 11, 1, tzinfo=UTC),
        attachment_count=0,
        embed_count=0,
    )

    gcp.save([message], gcs, bq)

    uploaded_path = gcs.bucket.return_value.blob.call_args.args[0]
    load = bq.load_table_from_uri.call_args
    assert load.args == (f"gs://{gcp.BUCKET}/{uploaded_path}", gcp.TABLE)
    assert load.kwargs["job_config"].write_disposition == "WRITE_APPEND"
