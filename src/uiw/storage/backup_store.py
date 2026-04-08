from __future__ import annotations

from pathlib import Path
import shutil


class BackupStore:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)

    def prepare_directory(self, name: str) -> Path:
        target = self.root / name
        target.mkdir(parents=True, exist_ok=True)
        return target

    def backup_path(self, source: str | Path, destination: str | Path) -> Path:
        source_path = Path(source)
        destination_path = Path(destination)
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        if source_path.is_dir():
            shutil.copytree(source_path, destination_path, dirs_exist_ok=True)
        elif source_path.exists():
            shutil.copy2(source_path, destination_path)
        return destination_path
