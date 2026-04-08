from pathlib import Path

import pytest

from uiw.core.errors import ValidationError
from uiw.core.paths import ensure_distinct_paths, ensure_within_root, normalize_path


def test_normalize_path_returns_absolute_path(tmp_path: Path) -> None:
    result = normalize_path(tmp_path / "demo")
    assert result.is_absolute()


def test_ensure_distinct_paths_rejects_same_location(tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        ensure_distinct_paths(tmp_path, tmp_path)


def test_ensure_within_root_rejects_outside_target(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()

    with pytest.raises(ValidationError):
        ensure_within_root(root, outside)
