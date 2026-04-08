from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(slots=True)
class ApplyEntry:
    relative_path: str
    change_type: str
    source_exists: bool
    target_exists_before: bool
    backup_path: str
    linked_parent: str
    source_path: str
    target_path: str
    entry_type: str = "directory"
    link_type: str = "junction"

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(slots=True)
class ApplyTransaction:
    id: str
    workspace_name: str
    created_at: str
    mode: str
    link_type: str
    source_root: str
    target_root: str
    precheck_has_links: bool
    linked_directories: list[str] = field(default_factory=list)
    linked_files: list[str] = field(default_factory=list)
    linked_entries: list[str] = field(default_factory=list)
    entries: list[ApplyEntry] = field(default_factory=list)
    backup_dir: str = ""
    status: str = "success"
    file_link_type: str = "symlink"

    def to_dict(self) -> dict[str, object]:
        return {
            **asdict(self),
            "entries": [entry.to_dict() for entry in self.entries],
        }


@dataclass(slots=True)
class ClearTransaction:
    id: str
    apply_id: str
    created_at: str
    cleared_links: list[str] = field(default_factory=list)
    cleared_entries: list[str] = field(default_factory=list)
    restored_entries: list[str] = field(default_factory=list)
    status: str = "success"

    def to_dict(self) -> dict[str, object]:
        return asdict(self)
