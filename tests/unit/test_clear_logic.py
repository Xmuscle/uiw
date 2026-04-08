from __future__ import annotations

from pathlib import Path

import pytest

from uiw.core.errors import ValidationError
from uiw.services.clear_service import load_last_apply_log


def test_load_last_apply_log_reads_latest_pointer(tmp_path: Path) -> None:
    logs_root = tmp_path / "logs"
    logs_root.mkdir()
    latest = logs_root / "last-apply.json"
    payload = '{"id": "apply-1", "linked_directories": ["src"]}'
    latest.write_text(payload, encoding="utf-8")

    result = load_last_apply_log(logs_root)

    assert result["id"] == "apply-1"


def test_load_last_apply_log_raises_when_missing(tmp_path: Path) -> None:
    logs_root = tmp_path / "logs"
    logs_root.mkdir()

    with pytest.raises(ValidationError):
        load_last_apply_log(logs_root)
