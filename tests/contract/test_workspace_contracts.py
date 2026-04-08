from __future__ import annotations

from uiw.core.errors import ValidationError


def test_new_command_contract(runner, cli_app, monkeypatch, tmp_path):
    from uiw.cli.commands import workspace as workspace_command

    class StubWorkspaceService:
        def create_workspace(self, name: str) -> dict[str, str]:
            return {
                "name": name,
                "branch": f"workspace/{name}",
                "path": str(tmp_path / name),
            }

    monkeypatch.setattr(workspace_command, "WorkspaceService", StubWorkspaceService)

    result = runner.invoke(cli_app, ["new", "feature-a"])

    assert result.exit_code == 0
    assert "feature-a" in result.stdout
    assert "workspace/feature-a" in result.stdout


def test_list_command_contract(runner, cli_app, monkeypatch, tmp_path):
    from uiw.cli.commands import workspace as workspace_command

    class StubWorkspaceService:
        def list_workspaces(self) -> list[dict[str, str]]:
            return [
                {
                    "name": "feature-a",
                    "branch": "workspace/feature-a",
                    "status": "clean",
                    "path": str(tmp_path / "feature-a"),
                    "ahead": "0",
                    "behind": "0",
                }
            ]

    monkeypatch.setattr(workspace_command, "WorkspaceService", StubWorkspaceService)

    result = runner.invoke(cli_app, ["list"])

    assert result.exit_code == 0
    assert "feature-a" in result.stdout
    assert "clean" in result.stdout


def test_remove_command_contract_failure(runner, cli_app, monkeypatch):
    from uiw.cli.commands import remove as remove_command

    class StubWorkspaceService:
        def remove_workspace(self, name: str, *, keep_branch: bool) -> dict[str, object]:
            raise ValidationError("工作区不是干净状态", suggestion="请先提交或清理改动")

    monkeypatch.setattr(remove_command, "WorkspaceService", StubWorkspaceService)

    result = runner.invoke(cli_app, ["remove", "feature-a"])

    assert result.exit_code == 1
    assert "工作区不是干净状态" in result.stderr
