from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import uuid

from uiw.adapters import ProcessRunner
from uiw.core.errors import ProcessExecutionError, ValidationError
from uiw.models import ApplyEntry, ApplyTransaction, WorkspaceConfig
from uiw.storage import AuditStore, BackupStore, ConfigStore, WorkspaceStore


LINKS_FILE = ".uiw-links.json"
LAST_APPLY_FILE = ".uiw-last-apply.json"


def enumerate_top_level_entries(workspace_path: Path) -> list[Path]:
    return sorted((item for item in workspace_path.iterdir() if item.name != ".git"), key=lambda item: item.name)


def enumerate_top_level_directories(workspace_path: Path) -> list[str]:
    return [item.name for item in enumerate_top_level_entries(workspace_path) if item.is_dir()]


def enumerate_top_level_files(workspace_path: Path) -> list[str]:
    return [item.name for item in enumerate_top_level_entries(workspace_path) if item.is_file()]


def is_directory_link(path: Path) -> bool:
    junction_check = getattr(os.path, "isjunction", None)
    if callable(junction_check) and junction_check(str(path)):
        return True
    return path.is_symlink() and path.is_dir()


def is_file_link(path: Path) -> bool:
    return path.is_symlink() and path.is_file()


def detect_apply_links(svn_main: Path) -> dict[str, object] | None:
    manifest = svn_main / LINKS_FILE
    if manifest.exists():
        raise ValidationError("svn-main 下已存在 apply 链接", suggestion="请先执行 uiw svn-main-clear")
    for item in svn_main.iterdir():
        if item.name in {LINKS_FILE, LAST_APPLY_FILE}:
            continue
        if is_directory_link(item) or is_file_link(item):
            raise ValidationError("svn-main 下已存在 apply 链接", suggestion="请先执行 uiw svn-main-clear")
    return None


