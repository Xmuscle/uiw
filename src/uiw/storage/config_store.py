from __future__ import annotations

from pathlib import Path

import yaml

from uiw.models.config import WorkspaceConfig


class ConfigStore:
    def __init__(self, file_path: str | Path) -> None:
        self.file_path = Path(file_path)

    def load(self) -> WorkspaceConfig:
        data = yaml.safe_load(self.file_path.read_text(encoding="utf-8")) or {}
        return WorkspaceConfig(**data)

    def save(self, config: WorkspaceConfig) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        self.file_path.write_text(
            yaml.safe_dump(config.to_dict(), allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
