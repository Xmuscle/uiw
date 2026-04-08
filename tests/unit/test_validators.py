from pathlib import Path

import pytest

from uiw.core.errors import ValidationError
from uiw.core.validators import require_existing_path, validate_init_paths, validate_workspace_name


def test_validate_workspace_name_accepts_valid_name() -> None:
    assert validate_workspace_name("feature-a") == "feature-a"


@pytest.mark.parametrize("name", ["", "bad name", "bad/name", "中文"])
def test_validate_workspace_name_rejects_invalid_names(name: str) -> None:
    with pytest.raises(ValidationError):
        validate_workspace_name(name)


def test_validate_init_paths_requires_distinct_locations(tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        validate_init_paths(str(tmp_path), str(tmp_path), str(tmp_path / "worktrees"))


def test_require_existing_path_rejects_missing_path(tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        require_existing_path(tmp_path / "missing", "svn-main")
