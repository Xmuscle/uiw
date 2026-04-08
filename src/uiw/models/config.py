from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(slots=True)
class WorkspaceConfig:
    svn_main: str
    git_main: str
    worktrees_root: str
    logs_root: str
    backup_root: str
    patches_root: str
    config_root: str
    main_branch: str = "main"
    default_new_from: str = "main"
    refresh_mode: str = "merge"
    sync_commit_prefix: str = "chore(sync): "
    apply_backup_enabled: bool = True
    apply_mode: str = "link"

    def to_dict(self) -> dict[str, object]:
        return asdict(self)

    @property
    def config_dir(self) -> Path:
        return Path(self.config_root)
