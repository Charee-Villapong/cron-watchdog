"""レビューで見つかった不具合の回帰テスト。テストデータはすべて架空。"""

from __future__ import annotations

import pytest

from watchdog.masking import mask_sensitive
from watchdog.notify import read_notify_flag


@pytest.mark.parametrize("content", [b"true", b"[]", b"null", b'"on"', b"\xff\xfe"])
def test_unusable_notify_flag_means_shadow(tmp_path, content):
    path = tmp_path / "notify-flag.json"
    path.write_bytes(content)

    assert read_notify_flag(path) is False


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        ("access_token=abc123 rest", "abc123"),
        ("DB_PASSWORD=hunter2 rest", "hunter2"),
        ('{"Authorization": "Basic abc123"}', "abc123"),
        ('{"api_key": "abc123"}', "abc123"),
        ("postgres://user:pass1@db.example/x", "pass1"),
    ],
)
def test_mask_covers_prefixed_json_and_url_secrets(text, secret):
    result = mask_sensitive(text)

    assert secret not in result
    assert "[masked]" in result
