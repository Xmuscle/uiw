from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
import os
import shutil

from uiw.adapters import GitClient, ProcessRunner
from uiw.core.errors import ValidationError
from uiw.core.validators import validate_workspace_name
from uiw.models import WorkspaceConfig, WorkspaceRecord, WorkspaceRegistry
from uiw.storage import ConfigStore, WorkspaceStore


class WorkspaceService:
    def __init__(self) -> None:
        self.runner = ProcessRunner()
        self.git = GitClient(self.runner)
        self.config = self._load_config()
        config_root = Path(self.config.config_root)
        self.workspace_store = WorkspaceStore(config_root / "workspaces.yaml")

    def create_workspace(self, name: str) -> dict[str, str]:
        workspace_name = validate_workspace_name(name)
        registry = self.workspace_store.load()
        self._ensure_workspace_absent(registry, workspace_name)

        branch = f"workspace/{workspace_name}"
        workspace_path = Path(self.config.worktrees_root) / workspace_name
        git_main = Path(self.config.git_main)

        if workspace_path.exists():
            raise ValidationError(f"工作区目录已存在：{workspace_path}")
        if self._branch_exists(git_main, branch):
            raise ValidationError(f"工作区分支已存在：{branch}")

        self.git.run(["worktree", "add", str(workspace_path), "-b", branch, self.config.default_new_from], cwd=git_main)
        self._ensure_workspace_identity(workspace_path)

        record = WorkspaceRecord(
            name=workspace_name,
            branch=branch,
            path=str(workspace_path),
            from_branch=self.config.default_new_from,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        registry.workspaces.append(record)
        self.workspace_store.save(registry)
        return asdict(record)

    def list_workspaces(self) -> list[dict[str, str]]:
        registry = self.workspace_store.load()
        items: list[dict[str, str]] = []
        for record in registry.workspaces:
            path = Path(record.path)
            ahead, behind = self._ahead_behind(path)
            items.append(
                {
                    "name": record.name,
                    "branch": record.branch,
                    "status": "missing" if not path.exists() else ("dirty" if self._is_dirty(path) else "clean"),
                    "path": record.path,
                    "ahead": str(ahead),
                    "behind": str(behind),
                }
            )
        return items

    def get_workspace_info(self, name: str) -> dict[str, str]:
        record = self._get_record(name)
        path = Path(record.path)
        head = self.git.run(["rev-parse", "HEAD"], cwd=path).stdout.strip()
        last_commit = self.git.run(["log", "-1", "--pretty=%s"], cwd=path).stdout.strip()
        status = self.git.run(["status", "--short"], cwd=path).stdout.strip() or "clean"
        ahead, behind = self._ahead_behind(path)
        return {
            "name": record.name,
            "branch": record.branch,
            "path": record.path,
            "created_at": record.created_at,
            "head": head,
            "last_commit": last_commit,
            "changes": status,
            "ahead": str(ahead),
            "behind": str(behind),
        }

    def diff_workspace(self, name: str) -> dict[str, str]:
        record = self._get_record(name)
        path = Path(record.path)
        ahead, behind = self._ahead_behind(path)
        modified = self.git.run(["status", "--short"], cwd=path).stdout.splitlines()
        return {
            "name": record.name,
            "ahead": str(ahead),
            "behind": str(behind),
            "modified_files": str(len(modified)),
        }

    def remove_workspace(self, name: str, *, keep_branch: bool) -> dict[str, object]:
        registry = self.workspace_store.load()
        record = next((item for item in registry.workspaces if item.name == name), None)
        if record is None:
            raise ValidationError(f"工作区不存在：{name}")

        path = Path(record.path)
        if path.exists() and self._is_dirty(path):
            raise ValidationError("工作区不是干净状态", suggestion="请先提交或清理改动")

        git_main = Path(self.config.git_main)
        self.git.run(["worktree", "remove", str(path), "--force"], cwd=git_main)
        if path.exists():
            shutil.rmtree(path)
        if not keep_branch:
            self.git.run(["branch", "-D", record.branch], cwd=git_main)

        registry.workspaces = [item for item in registry.workspaces if item.name != name]
        self.workspace_store.save(registry)
        return {"name": name, "removed": True, "branch_kept": keep_branch}

    def _load_config(self) -> WorkspaceConfig:
        config_root = Path(os.environ.get("UIW_CONFIG_ROOT", Path.home() / ".uiw"))
        return ConfigStore(config_root / "workspace.yaml").load()

    def _get_record(self, name: str) -> WorkspaceRecord:
        registry = self.workspace_store.load()
        for record in registry.workspaces:
            if record.name == name:
                return record
        raise ValidationError(f"工作区不存在：{name}")

    def _ensure_workspace_absent(self, registry: WorkspaceRegistry, name: str) -> None:
        if any(item.name == name for item in registry.workspaces):
            raise ValidationError(f"工作区名称已存在：{name}")

    def _branch_exists(self, git_main: Path, branch: str) -> bool:
        result = self.git.run(["branch", "--list", branch], cwd=git_main)
        return bool(result.stdout.strip())

    def _is_dirty(self, path: Path) -> bool:
        result = self.git.run(["status", "--porcelain"], cwd=path)
        return bool(result.stdout.strip())

    def _ahead_behind(self, path: Path) -> tuple[int, int]:
        result = self.git.run(
            ["rev-list", "--left-right", "--count", f"{self.config.main_branch}...HEAD"],
            cwd=path,
        )
        behind_text, ahead_text = result.stdout.strip().split()
        return int(ahead_text), int(behind_text)

    def _ensure_workspace_identity(self, path: Path) -> None:
        name_check = self.git.run(["config", "user.name"], cwd=path, check=False)
        if name_check.exit_code != 0 or not name_check.stdout.strip():
            self.git.run(["config", "user.name", "uiw"], cwd=path)

        email_check = self.git.run(["config", "user.email"], cwd=path, check=False)
        if email_check.exit_code != 0 or not email_check.stdout.strip():
            self.git.run(["config", "user.email", "uiw@example.local"], cwd=path)
