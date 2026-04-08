from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import uuid

from uiw.core.errors import ValidationError
from uiw.models import ClearTransaction, WorkspaceConfig
from uiw.storage import AuditStore, ConfigStore

from .apply_service import LAST_APPLY_FILE, LINKS_FILE, is_directory_link, is_file_link


def load_last_apply_log(logs_root: Path) -> dict[str, object]:
    last_apply = logs_root / "last-apply.json"
    if last_apply.exists():
        return json.loads(last_apply.read_text(encoding="utf-8"))
    fallback = logs_root.parent / LAST_APPLY_FILE
    if fallback.exists():
        return json.loads(fallback.read_text(encoding="utf-8"))
    raise ValidationError("缺少最近一次 apply 日志，无法恢复")


class ClearService:
    def __init__(self) -> None:
        self.config = self._load_config()
        self.audit_store = AuditStore(self.config.logs_root)

    def clear(self) -> dict[str, object]:
        svn_main = Path(self.config.svn_main)
        manifest_path = svn_main / LINKS_FILE
        if not manifest_path.exists():
            raise ValidationError("当前没有可清理的 apply 链接")

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        last_apply_path = svn_main / LAST_APPLY_FILE
        if not last_apply_path.exists():
            raise ValidationError("缺少最近一次 apply 日志，无法恢复")
        latest = json.loads(last_apply_path.read_text(encoding="utf-8"))
        cleared_links: list[str] = []
        restored_entries: list[str] = []

        for entry in latest.get("entries", []):
            target_path = Path(entry["target_path"])
            backup_path = Path(entry["backup_path"])
            if target_path.exists() or is_directory_link(target_path) or is_file_link(target_path):
                self._remove_path(target_path, entry.get("entry_type", "directory"))
            if backup_path.exists():
                if backup_path.is_dir():
                    shutil.copytree(backup_path, target_path, dirs_exist_ok=True)
                else:
                    target_path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(backup_path, target_path)
            cleared_links.append(entry["linked_parent"])
            restored_entries.append(entry["relative_path"])

        manifest_path.unlink()
        last_apply_path.unlink(missing_ok=True)

        clear_tx = ClearTransaction(
            id=f"clear-{uuid.uuid4().hex[:8]}",
            apply_id=str(manifest["apply_id"]),
            created_at=datetime.now(timezone.utc).isoformat(),
            cleared_links=cleared_links,
            cleared_entries=cleared_links,
            restored_entries=restored_entries,
            status="success",
        )
        log_path = self.audit_store.write(f"{clear_tx.id}.json", clear_tx.to_dict())
        return {
            "apply_id": manifest["apply_id"],
            "cleared_links": cleared_links,
            "cleared_entries": cleared_links,
            "log_path": str(log_path),
        }

    def _remove_path(self, target_path: Path, entry_type: str) -> None:
        if entry_type == "file":
            if is_file_link(target_path) or target_path.exists():
                target_path.unlink()
            return
        if is_directory_link(target_path):
            target_path.rmdir()
            return
        if target_path.is_dir():
            shutil.rmtree(target_path)
            return
        if target_path.exists():
            target_path.unlink()

    def _load_config(self) -> WorkspaceConfig:
        config_root = Path(os.environ.get("UIW_CONFIG_ROOT", Path.home() / ".uiw"))
        return ConfigStore(config_root / "workspace.yaml").load()
