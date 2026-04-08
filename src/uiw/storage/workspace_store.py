from __future__ import annotations

from pathlib import Path

import yaml

from uiw.models.workspace import WorkspaceRecord, WorkspaceRegistry


class WorkspaceStore:
    def __init__(self, file_path: str | Path) -> None:
        self.file_path = Path(file_path)

    def load(self) -> WorkspaceRegistry:
        data = yaml.safe_load(self.file_path.read_text(encoding="utf-8")) or {}
        records = [WorkspaceRecord(**item) for item in data.get("workspaces", [])]
        return WorkspaceRegistry(workspaces=records)

    def save(self, registry: WorkspaceRegistry) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        self.file_path.write_text(
            yaml.safe_dump(registry.to_dict(), allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
