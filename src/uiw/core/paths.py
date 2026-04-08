from __future__ import annotations

from pathlib import Path

from .errors import ValidationError


def normalize_path(value: str | Path) -> Path:
    path = Path(value).expanduser()
    try:
        return path.resolve(strict=False)
    except OSError as exc:
        raise ValidationError(f"路径无法解析：{value}") from exc


def ensure_distinct_paths(*values: str | Path) -> list[Path]:
    paths = [normalize_path(value) for value in values]
    if len({str(path).lower() for path in paths}) != len(paths):
        raise ValidationError("路径不能重复或指向同一位置")
    return paths


def ensure_within_root(root: str | Path, target: str | Path) -> Path:
    root_path = normalize_path(root)
    target_path = normalize_path(target)
    if target_path != root_path and root_path not in target_path.parents:
        raise ValidationError("目标路径超出允许的根目录范围")
    return target_path
