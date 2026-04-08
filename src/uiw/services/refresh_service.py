from __future__ import annotations

import os
from pathlib import Path

from uiw.adapters import GitClient, ProcessRunner
from uiw.core.errors import ProcessExecutionError, ValidationError
from uiw.models import WorkspaceRecord
from uiw.storage import ConfigStore, WorkspaceStore


class RefreshService:
    def __init__(self) -> None:
        config_root = Path(os.environ.get("UIW_CONFIG_ROOT", Path.home() / ".uiw"))
        self.config = ConfigStore(config_root / "workspace.yaml").load()
        self.workspace_store = WorkspaceStore(config_root / "workspaces.yaml")
        self.git = GitClient(ProcessRunner())

    def refresh(self, name: str) -> dict[str, object]:
        record = self._get_record(name)
        workspace_path = Path(record.path)
        self._ensure_no_merge_in_progress(workspace_path)
        if self.git.is_dirty(workspace_path):
            raise ValidationError("工作区存在未提交改动，无法刷新")

        result = self.git.merge(workspace_path, self.config.main_branch, check=False)
        if result.exit_code == 0:
            return {"status": "success", "workspace_name": name}
        if self.git.is_merge_in_progress(workspace_path):
            return {
                "status": "conflicted",
                "workspace_name": name,
                "conflicts": self.git.list_unmerged_files(workspace_path),
            }
        raise ProcessExecutionError(
            "刷新失败",
            command=result.command,
            exit_code=result.exit_code,
            stdout=result.stdout,
            stderr=result.stderr,
            suggestion="请检查 main 分支状态后重试",
        )

    def conflicts(self, name: str) -> list[str]:
        record = self._get_record(name)
        workspace_path = Path(record.path)
        if not self.git.is_merge_in_progress(workspace_path):
            return []
        return self.git.list_unmerged_files(workspace_path)

    def continue_refresh(self, name: str) -> dict[str, object]:
        record = self._get_record(name)
        workspace_path = Path(record.path)
        if not self.git.is_merge_in_progress(workspace_path):
            raise ValidationError("当前没有待继续的刷新会话")
        conflicts = self.git.list_unmerged_files(workspace_path)
        if conflicts:
            raise ValidationError("当前仍有未解决冲突", suggestion="请先解决冲突后再执行 refresh-continue")
        self.git.merge_continue(workspace_path)
        return {"status": "continued", "workspace_name": name}

    def abort(self, name: str) -> dict[str, object]:
        record = self._get_record(name)
        workspace_path = Path(record.path)
        if not self.git.is_merge_in_progress(workspace_path):
            raise ValidationError("当前没有可放弃的刷新会话")
        self.git.merge_abort(workspace_path)
        return {"status": "aborted", "workspace_name": name}

    def _get_record(self, name: str) -> WorkspaceRecord:
        registry = self.workspace_store.load()
        for record in registry.workspaces:
            if record.name == name:
                return record
        raise ValidationError(f"工作区不存在：{name}")

    def _ensure_no_merge_in_progress(self, workspace_path: Path) -> None:
        if self.git.is_merge_in_progress(workspace_path):
            raise ValidationError("当前工作区存在未完成的刷新会话", suggestion="请先执行 refresh-continue 或 refresh-abort")