class ApplyService:
    def __init__(self) -> None:
        self.config = self._load_config()
        self.workspace_store = WorkspaceStore(Path(self.config.config_root) / "workspaces.yaml")
        self.audit_store = AuditStore(self.config.logs_root)
        self.backup_store = BackupStore(self.config.backup_root)
        self.runner = ProcessRunner()

    def apply_workspace(self, name: str) -> dict[str, object]:
        record = next((item for item in self.workspace_store.load().workspaces if item.name == name), None)
        if record is None:
            raise ValidationError(f"工作区不存在：{name}")

        svn_main = Path(self.config.svn_main)
        workspace_path = Path(record.path)
        detect_apply_links(svn_main)

        top_level_entries = enumerate_top_level_entries(workspace_path)
        linked_directories = [item.name for item in top_level_entries if item.is_dir()]
        linked_files = [item.name for item in top_level_entries if item.is_file()]
        linked_entries = [item.name for item in top_level_entries]
        apply_id = f"apply-{uuid.uuid4().hex[:8]}"
        backup_dir = self.backup_store.prepare_directory(apply_id)
        entries: list[ApplyEntry] = []

        file_link_types: list[str] = []

        for item in top_level_entries:
            item_name = item.name
            source_path = workspace_path / item_name
            target_path = svn_main / item_name
            backup_path = backup_dir / item_name
            relative_path = item_name
            target_exists = target_path.exists() or is_directory_link(target_path) or is_file_link(target_path)
            if target_exists:
                if target_path.exists():
                    self.backup_store.backup_path(target_path, backup_path)
                self._remove_path(target_path)

            if source_path.is_dir():
                self._create_directory_link(source_path, target_path)
                entry_type = "directory"
                link_type = "junction"
            else:
                link_type = self._create_file_link(source_path, target_path)
                entry_type = "file"
                file_link_types.append(link_type)

            entries.append(
                ApplyEntry(
                    relative_path=relative_path,
                    change_type="replace",
                    source_exists=source_path.exists(),
                    target_exists_before=target_exists,
                    backup_path=str(backup_path),
                    linked_parent=item_name,
                    source_path=str(source_path),
                    target_path=str(target_path),
                    entry_type=entry_type,
                    link_type=link_type,
                )
            )

        transaction = ApplyTransaction(
            id=apply_id,
            workspace_name=name,
            created_at=datetime.now(timezone.utc).isoformat(),
            mode="link",
            link_type="junction",
            source_root=str(workspace_path),
            target_root=str(svn_main),
            precheck_has_links=False,
            linked_directories=linked_directories,
            linked_files=linked_files,
            linked_entries=linked_entries,
            entries=entries,
            backup_dir=str(backup_dir),
            status="success",
            file_link_type=self._summarize_file_link_type(file_link_types),
        )

        log_path = self.audit_store.write(f"{apply_id}.json", transaction.to_dict())
        links_manifest = {
            "apply_id": apply_id,
            "workspace_name": name,
            "linked_directories": linked_directories,
            "linked_files": linked_files,
            "linked_entries": linked_entries,
            "entries": [entry.to_dict() for entry in entries],
        }
        (svn_main / LINKS_FILE).write_text(json.dumps(links_manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        (svn_main / LAST_APPLY_FILE).write_text(json.dumps(transaction.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

        file_link_type = self._summarize_file_link_type(file_link_types)
        return {
            "workspace_name": name,
            "link_type": "junction",
            "file_link_type": file_link_type,
            "linked_directories": linked_directories,
            "linked_files": linked_files,
            "linked_entries": linked_entries,
            "log_path": str(log_path),
            "backup_dir": str(backup_dir),
        }

    def _create_directory_link(self, source_path: Path, target_path: Path) -> None:
        if os.name != "nt":
            raise ValidationError("当前环境不支持创建 Windows junction", suggestion="请在 Windows 环境下执行 apply")
        result = self.runner.run(
            ["cmd", "/c", "mklink", "/J", str(target_path), str(source_path)],
            cwd=target_path.parent,
            check=False,
        )
        if result.exit_code != 0 or not is_directory_link(target_path):
            raise ProcessExecutionError(
                "创建目录链接失败",
                command=result.command,
                exit_code=result.exit_code,
                stdout=result.stdout,
                stderr=result.stderr,
                suggestion="请确认当前环境允许创建 junction，并检查目标目录是否已被占用",
            )

    def _create_file_link(self, source_path: Path, target_path: Path) -> str:
        if os.name != "nt":
            raise ValidationError("当前环境不支持创建 Windows 文件链接", suggestion="请在 Windows 环境下执行 apply")

        symlink_result = self.runner.run(
            ["cmd", "/c", "mklink", str(target_path), str(source_path)],
            cwd=target_path.parent,
            check=False,
        )
        if symlink_result.exit_code == 0 and is_file_link(target_path):
            return "symlink"

        hardlink_result = self.runner.run(
            ["cmd", "/c", "mklink", "/H", str(target_path), str(source_path)],
            cwd=target_path.parent,
            check=False,
        )
        if hardlink_result.exit_code == 0 and target_path.exists():
            return "hardlink"

        raise ProcessExecutionError(
            "创建文件链接失败",
            command=symlink_result.command,
            exit_code=symlink_result.exit_code,
            stdout=symlink_result.stdout + hardlink_result.stdout,
            stderr=symlink_result.stderr + hardlink_result.stderr,
            suggestion="请确认系统允许创建文件链接；若 symlink 受限，请保证源文件与目标文件位于同一卷以便回退到 hardlink",
        )

    def _summarize_file_link_type(self, file_link_types: list[str]) -> str:
        if not file_link_types:
            return "symlink"
        if len(set(file_link_types)) == 1:
            return file_link_types[0]
        return "/".join(sorted(set(file_link_types)))

    def _remove_path(self, target_path: Path) -> None:
        if is_directory_link(target_path):
            target_path.rmdir()
            return
        if is_file_link(target_path):
            target_path.unlink()
            return
        if target_path.is_dir():
            shutil.rmtree(target_path)
            return
        if target_path.exists():
            target_path.unlink()

    def _load_config(self) -> WorkspaceConfig:
        config_root = Path(os.environ.get("UIW_CONFIG_ROOT", Path.home() / ".uiw"))
        return ConfigStore(config_root / "workspace.yaml").load()
