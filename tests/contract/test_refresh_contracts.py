from __future__ import annotations

from uiw.core.errors import ValidationError


def test_refresh_command_contract(runner, cli_app, monkeypatch):
    from uiw.cli.commands import refresh as refresh_command

    class StubRefreshService:
        def refresh(self, name: str) -> dict[str, object]:
            return {"status": "success", "workspace_name": name}

    monkeypatch.setattr(refresh_command, "RefreshService", StubRefreshService)

    result = runner.invoke(cli_app, ["refresh", "feature-a"])

    assert result.exit_code == 0
    assert "刷新成功" in result.stdout


def test_conflicts_command_contract(runner, cli_app, monkeypatch):
    from uiw.cli.commands import refresh as refresh_command

    class StubRefreshService:
        def conflicts(self, name: str) -> list[str]:
            return ["src/main.txt"]

    monkeypatch.setattr(refresh_command, "RefreshService", StubRefreshService)

    result = runner.invoke(cli_app, ["conflicts", "feature-a"])

    assert result.exit_code == 0
    assert "src/main.txt" in result.stdout


def test_refresh_abort_command_contract_failure(runner, cli_app, monkeypatch):
    from uiw.cli.commands import refresh as refresh_command

    class StubRefreshService:
        def abort(self, name: str) -> dict[str, object]:
            raise ValidationError("当前没有可放弃的刷新会话")

    monkeypatch.setattr(refresh_command, "RefreshService", StubRefreshService)

    result = runner.invoke(cli_app, ["refresh-abort", "feature-a"])

    assert result.exit_code == 1
    assert "当前没有可放弃的刷新会话" in result.stderr
