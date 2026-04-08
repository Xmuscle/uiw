from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import os

from uiw.adapters import GitClient, ProcessRunner, SvnClient
from uiw.core.errors import DependencyError
from uiw.core.validators import require_existing_path, validate_init_paths
from uiw.models import WorkspaceConfig, WorkspaceRegistry
from uiw.storage import ConfigStore, WorkspaceStore


class InitService:
    def __init__(self) -> None:
        self.runner = ProcessRunner()
        self.git = GitClient(self.runner)
        self.svn = SvnClient(self.runner)

    def initialize(self, svn_main: str, git_main: str, worktrees_root: str) -> dict[str, str]:
        svn_path, git_path, worktrees_path = validate_init_paths(svn_main, git_main, worktrees_root)
        require_existing_path(svn_path, "svn-main")
        self._ensure_dependencies()

        config_root = self._config_root()
        logs_root = config_root / "logs"
        backup_root = logs_root / "backups"
        patches_root = config_root / "patches"

        config_root.mkdir(parents=True, exist_ok=True)
        logs_root.mkdir(parents=True, exist_ok=True)
        backup_root.mkdir(parents=True, exist_ok=True)
        patches_root.mkdir(parents=True, exist_ok=True)
        worktrees_path.mkdir(parents=True, exist_ok=True)
        git_path.mkdir(parents=True, exist_ok=True)

        if not self.git.is_repo(git_path):
            self.git.run(["init", "-b", "main"], cwd=git_path)

        self._ensure_local_git_identity(git_path)

        config = WorkspaceConfig(
            svn_main=str(svn_path),
            git_main=str(git_path),
            worktrees_root=str(worktrees_path),
            logs_root=str(logs_root),
            backup_root=str(backup_root),
            patches_root=str(patches_root),
            config_root=str(config_root),
        )
        ConfigStore(config_root / "workspace.yaml").save(config)
        WorkspaceStore(config_root / "workspaces.yaml").save(WorkspaceRegistry())

        return {
            "config_root": str(config_root),
            "git_main": str(git_path),
            "worktrees_root": str(worktrees_path),
            "initialized_at": datetime.now(timezone.utc).isoformat(),
        }

    def _config_root(self) -> Path:
        configured = os.environ.get("UIW_CONFIG_ROOT")
        if configured:
            return Path(configured).resolve()
        return (Path.home() / ".uiw").resolve()

    def _ensure_local_git_identity(self, git_path: Path) -> None:
        name_check = self.git.run(["config", "user.name"], cwd=git_path, check=False)
        if name_check.exit_code != 0 or not name_check.stdout.strip():
            self.git.run(["config", "user.name", "uiw"], cwd=git_path)

        email_check = self.git.run(["config", "user.email"], cwd=git_path, check=False)
        if email_check.exit_code != 0 or not email_check.stdout.strip():
            self.git.run(["config", "user.email", "uiw@example.local"], cwd=git_path)

    def _ensure_dependencies(self) -> None:
        git_check = self.runner.run(["git", "--version"], check=False)
        if git_check.exit_code != 0:
            raise DependencyError("未检测到 git 命令", suggestion="请先安装并确保 git 在 PATH 中")

        svn_check = self.runner.run(["svn", "--version", "--quiet"], check=False)
        if svn_check.exit_code != 0:
            raise DependencyError("未检测到 svn 命令", suggestion="请先安装并确保 svn 在 PATH 中")
