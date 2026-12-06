import pandas as pd

from pipeline import get_cursors


def test_cursor_is_max_id_per_channel(tmp_path):
    path = tmp_path / "messages.parquet"
    pd.DataFrame({"channel_id": [1, 1, 2], "id": [10, 30, 20]}).to_parquet(path)

    assert get_cursors(path) == {1: 30, 2: 20}


def test_no_file_means_no_cursors(tmp_path):
    assert get_cursors(tmp_path / "missing.parquet") == {}
