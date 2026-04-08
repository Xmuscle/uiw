from __future__ import annotations

from pathlib import Path
import subprocess


from uiw.models.config import WorkspaceConfig
from uiw.models.workspace import WorkspaceRecord, WorkspaceRegistry
from uiw.storage.config_store import ConfigStore
from uiw.storage.workspace_store import WorkspaceStore


def _run(command: list[str], cwd: Path, *, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, check=check, capture_output=True, text=True)


def _setup_refresh_repo(tmp_path: Path, monkeypatch) -> tuple[Path, Path, Path]:
    config_root = tmp_path / "config-root"
    monkeypatch.setenv("UIW_CONFIG_ROOT", str(config_root))

    svn_main = tmp_path / "svn-main"
    git_main = tmp_path / "git-main"
    worktrees_root = tmp_path / "worktrees"
    workspace_path = worktrees_root / "feature-a"

    svn_main.mkdir()
    git_main.mkdir()
    worktrees_root.mkdir()

    _run(["git", "init", "-b", "main"], cwd=git_main)
    _run(["git", "config", "user.name", "uiw"], cwd=git_main)
    _run(["git", "config", "user.email", "uiw@example.local"], cwd=git_main)

    (git_main / "app.txt").write_text("base\n", encoding="utf-8")
    _run(["git", "add", "app.txt"], cwd=git_main)
    _run(["git", "commit", "-m", "base"], cwd=git_main)

    _run(["git", "worktree", "add", str(workspace_path), "-b", "workspace/feature-a", "main"], cwd=git_main)
    _run(["git", "config", "user.name", "uiw"], cwd=workspace_path)
    _run(["git", "config", "user.email", "uiw@example.local"], cwd=workspace_path)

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
                )
            ]
        )
    )
    return git_main, worktrees_root, workspace_path


def test_refresh_continue_flow(runner, cli_app, monkeypatch, tmp_path: Path) -> None:
    git_main, _, workspace_path = _setup_refresh_repo(tmp_path, monkeypatch)

    (workspace_path / "app.txt").write_text("workspace change\n", encoding="utf-8")
    _run(["git", "commit", "-am", "workspace change"], cwd=workspace_path)

    (git_main / "app.txt").write_text("main change\n", encoding="utf-8")
    _run(["git", "commit", "-am", "main change"], cwd=git_main)

    refresh_result = runner.invoke(cli_app, ["refresh", "feature-a"])
    assert refresh_result.exit_code == 0, refresh_result.output
    assert "刷新进入冲突待处理状态" in refresh_result.stdout
    assert "app.txt" in refresh_result.stdout

    conflicts_result = runner.invoke(cli_app, ["conflicts", "feature-a"])
    assert conflicts_result.exit_code == 0
    assert "app.txt" in conflicts_result.stdout

    continue_fail = runner.invoke(cli_app, ["refresh-continue", "feature-a"])
    assert continue_fail.exit_code == 1
    assert "当前仍有未解决冲突" in continue_fail.stderr

    (workspace_path / "app.txt").write_text("workspace resolved\n", encoding="utf-8")
    _run(["git", "add", "app.txt"], cwd=workspace_path)

    continue_result = runner.invoke(cli_app, ["refresh-continue", "feature-a"])
    assert continue_result.exit_code == 0
    assert "继续成功" in continue_result.stdout

    conflicts_after = runner.invoke(cli_app, ["conflicts", "feature-a"])
    assert conflicts_after.exit_code == 0
    assert "无冲突" in conflicts_after.stdout


def test_refresh_abort_flow(runner, cli_app, monkeypatch, tmp_path: Path) -> None:
    git_main, _, workspace_path = _setup_refresh_repo(tmp_path, monkeypatch)

    (workspace_path / "app.txt").write_text("workspace change\n", encoding="utf-8")
    _run(["git", "commit", "-am", "workspace change"], cwd=workspace_path)

    (git_main / "app.txt").write_text("main change\n", encoding="utf-8")
    _run(["git", "commit", "-am", "main change"], cwd=git_main)

    refresh_result = runner.invoke(cli_app, ["refresh", "feature-a"])
    assert refresh_result.exit_code == 0
    assert "刷新进入冲突待处理状态" in refresh_result.stdout

    abort_result = runner.invoke(cli_app, ["refresh-abort", "feature-a"])
    assert abort_result.exit_code == 0
    assert "已放弃刷新" in abort_result.stdout

    conflicts_after = runner.invoke(cli_app, ["conflicts", "feature-a"])
    assert conflicts_after.exit_code == 0
    assert "无冲突" in conflicts_after.stdout


def test_refresh_rejects_dirty_workspace(runner, cli_app, monkeypatch, tmp_path: Path) -> None:
    _, _, workspace_path = _setup_refresh_repo(tmp_path, monkeypatch)

    (workspace_path / "app.txt").write_text("dirty\n", encoding="utf-8")

    result = runner.invoke(cli_app, ["refresh", "feature-a"])
    assert result.exit_code == 1
    assert "工作区存在未提交改动，无法刷新" in result.stderr
