from __future__ import annotations

import re
from pathlib import Path

from .errors import ValidationError
from .paths import ensure_distinct_paths, normalize_path

_WORKSPACE_NAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]+$")


def validate_workspace_name(name: str) -> str:
    if not name:
        raise ValidationError("工作区名称不能为空")
    if not _WORKSPACE_NAME_PATTERN.fullmatch(name):
        raise ValidationError("工作区名称只能包含字母、数字、.、_、-")
    return name


def validate_init_paths(svn_main: str, git_main: str, worktrees_root: str) -> tuple[Path, Path, Path]:
    svn_path, git_path, worktrees_path = ensure_distinct_paths(svn_main, git_main, worktrees_root)
    return svn_path, git_path, worktrees_path


def require_existing_path(path: str | Path, label: str) -> Path:
    normalized = normalize_path(path)
    if not normalized.exists():
        raise ValidationError(f"{label}不存在：{normalized}")
    return normalized
