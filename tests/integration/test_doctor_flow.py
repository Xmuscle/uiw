from __future__ import annotations

from pathlib import Path

from uiw.models.config import WorkspaceConfig
from uiw.models.workspace import WorkspaceRecord, WorkspaceRegistry
from uiw.storage.config_store import ConfigStore
from uiw.storage.workspace_store import WorkspaceStore


def test_doctor_flow_reports_pass_and_fail(runner, cli_app, monkeypatch, tmp_path: Path) -> None:
    config_root = tmp_path / "config-root"
    svn_main = tmp_path / "svn-main"
    git_main = tmp_path / "git-main"
    worktrees_root = tmp_path / "worktrees"
    workspace_path = worktrees_root / "feature-a"

    monkeypatch.setenv("UIW_CONFIG_ROOT", str(config_root))

    svn_main.mkdir()
    git_main.mkdir()
    worktrees_root.mkdir()
    workspace_path.mkdir(parents=True)
    (git_main / ".git").mkdir()

    ConfigStore(config_root / "workspace.yaml").save(
        WorkspaceConfig(
            svn_main=str(svn_main),
            git_main=str(git_main),
            worktrees_root=str(worktrees_root),
            logs_root=str(config_root / "logs"),
            backup_root=str(config_root / "logs" / "backups"),
            patches_root=str(config_root / "patches"),
            config_root=str(config_root),
        )
    )
    WorkspaceStore(config_root / "workspaces.yaml").save(
        WorkspaceRegistry(
            workspaces=[
                WorkspaceRecord(
                    name="feature-a",
                    branch="workspace/feature-a",
                    path=str(workspace_path),
                    from_branch="main",
                    created_at="2026-04-07T00:00:00+00:00",
                ),
                WorkspaceRecord(
                    name="missing",
                    branch="workspace/missing",
                    path=str(worktrees_root / "missing"),
                    from_branch="main",
                    created_at="2026-04-07T00:00:00+00:00",
                ),
            ]
        )
    )

    result = runner.invoke(cli_app, ["doctor"])

    assert result.exit_code == 0
    assert "svn_main" in result.stdout
    assert "workspace:missing" in result.stdout
    assert "fail" in result.stdout
