from __future__ import annotations

from pathlib import Path

import pytest

from uiw.core.errors import ValidationError
from uiw.services import apply_service
from uiw.services.apply_service import (
    detect_apply_links,
    enumerate_top_level_directories,
    enumerate_top_level_entries,
    enumerate_top_level_files,
)


def test_enumerate_top_level_entries_returns_non_git_directories_and_files(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / ".git").write_text("gitdir", encoding="utf-8")
    (workspace / "src").mkdir()
    (workspace / "assets").mkdir()
    (workspace / "README.md").write_text("x", encoding="utf-8")

    result = [item.name for item in enumerate_top_level_entries(workspace)]

    assert result == ["README.md", "assets", "src"]
    assert enumerate_top_level_directories(workspace) == ["assets", "src"]
    assert enumerate_top_level_files(workspace) == ["README.md"]


def test_detect_apply_links_rejects_when_manifest_entry_exists(tmp_path: Path) -> None:
    svn_main = tmp_path / "svn-main"
    svn_main.mkdir()
    manifest = svn_main / ".uiw-links.json"
    manifest.write_text('{"linked_directories": ["src"], "linked_files": ["README.md"]}', encoding="utf-8")

    with pytest.raises(ValidationError):
        detect_apply_links(svn_main)


def test_detect_apply_links_rejects_when_existing_directory_link_found(tmp_path: Path, monkeypatch) -> None:
    svn_main = tmp_path / "svn-main"
    svn_main.mkdir()
    (svn_main / "src").mkdir()
    monkeypatch.setattr(apply_service, "is_directory_link", lambda path: path.name == "src")
    monkeypatch.setattr(apply_service, "is_file_link", lambda path: False)

    with pytest.raises(ValidationError):
        detect_apply_links(svn_main)


def test_detect_apply_links_rejects_when_existing_file_link_found(tmp_path: Path, monkeypatch) -> None:
    svn_main = tmp_path / "svn-main"
    svn_main.mkdir()
    (svn_main / "README.md").write_text("x", encoding="utf-8")
    monkeypatch.setattr(apply_service, "is_directory_link", lambda path: False)
    monkeypatch.setattr(apply_service, "is_file_link", lambda path: path.name == "README.md")

    with pytest.raises(ValidationError):
        detect_apply_links(svn_main)
