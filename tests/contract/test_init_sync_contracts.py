from __future__ import annotations

from uiw.core.errors import ValidationError


def test_init_command_contract(runner, cli_app, monkeypatch, tmp_path):
    from uiw.cli.commands import init as init_command

    class StubInitService:
        def initialize(self, svn_main: str, git_main: str, worktrees_root: str) -> dict[str, str]:
            return {
                "config_root": str(tmp_path / "config"),
                "git_main": git_main,
                "worktrees_root": worktrees_root,
            }

    monkeypatch.setattr(init_command, "InitService", StubInitService)

    result = runner.invoke(
        cli_app,
        ["init", str(tmp_path / "svn-main"), str(tmp_path / "git-main"), str(tmp_path / "worktrees")],
    )

    assert result.exit_code == 0
    assert "初始化完成" in result.stdout
    assert "config" in result.stdout


def test_sync_command_contract_success(runner, cli_app, monkeypatch):
    from uiw.cli.commands import sync as sync_command

    class StubSyncService:
        def sync(self) -> dict[str, object]:
            return {"baseline_changed": True}

    monkeypatch.setattr(sync_command, "SyncService", StubSyncService)

    result = runner.invoke(cli_app, ["sync"])

    assert result.exit_code == 0
    assert "svn-main 已更新" in result.stdout
    assert "基线已更新" in result.stdout


def test_sync_command_contract_failure(runner, cli_app, monkeypatch):
    from uiw.cli.commands import sync as sync_command

    class StubSyncService:
        def sync(self) -> dict[str, object]:
            raise ValidationError("git-main 存在未处理改动", suggestion="请先清理基线状态")

    monkeypatch.setattr(sync_command, "SyncService", StubSyncService)

    result = runner.invoke(cli_app, ["sync"])

    assert result.exit_code == 1
    assert "git-main 存在未处理改动" in result.stderr
    assert "建议：请先清理基线状态" in result.stderr
